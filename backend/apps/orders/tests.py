import json
from decimal import Decimal
from io import StringIO
from unittest.mock import MagicMock, patch
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth.models import Group, User
from django.core import mail
from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from django.utils.module_loading import import_string

from apps.catalog.models import Collection, Finish, Product, ProductType
from apps.core.models import SiteSettings
from apps.core.roles import ADMIN_GROUP, SALES_GROUP

from . import paymob
from .models import FulfillmentStatus, Order, OrderItem, PaymentAttempt, PaymentStatus, ShippingZone
from .services import make_token

PAYMOB_ON = {
    "SECRET_KEY": "sk_test_x",
    "PUBLIC_KEY": "pk_test_x",
    "HMAC_SECRET": "hmac-test-secret",
    "INTEGRATION_IDS": ["111", "222"],
    "BASE_URL": "https://accept.paymob.test",
    "NOTIFICATION_URL": "",
}
PAYMOB_OFF = {**PAYMOB_ON, "SECRET_KEY": "", "PUBLIC_KEY": "", "INTEGRATION_IDS": []}


def run_task_now(func_path, *args, **kwargs):
    """Stand-in for django_q.async_task: run the task inline."""
    return import_string(func_path)(*args)


def paymob_response(status_code=201, **data):
    response = MagicMock(status_code=status_code, text=json.dumps(data))
    response.json.return_value = {
        "id": "pi_test_1",
        "client_secret": "egy_csk_test_abc",
        "intention_order_id": 987654,
        **data,
    }
    return response


class OrderFixtures:
    @classmethod
    def setUpTestData(cls):
        ptype = ProductType.objects.create(slug="desk-pads", name_ar="دسك باد", name_en="Desk Pads")
        cls.walnut = Finish.objects.create(
            slug="walnut", name_ar="جوز", name_en="Walnut", swatch_hex="#8A5A36"
        )
        cls.black = Finish.objects.create(
            slug="black-gold", name_ar="أسود", name_en="Black", swatch_hex="#1B1A18"
        )
        cls.collection = Collection.objects.create(
            slug="filora", name_ar="فيلورا", name_en="Filora"
        )
        cls.product = Product.objects.create(
            slug="filora-desk-pad",
            name_ar="دسك باد فيلورا",
            name_en="Filora Desk Pad",
            collection=cls.collection,
            product_type=ptype,
            price_egp=Decimal("1250.00"),
            show_price=True,
            is_purchasable=True,
            default_finish=cls.walnut,
        )
        cls.product.finishes.set([cls.walnut])
        cls.pen = Product.objects.create(
            slug="filora-pen-holder",
            name_ar="حامل أقلام",
            name_en="Pen Holder",
            collection=cls.collection,
            product_type=ptype,
            price_egp=Decimal("300.00"),
            show_price=True,
            is_purchasable=True,
        )
        cls.quote_only = Product.objects.create(
            slug="filora-full-set",
            name_ar="طقم فيلورا",
            name_en="Filora Full Set",
            collection=cls.collection,
            product_type=ptype,
            price_egp=Decimal("9000.00"),
            show_price=True,
            is_purchasable=False,
        )
        cls.cairo = ShippingZone.objects.create(
            governorate_ar="القاهرة", governorate_en="Cairo", fee_egp=Decimal("45.00"), order=1
        )
        cls.aswan = ShippingZone.objects.create(
            governorate_ar="أسوان", governorate_en="Aswan", fee_egp=Decimal("90"), order=2
        )
        cls.closed = ShippingZone.objects.create(
            governorate_ar="مغلق", governorate_en="Closed", fee_egp=1, is_active=False, order=3
        )
        site = SiteSettings.get_solo()
        site.company_name_ar = "شركة كنت"
        site.company_name_en = "Kent Fine Touch"
        site.sales_email = "sales@kent.example"
        site.free_shipping_threshold = Decimal("0")
        site.save()

    def setUp(self):
        cache.clear()  # rate-limit counters
        patcher = patch("apps.notifications.tasks.async_task", side_effect=run_task_now)
        self.async_task = patcher.start()
        self.addCleanup(patcher.stop)

    def payload(self, **overrides):
        data = {
            "name": "Ahmed Hassan",
            "phone": "+20 100 123 4567",
            "email": "ahmed@example.com",
            "governorate": self.cairo.pk,
            "city": "Nasr City",
            "address_line1": "12 Abbas El Akkad St.",
            "address_line2": "Floor 3",
            "notes": "Call before delivery",
            "payment_method": "COD",
            "items": [
                {"product": "filora-desk-pad", "finish": "walnut", "qty": 2},
                {"product": "filora-pen-holder", "finish": None, "qty": 1},
            ],
            "utm": {"utm_source": "google", "evil": "x"},
            "website": "",
        }
        data.update(overrides)
        return data

    def post(self, data, lang="en", **extra):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(
                f"{reverse('orders:order-create')}?lang={lang}",
                data,
                content_type="application/json",
                **extra,
            )


@override_settings(
    SALES_EMAIL="",
    SITE_URL="https://kent.example",
    BACKEND_URL="https://kent.example",
    PAYMOB=PAYMOB_OFF,
)
class OrderCreateTests(OrderFixtures, TestCase):
    def test_cod_order_created_with_server_prices_and_emails(self):
        response = self.post(self.payload())

        self.assertEqual(response.status_code, 201, response.content)
        body = response.json()
        self.assertEqual(
            set(body),
            {"reference", "payment_method", "token", "checkout_url", "total", "created_at"},
        )
        self.assertEqual(body["total"], str(Order.objects.get(reference=body["reference"]).total))
        self.assertEqual(
            body["created_at"],
            Order.objects.get(reference=body["reference"]).created_at.isoformat(),
        )
        self.assertRegex(body["reference"], rf"^KO-{timezone.localdate().year}-\d{{6}}$")
        self.assertEqual(body["payment_method"], "COD")
        self.assertIsNone(body["checkout_url"])

        order = Order.objects.get(reference=body["reference"])
        self.assertEqual(order.subtotal, Decimal("2800.00"))  # 2×1250 + 300
        self.assertEqual(order.shipping_fee, Decimal("45.00"))
        self.assertEqual(order.total, Decimal("2845.00"))
        self.assertEqual(order.payment_status, PaymentStatus.PENDING)
        self.assertEqual(order.fulfillment_status, FulfillmentStatus.NEW)
        self.assertEqual(order.language, "en")
        self.assertEqual(order.utm, {"utm_source": "google"})
        items = list(order.items.order_by("id"))
        self.assertEqual([(i.product, i.qty) for i in items], [(self.product, 2), (self.pen, 1)])
        self.assertEqual(items[0].finish, self.walnut)

        self.assertEqual(len(mail.outbox), 2)
        customer, sales = mail.outbox
        self.assertEqual(customer.to, ["ahmed@example.com"])
        self.assertIn(order.reference, customer.subject)
        self.assertIn("Filora Desk Pad", customer.body)
        self.assertIn("cash on delivery", customer.body)
        self.assertIn("2,845.00 EGP", customer.body)
        self.assertIn('dir="ltr"', customer.alternatives[0][0])
        self.assertEqual(sales.to, ["sales@kent.example"])
        self.assertEqual(sales.reply_to, ["ahmed@example.com"])
        self.assertIn("طلب شراء جديد", sales.subject)
        self.assertIn(f"https://kent.example/admin/orders/order/{order.pk}/change/", sales.body)

    def test_tampered_client_prices_are_ignored(self):
        data = self.payload(subtotal="1.00", shipping_fee="0", total="1.00")
        data["items"][0].update(unit_price="1.00", price="1.00", line_total="2.00")
        response = self.post(data)
        self.assertEqual(response.status_code, 201)
        order = Order.objects.get()
        self.assertEqual(order.total, Decimal("2845.00"))
        self.assertEqual(order.items.order_by("id").first().unit_price, Decimal("1250.00"))

    def test_non_purchasable_product_rejected(self):
        response = self.post(self.payload(items=[{"product": "filora-full-set", "qty": 1}]))
        self.assertEqual(response.status_code, 400)
        errors = response.json()["items"]
        self.assertIn("direct purchase", errors["0"]["product"][0])
        self.assertFalse(Order.objects.exists())

    def test_hidden_price_or_inactive_product_rejected(self):
        Product.objects.filter(pk=self.pen.pk).update(is_active=False)
        response = self.post(self.payload(), lang="ar")
        self.assertEqual(response.status_code, 400)
        errors = response.json()["items"]
        self.assertEqual(set(errors), {"1"})  # only failing lines, keyed by index
        self.assertEqual(errors["1"]["product"], ["هذا المنتج غير متاح."])
        self.assertEqual(
            self.post(self.payload(items=[{"product": "nope", "qty": 1}])).status_code, 400
        )

    def test_finish_must_belong_to_product(self):
        response = self.post(
            self.payload(items=[{"product": "filora-desk-pad", "finish": "black-gold", "qty": 1}])
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("finish", response.json()["items"]["0"])

    def test_qty_bounds_and_empty_cart(self):
        for qty in (0, 21):
            response = self.post(self.payload(items=[{"product": "filora-desk-pad", "qty": qty}]))
            self.assertEqual(response.status_code, 400)
            self.assertIn("qty", response.json()["items"]["0"])
        empty = self.post(self.payload(items=[])).json()
        self.assertIn("non_field_errors", empty["items"])

    def test_required_fields_and_inactive_governorate(self):
        response = self.post({}, lang="ar")
        self.assertEqual(response.status_code, 400)
        errors = response.json()
        self.assertTrue(
            {"name", "phone", "governorate", "city", "address_line1", "payment_method", "items"}
            <= set(errors)
        )
        self.assertRegex(errors["name"][0], r"[؀-ۿ]")
        closed = self.post(self.payload(governorate=self.closed.pk)).json()
        self.assertEqual(closed["governorate"], ["Please choose a valid governorate."])

    def test_shipping_fee_from_zone(self):
        self.post(self.payload(governorate=self.aswan.pk))
        order = Order.objects.get()
        self.assertEqual(order.shipping_fee, Decimal("90.00"))
        self.assertEqual(order.total, Decimal("2890.00"))

    def test_free_shipping_threshold(self):
        SiteSettings.objects.update(free_shipping_threshold=Decimal("2800"))
        self.post(self.payload())  # subtotal 2800 ≥ threshold
        self.post(self.payload(items=[{"product": "filora-pen-holder", "qty": 1}]))
        free, paid = Order.objects.order_by("id")
        self.assertEqual((free.shipping_fee, free.total), (Decimal("0"), Decimal("2800")))
        self.assertEqual((paid.shipping_fee, paid.total), (Decimal("45"), Decimal("345")))

    def test_personalization_is_stored_cleaned(self):
        Product.objects.filter(pk=self.product.pk).update(is_personalizable=True)
        items = [
            {
                "product": "filora-desk-pad",
                "qty": 1,
                "personalization": {"line1": "  Dr. Ahmed ", "style": "classic"},
            }
        ]
        self.post(self.payload(items=items))
        item = OrderItem.objects.get()
        self.assertEqual(item.personalization, {"line1": "Dr. Ahmed", "style": "classic"})
        bad = [{"product": "filora-desk-pad", "qty": 1, "personalization": ["x"]}]
        self.assertEqual(self.post(self.payload(items=bad)).status_code, 400)

    def test_personalization_adds_the_site_fee_on_personalizable_pieces(self):
        Product.objects.filter(pk=self.product.pk).update(is_personalizable=True)
        SiteSettings.objects.update(personalization_fee_egp=Decimal("300"))
        named = {"line1": "Dr. Ahmed", "line2": "CEO", "style": "classic", "price": "1"}
        items = [
            {"product": "filora-desk-pad", "qty": 2, "personalization": named},
            {"product": "filora-desk-pad", "qty": 1},
        ]
        self.assertEqual(self.post(self.payload(items=items)).status_code, 201)
        order = Order.objects.get()
        named_line, plain_line = order.items.order_by("id")
        self.assertEqual(named_line.unit_price, Decimal("1550.00"))
        self.assertEqual(plain_line.unit_price, Decimal("1250.00"))
        self.assertEqual(order.subtotal, Decimal("4350.00"))

    def test_personalization_needs_a_personalizable_piece_and_a_name(self):
        not_allowed = [
            {"product": "filora-pen-holder", "qty": 1, "personalization": {"line1": "A"}}
        ]
        response = self.post(self.payload(items=not_allowed))
        self.assertEqual(response.status_code, 400)
        Product.objects.filter(pk=self.pen.pk).update(is_personalizable=True)
        no_name = [{"product": "filora-pen-holder", "qty": 1, "personalization": {"line2": "CEO"}}]
        self.assertEqual(self.post(self.payload(items=no_name)).status_code, 400)
        self.assertFalse(Order.objects.exists())

    def test_honeypot_returns_success_but_saves_nothing(self):
        response = self.post(self.payload(website="http://spam.example"))
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.json()["reference"].startswith("KO-"))
        self.assertFalse(Order.objects.exists())
        self.assertEqual(mail.outbox, [])

    def test_rate_limit_and_origin_check(self):
        refused = self.post(self.payload(), HTTP_ORIGIN="https://evil.example")
        self.assertEqual(refused.status_code, 403)
        codes = [self.post(self.payload()).status_code for _ in range(5)]
        self.assertEqual(codes, [201] * 4 + [429])

    def test_paymob_unavailable_without_keys(self):
        response = self.post(self.payload(payment_method="PAYMOB"))
        self.assertEqual(response.status_code, 503)
        self.assertIn("Online payment is currently unavailable", response.json()["detail"])
        self.assertFalse(Order.objects.exists())

    def test_paymob_requires_email(self):
        response = self.post(self.payload(payment_method="PAYMOB", email=""))
        self.assertEqual(response.status_code, 400)
        self.assertIn("email", response.json())

    def test_shipping_zones_endpoint(self):
        response = self.client.get(reverse("orders:shipping-zone-list"), {"lang": "en"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            [
                {"id": self.cairo.pk, "governorate": "Cairo", "fee_egp": "45.00"},
                {"id": self.aswan.pk, "governorate": "Aswan", "fee_egp": "90.00"},
            ],
        )
        self.assertIn("max-age=300", response["Cache-Control"])
        ar = self.client.get(reverse("orders:shipping-zone-list"), {"lang": "ar"}).json()
        self.assertEqual(ar[0]["governorate"], "القاهرة")


@override_settings(SITE_URL="https://kent.example", PAYMOB=PAYMOB_OFF)
class OrderStatusTests(OrderFixtures, TestCase):
    def test_status_requires_matching_token(self):
        body = self.post(self.payload()).json()
        url = reverse("orders:order-status", args=[body["reference"]])

        ok = self.client.get(url, {"token": body["token"], "lang": "ar"})
        self.assertEqual(ok.status_code, 200)
        data = ok.json()
        self.assertEqual(data["reference"], body["reference"])
        self.assertEqual(data["payment_status"], "PENDING")
        self.assertEqual(data["fulfillment_status"], "NEW")
        self.assertEqual(
            (data["subtotal"], data["shipping_fee"], data["total"]), ("2800.00", "45.00", "2845.00")
        )
        self.assertEqual(data["currency"], "EGP")
        first = data["items"][0]
        self.assertEqual(first["product_slug"], "filora-desk-pad")
        self.assertEqual(first["name"], "دسك باد فيلورا")
        self.assertEqual(first["collection_name"], "فيلورا")
        self.assertEqual(first["finish_name"], "جوز")
        self.assertEqual(
            (first["qty"], first["unit_price"], first["line_total"]), (2, "1250.00", "2500.00")
        )
        self.assertIsNone(first["image"])
        self.assertIsNone(first["personalization"])
        self.assertEqual(data["delivery"]["name"], "Ahmed Hassan")
        self.assertEqual(data["delivery"]["city"], "Nasr City")
        self.assertEqual(data["delivery"]["address"], "12 Abbas El Akkad St., Floor 3")
        self.assertEqual(data["delivery"]["governorate"], str(self.cairo))
        self.assertIn("no-cache", ok["Cache-Control"])

        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.get(url, {"token": "forged"}).status_code, 404)
        other = make_token("KO-2026-999999")
        self.assertEqual(self.client.get(url, {"token": other}).status_code, 404)


@override_settings(
    SALES_EMAIL="",
    SITE_URL="https://kent.example",
    BACKEND_URL="https://kent.example",
    PAYMOB=PAYMOB_ON,
)
class PaymobTests(OrderFixtures, TestCase):
    def create_paymob_order(self):
        with patch("apps.orders.paymob.requests.post", return_value=paymob_response()) as post:
            response = self.post(self.payload(payment_method="PAYMOB"))
        self.assertEqual(response.status_code, 201, response.content)
        return response.json(), post

    def callback(self, order_obj, success=True, txn_id=101, amount=None, secret=None, **extra):
        obj = {
            "id": txn_id,
            "pending": False,
            "amount_cents": paymob.to_piasters(order_obj.total) if amount is None else amount,
            "success": success,
            "is_auth": False,
            "is_capture": False,
            "is_standalone_payment": True,
            "is_voided": False,
            "is_refunded": False,
            "is_3d_secure": True,
            "integration_id": 111,
            "has_parent_transaction": False,
            "order": {"id": 987654, "merchant_order_id": order_obj.reference},
            "created_at": "2026-12-05T18:00:00.000000",
            "currency": "EGP",
            "source_data": {"pan": "2346", "type": "card", "sub_type": "MasterCard"},
            "error_occured": False,
            "owner": 42,
            **extra,
        }
        digest = paymob.transaction_hmac(obj, secret or PAYMOB_ON["HMAC_SECRET"])
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(
                f"{reverse('orders:paymob-webhook')}?hmac={digest}",
                json.dumps({"type": "TRANSACTION", "obj": obj}),
                content_type="application/json",
            )

    def test_paymob_order_creates_intention_and_returns_checkout_url(self):
        body, post = self.create_paymob_order()
        order = Order.objects.get()
        self.assertEqual(body["payment_method"], "PAYMOB")
        self.assertEqual(
            body["checkout_url"],
            "https://accept.paymob.test/unifiedcheckout/?publicKey=pk_test_x&clientSecret=egy_csk_test_abc",
        )
        self.assertEqual(order.paymob_intention_id, "pi_test_1")
        self.assertEqual(order.paymob_order_id, "987654")
        self.assertEqual(mail.outbox, [])  # no email until the webhook says PAID

        args, kwargs = post.call_args
        self.assertEqual(args[0], "https://accept.paymob.test/v1/intention/")
        self.assertEqual(kwargs["headers"]["Authorization"], "Token sk_test_x")
        sent = kwargs["json"]
        self.assertEqual(sent["amount"], 284500)
        self.assertEqual(sent["currency"], "EGP")
        self.assertEqual(sent["payment_methods"], [111, 222])
        self.assertEqual(sent["special_reference"], order.reference)
        self.assertEqual(sum(i["amount"] for i in sent["items"]), 284500)
        self.assertEqual(sent["billing_data"]["first_name"], "Ahmed")
        self.assertEqual(sent["billing_data"]["phone_number"], "+20 100 123 4567")
        redirect = urlsplit(sent["redirection_url"])
        self.assertEqual(redirect.path, "/en/checkout/result")
        self.assertEqual(parse_qs(redirect.query)["token"], [body["token"]])
        self.assertEqual(
            sent["notification_url"], "https://kent.example/api/payments/paymob/webhook/"
        )

    def test_paymob_http_failure_is_clean_503(self):
        with patch("apps.orders.paymob.requests.post", return_value=paymob_response(400)):
            response = self.post(self.payload(payment_method="PAYMOB"))
        self.assertEqual(response.status_code, 503)
        self.assertFalse(Order.objects.exists())

    def test_valid_webhook_marks_paid_once_and_sends_emails(self):
        self.create_paymob_order()
        order = Order.objects.get()

        response = self.callback(order)
        self.assertEqual(response.status_code, 200)
        order.refresh_from_db()
        self.assertEqual(order.payment_status, PaymentStatus.PAID)
        self.assertEqual(order.paymob_transaction_id, "101")
        self.assertIsNotNone(order.paid_at)
        self.assertEqual(len(mail.outbox), 2)
        self.assertIn("Payment confirmed", mail.outbox[0].subject)

        again = self.callback(order)  # Paymob retries the same callback
        self.assertEqual(again.status_code, 200)
        self.assertTrue(again.json()["duplicate"])
        self.assertEqual(len(mail.outbox), 2)

    def test_invalid_hmac_is_refused(self):
        self.create_paymob_order()
        order = Order.objects.get()
        response = self.callback(order, secret="wrong-secret")  # noqa: S106
        self.assertEqual(response.status_code, 403)
        order.refresh_from_db()
        self.assertEqual(order.payment_status, PaymentStatus.PENDING)
        missing = self.client.post(
            reverse("orders:paymob-webhook"),
            json.dumps({"type": "TRANSACTION", "obj": {"id": 1}}),
            content_type="application/json",
        )
        self.assertEqual(missing.status_code, 403)
        self.assertEqual(mail.outbox, [])

    def test_amount_mismatch_does_not_mark_paid(self):
        self.create_paymob_order()
        order = Order.objects.get()
        self.callback(order, amount=100)
        order.refresh_from_db()
        self.assertEqual(order.payment_status, PaymentStatus.PENDING)

    def test_failed_payment_emails_retry_link_then_retry_succeeds(self):
        body, _ = self.create_paymob_order()
        order = Order.objects.get()
        self.callback(order, success=False, txn_id=201)
        order.refresh_from_db()
        self.assertEqual(order.payment_status, PaymentStatus.FAILED)
        self.assertEqual(len(mail.outbox), 1)
        failed = mail.outbox[0]
        self.assertEqual(failed.to, ["ahmed@example.com"])
        self.assertIn("not completed", failed.subject)
        self.assertIn("https://kent.example/en/checkout/result?ref=", failed.body)

        self.callback(order, success=False, txn_id=201)  # duplicate: no second email
        self.assertEqual(len(mail.outbox), 1)

        retry_url = reverse("orders:order-retry-payment", args=[order.reference])
        with (
            patch(
                "apps.orders.paymob.requests.post",
                return_value=paymob_response(intention_order_id=987655),
            ) as post,
            self.captureOnCommitCallbacks(execute=True),
        ):
            retry = self.client.post(
                retry_url, {"token": body["token"]}, content_type="application/json"
            )
        self.assertEqual(retry.status_code, 201, retry.content)
        self.assertEqual(post.call_args.kwargs["json"]["special_reference"], f"{order.reference}-2")
        order.refresh_from_db()
        self.assertEqual(order.payment_status, PaymentStatus.PENDING)

        self.callback(
            order, txn_id=202, order={"id": 987655, "merchant_order_id": f"{order.reference}-2"}
        )
        order.refresh_from_db()
        self.assertEqual(order.payment_status, PaymentStatus.PAID)
        self.assertEqual(len(mail.outbox), 3)

        bad = self.client.post(retry_url, {"token": "forged"}, content_type="application/json")
        self.assertEqual(bad.status_code, 404)

    def test_hmac_matches_documented_concatenation(self):
        obj = {"amount_cents": 100, "success": True, "order": {"id": 5}, "source_data": {}}
        message = "100" + "" * 12 + "5" + "" * 5 + "true"
        import hashlib
        import hmac as hmac_lib

        expected = hmac_lib.new(b"k", message.encode(), hashlib.sha512).hexdigest()
        self.assertEqual(paymob.transaction_hmac(obj, "k"), expected)

    def test_pending_retry_reuses_existing_checkout(self):
        body, _ = self.create_paymob_order()
        order = Order.objects.get()
        with patch("apps.orders.paymob.requests.post") as post:
            response = self.client.post(
                reverse("orders:order-retry-payment", args=[order.reference]),
                {"token": body["token"]},
                content_type="application/json",
            )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["checkout_url"], body["checkout_url"])
        post.assert_not_called()
        self.assertEqual(order.payment_attempts.count(), 1)

    def test_timeout_preserves_order_and_blocks_blind_retry(self):
        import requests

        with patch("apps.orders.paymob.requests.post", side_effect=requests.Timeout):
            response = self.post(self.payload(payment_method="PAYMOB"))
        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertIsNone(body["checkout_url"])
        order = Order.objects.get()
        self.assertEqual(order.payment_status, PaymentStatus.PENDING)
        self.assertEqual(order.payment_attempts.get().state, PaymentAttempt.State.UNKNOWN)
        with patch("apps.orders.paymob.requests.post") as post:
            retry = self.client.post(
                reverse("orders:order-retry-payment", args=[order.reference]),
                {"token": body["token"]},
                content_type="application/json",
            )
        self.assertEqual(retry.status_code, 503)
        post.assert_not_called()

    def test_unsigned_reference_cannot_redirect_payment_to_other_order(self):
        self.create_paymob_order()
        first = Order.objects.get()
        with patch(
            "apps.orders.paymob.requests.post",
            return_value=paymob_response(intention_order_id=987655),
        ):
            self.post(self.payload(payment_method="PAYMOB"))
        second = Order.objects.exclude(pk=first.pk).get()
        self.callback(first, order={"id": 987654, "merchant_order_id": second.reference})
        first.refresh_from_db()
        second.refresh_from_db()
        self.assertEqual(first.payment_status, PaymentStatus.PAID)
        self.assertEqual(second.payment_status, PaymentStatus.PENDING)

    def test_wrong_integration_is_rejected(self):
        self.create_paymob_order()
        order = Order.objects.get()
        self.assertEqual(self.callback(order, integration_id=999).status_code, 403)
        order.refresh_from_db()
        self.assertEqual(order.payment_status, PaymentStatus.PENDING)

    def test_auth_refund_void_and_pending_are_not_sales(self):
        self.create_paymob_order()
        order = Order.objects.get()
        for extra in (
            {"is_auth": True},
            {"is_refunded": True},
            {"is_voided": True},
            {"pending": True},
            {"has_parent_transaction": True},
        ):
            self.callback(order, **extra)
            order.refresh_from_db()
            self.assertEqual(order.payment_status, PaymentStatus.PENDING)
        self.assertEqual(mail.outbox, [])

    def test_missing_currency_does_not_mark_paid(self):
        self.create_paymob_order()
        order = Order.objects.get()
        self.callback(order, currency=None)
        order.refresh_from_db()
        self.assertEqual(order.payment_status, PaymentStatus.PENDING)
        self.assertEqual(order.payment_attempts.get().state, PaymentAttempt.State.REVIEW)

    def test_same_transaction_can_progress_from_failed_to_success(self):
        self.create_paymob_order()
        order = Order.objects.get()
        self.callback(order, success=False)
        self.callback(order, success=True)
        order.refresh_from_db()
        self.assertEqual(order.payment_status, PaymentStatus.PAID)

    def test_old_attempt_failure_cannot_fail_current_retry(self):
        body, _ = self.create_paymob_order()
        order = Order.objects.get()
        self.callback(order, success=False, txn_id=201)
        with patch(
            "apps.orders.paymob.requests.post",
            return_value=paymob_response(intention_order_id=987655),
        ):
            self.client.post(
                reverse("orders:order-retry-payment", args=[order.reference]),
                {"token": body["token"]},
                content_type="application/json",
            )
        self.callback(order, success=False, txn_id=202)
        order.refresh_from_db()
        self.assertEqual(order.payment_status, PaymentStatus.PENDING)
        self.callback(order, success=True, txn_id=203)
        order.refresh_from_db()
        self.assertEqual(order.payment_status, PaymentStatus.PAID)

    def test_refunded_order_never_regresses_to_paid(self):
        self.create_paymob_order()
        order = Order.objects.get()
        order.payment_status = PaymentStatus.REFUNDED
        order.save()
        self.callback(order)
        order.refresh_from_db()
        self.assertEqual(order.payment_status, PaymentStatus.REFUNDED)

    def test_malformed_hmac_returns_403_not_server_error(self):
        response = self.client.post(
            reverse("orders:paymob-webhook"),
            json.dumps({"obj": {"id": 1}, "hmac": "not-a-digest"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)

    def test_missing_hmac_secret_prevents_checkout_and_demo_fallback(self):
        with override_settings(
            PAYMOB={**PAYMOB_ON, "HMAC_SECRET": ""}, DEBUG=True, PAYMENT_DEMO=True
        ):
            self.assertFalse(paymob.is_configured())
            self.assertEqual(self.post(self.payload(payment_method="PAYMOB")).status_code, 503)


class SeedShippingZonesTests(TestCase):
    def test_seeds_27_governorates_idempotently(self):
        with override_settings(SHIPPING_FEE="0"):
            call_command("seed_shipping_zones", stdout=StringIO())
        self.assertEqual(ShippingZone.objects.count(), 27)
        cairo = ShippingZone.objects.get(governorate_en="Cairo")
        self.assertEqual(cairo.governorate_ar, "القاهرة")
        self.assertEqual(cairo.fee_egp, Decimal("0"))
        ShippingZone.objects.filter(pk=cairo.pk).update(fee_egp=60)
        with override_settings(SHIPPING_FEE="50"):
            call_command("seed_shipping_zones", stdout=StringIO())
            self.assertEqual(ShippingZone.objects.count(), 27)
            cairo.refresh_from_db()
            self.assertEqual(cairo.fee_egp, Decimal("60"))  # admin edit kept
            call_command("seed_shipping_zones", "--force", stdout=StringIO())
        cairo.refresh_from_db()
        self.assertEqual(cairo.fee_egp, Decimal("50"))


class OrdersAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user("boss", password="x" * 12, is_staff=True)
        cls.admin.groups.add(Group.objects.get(name=ADMIN_GROUP))
        cls.sales = User.objects.create_user("sales", password="x" * 12, is_staff=True)
        cls.sales.groups.add(Group.objects.get(name=SALES_GROUP))
        zone = ShippingZone.objects.create(governorate_ar="القاهرة", governorate_en="Cairo")
        cls.order = Order.objects.create(
            name="Sara",
            phone="+201001234567",
            governorate=zone,
            city="Maadi",
            address_line1="Street 9",
            subtotal=100,
            shipping_fee=0,
            total=100,
            payment_method="COD",
        )

    def change_url(self):
        return reverse("admin:orders_order_change", args=[self.order.pk])

    def test_sales_group_permissions(self):
        codenames = set(
            Group.objects.get(name=SALES_GROUP)
            .permissions.filter(content_type__app_label="orders")
            .values_list("codename", flat=True)
        )
        self.assertEqual(
            codenames, {"view_order", "change_order", "view_orderitem", "change_orderitem"}
        )

    def test_sales_can_only_change_fulfillment_and_notes(self):
        self.client.force_login(self.sales)
        response = self.client.get(self.change_url())
        self.assertEqual(response.status_code, 200)
        form = response.context["adminform"].form
        self.assertEqual(set(form.fields), {"fulfillment_status", "internal_notes", "assigned_to"})

        self.client.post(
            self.change_url(),
            {
                "fulfillment_status": "SHIPPED",
                "internal_notes": "Courier booked",
                "assigned_to": "",
                "payment_status": "PAID",
                "total": "1",
                "name": "Changed",
                "items-TOTAL_FORMS": "0",
                "items-INITIAL_FORMS": "0",
            },
        )
        self.order.refresh_from_db()
        self.assertEqual(self.order.fulfillment_status, "SHIPPED")
        self.assertEqual(self.order.internal_notes, "Courier booked")
        self.assertEqual(self.order.payment_status, "PENDING")
        self.assertEqual(self.order.total, Decimal("100"))
        self.assertEqual(self.order.name, "Sara")

    def test_sales_cannot_add_delete_or_see_shipping_zones(self):
        self.client.force_login(self.sales)
        self.assertEqual(self.client.get(reverse("admin:orders_order_add")).status_code, 403)
        delete = reverse("admin:orders_order_delete", args=[self.order.pk])
        self.assertEqual(self.client.get(delete).status_code, 403)
        zones = reverse("admin:orders_shippingzone_changelist")
        self.assertEqual(self.client.get(zones).status_code, 403)

    def test_admin_edits_payment_status_but_not_money(self):
        self.client.force_login(self.admin)
        form = self.client.get(self.change_url()).context["adminform"].form
        self.assertIn("payment_status", form.fields)
        self.assertIn("name", form.fields)
        self.assertNotIn("total", form.fields)
        self.assertNotIn("payment_method", form.fields)

    def test_changelists_render(self):
        self.client.force_login(self.admin)
        orders = self.client.get(
            reverse("admin:orders_order_changelist"), {"payment_status__exact": "PENDING"}
        )
        self.assertContains(orders, self.order.reference)
        zones = self.client.get(reverse("admin:orders_shippingzone_changelist"))
        self.assertContains(zones, "القاهرة")
