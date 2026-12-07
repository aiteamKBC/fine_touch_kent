"""Stock, the development payment page, the site's admin/customer switch and the demo shop."""

from decimal import Decimal
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth.models import Group, User
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.catalog.models import Product
from apps.core.roles import ADMIN_GROUP

from . import services
from .models import FulfillmentStatus, Order, PaymentStatus
from .services import make_token
from .tests import PAYMOB_OFF, OrderFixtures

DEMO_ON = {"DEBUG": True, "PAYMENT_DEMO": True, "PAYMOB": PAYMOB_OFF}


@override_settings(SALES_EMAIL="", SITE_URL="https://kent.example", PAYMOB=PAYMOB_OFF)
class StockTests(OrderFixtures, TestCase):
    def track(self, product, qty):
        product.track_stock = True
        product.stock_quantity = qty
        product.save(update_fields=["track_stock", "stock_quantity"])

    def test_order_takes_stock_and_untracked_products_are_unlimited(self):
        self.track(self.product, 5)
        response = self.post(self.payload())
        self.assertEqual(response.status_code, 201, response.content)
        self.product.refresh_from_db()
        self.pen.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 3)
        self.assertEqual(self.pen.stock_quantity, 0)  # not tracked: never touched
        order = Order.objects.get(reference=response.json()["reference"])
        self.assertTrue(order.stock_reserved)

    def test_not_enough_stock_is_refused_with_the_count_left(self):
        self.track(self.product, 1)
        response = self.post(self.payload(), lang="ar")
        self.assertEqual(response.status_code, 400)
        self.assertIn("1", str(response.json()))
        self.track(self.product, 0)
        response = self.post(self.payload(), lang="ar")
        self.assertEqual(response.status_code, 400)
        self.assertIn("غير متوفر", str(response.json()))
        self.assertFalse(Order.objects.exists())

    def test_stock_sold_between_validation_and_saving_is_a_409(self):
        self.track(self.product, 5)
        real = services.price_lines

        def sold_meanwhile(items):
            Product.objects.filter(pk=self.product.pk).update(stock_quantity=0)
            return real(items)

        with patch("apps.orders.services.price_lines", side_effect=sold_meanwhile):
            response = self.post(self.payload())
        self.assertEqual(response.status_code, 409, response.content)
        self.assertFalse(Order.objects.exists())

    def test_admin_cancel_returns_stock_and_reopening_takes_it_again(self):
        self.track(self.product, 5)
        reference = self.post(self.payload()).json()["reference"]
        order = Order.objects.get(reference=reference)
        admin = User.objects.create_user("boss", password="x" * 12, is_staff=True)
        admin.groups.add(Group.objects.get(name=ADMIN_GROUP))
        self.client.force_login(admin)
        url = reverse("admin:orders_order_change", args=[order.pk])
        form = self.client.get(url).context["adminform"].form

        def save(fulfillment):
            data = {name: form.initial.get(name) or "" for name in form.fields}
            data.update(
                {
                    "fulfillment_status": fulfillment,
                    "governorate": order.governorate_id,
                    "items-TOTAL_FORMS": "0",
                    "items-INITIAL_FORMS": "0",
                }
            )
            response = self.client.post(url, data)
            self.assertEqual(response.status_code, 302, response.content[:2000])
            self.product.refresh_from_db()
            order.refresh_from_db()

        save(FulfillmentStatus.CANCELLED)
        self.assertEqual(self.product.stock_quantity, 5)
        self.assertFalse(order.stock_reserved)
        save(FulfillmentStatus.PROCESSING)
        self.assertEqual(self.product.stock_quantity, 3)
        self.assertTrue(order.stock_reserved)

    def test_public_tiles_show_stock(self):
        self.track(self.product, 2)
        response = self.client.get(reverse("catalog:product-list"))
        tiles = {t["slug"]: t for t in response.json()["results"]}
        self.assertEqual(tiles["filora-desk-pad"]["stock_left"], 2)
        self.assertTrue(tiles["filora-desk-pad"]["in_stock"])
        self.assertIsNone(tiles["filora-pen-holder"]["stock_left"])
        self.assertTrue(tiles["filora-pen-holder"]["in_stock"])


@override_settings(SALES_EMAIL="", SITE_URL="https://kent.example", **DEMO_ON)
class DemoPaymentTests(OrderFixtures, TestCase):
    def online_order(self):
        response = self.post(self.payload(payment_method="PAYMOB"))
        self.assertEqual(response.status_code, 201, response.content)
        body = response.json()
        self.assertIn("/api/payments/demo/", body["checkout_url"])
        return Order.objects.get(reference=body["reference"]), body["token"]

    def demo_url(self, order, token):
        return reverse("orders:demo-payment", args=[order.reference]) + f"?token={token}"

    def test_page_shows_the_order_and_paying_marks_it_paid(self):
        order, token = self.online_order()
        page = self.client.get(self.demo_url(order, token))
        self.assertContains(page, order.reference)
        self.assertContains(page, "4987 6543 2109 8765")
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(self.demo_url(order, token), {"outcome": "success"})
        self.assertEqual(response.status_code, 302)
        self.assertIn("checkout/result", response["Location"])
        order.refresh_from_db()
        self.assertEqual(order.payment_status, PaymentStatus.PAID)
        self.assertContains(self.client.get(self.demo_url(order, token)), "already paid")

    def test_declined_card_marks_it_failed(self):
        order, token = self.online_order()
        self.client.post(self.demo_url(order, token), {"outcome": "fail"})
        order.refresh_from_db()
        self.assertEqual(order.payment_status, PaymentStatus.FAILED)

    def test_wrong_token_or_cash_order_is_404(self):
        order, _token = self.online_order()
        self.assertEqual(self.client.get(self.demo_url(order, "bad")).status_code, 404)
        cash = Order.objects.get(reference=self.post(self.payload()).json()["reference"])
        url = self.demo_url(cash, make_token(cash.reference))
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_off_outside_development(self):
        order, token = self.online_order()
        with override_settings(DEBUG=False):
            self.assertEqual(self.client.get(self.demo_url(order, token)).status_code, 404)
            response = self.post(self.payload(payment_method="PAYMOB"))
            self.assertEqual(response.status_code, 503)


class SessionTests(TestCase):
    url = "/api/session/"

    @override_settings(DEBUG=False, BACKEND_URL="https://kent.example")
    def test_visitors_never_get_the_admin_address(self):
        body = self.client.get(self.url).json()
        self.assertEqual(body, {"is_staff": False, "name": "", "admin_url": None})

    @override_settings(DEBUG=False, BACKEND_URL="https://kent.example")
    def test_staff_get_it(self):
        user = User.objects.create_user("mona", password="x" * 12, is_staff=True)
        self.client.force_login(user)
        body = self.client.get(self.url).json()
        self.assertTrue(body["is_staff"])
        self.assertEqual(body["admin_url"], "https://kent.example" + reverse("admin:index"))

    @override_settings(DEBUG=True, BACKEND_URL="http://127.0.0.1:8000")
    def test_local_development_shows_the_switch(self):
        response = self.client.get(self.url)
        self.assertTrue(response.json()["admin_url"].startswith("http://127.0.0.1:8000/"))
        self.assertIn("no-cache", response["Cache-Control"])


class DemoShopCommandTests(OrderFixtures, TestCase):
    def test_apply_then_clear_restores_everything(self):
        before = {
            p.slug: (p.price_egp, p.is_purchasable, p.track_stock, p.stock_quantity)
            for p in Product.objects.all()
        }
        fees = {z.pk: z.fee_egp for z in self.cairo.__class__.objects.all()}
        with (
            TemporaryDirectory() as media,
            override_settings(DEBUG=True, PRIVATE_MEDIA_ROOT=media, MEDIA_ROOT=media),
        ):
            call_command("seed_demo_shop", stdout=StringIO())
            self.assertTrue(Product.objects.filter(track_stock=True).exists())
            self.assertFalse(Product.objects.filter(price_egp=None).exists())
            self.assertTrue(Order.objects.filter(internal_notes__contains="[DEMO ORDER]"))
            with self.assertRaises(CommandError):
                call_command("seed_demo_shop", stdout=StringIO())
            call_command("seed_demo_shop", "--clear", stdout=StringIO())
            self.assertFalse((Path(media) / "demo-shop-backup.json").exists())
        after = {
            p.slug: (p.price_egp, p.is_purchasable, p.track_stock, p.stock_quantity)
            for p in Product.objects.all()
        }
        self.assertEqual(after, before)
        self.assertEqual({z.pk: z.fee_egp for z in self.cairo.__class__.objects.all()}, fees)
        self.assertFalse(Order.objects.exists())

    @override_settings(DEBUG=False)
    def test_refused_outside_development(self):
        with self.assertRaises(CommandError):
            call_command("seed_demo_shop", stdout=StringIO())
        self.assertEqual(self.product.price_egp, Decimal("1250.00"))
