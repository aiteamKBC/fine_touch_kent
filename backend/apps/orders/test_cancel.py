"""Customer cancellation from the order page, and the refund the admin then confirms."""

from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from apps.core.models import SiteSettings

from .models import FulfillmentStatus, Order, PaymentStatus
from .services import cancellation, confirm_refund, refunds_pending
from .tests import PAYMOB_OFF, OrderFixtures


@override_settings(
    SALES_EMAIL="",
    SITE_URL="https://kent.example",
    BACKEND_URL="https://kent.example",
    PAYMOB=PAYMOB_OFF,
)
class CustomerCancelTests(OrderFixtures, TestCase):
    def place(self, **overrides):
        body = self.post(self.payload(**overrides)).json()
        return Order.objects.get(reference=body["reference"]), body["token"]

    def cancel(self, order, token):
        return self.client.post(
            f"{reverse('orders:order-cancel', args=[order.reference])}?lang=en",
            {"token": token},
            content_type="application/json",
        )

    def pay(self, order):
        Order.objects.filter(pk=order.pk).update(
            payment_method="PAYMOB", payment_status=PaymentStatus.PAID, paid_at=timezone.now()
        )
        order.refresh_from_db()

    def age(self, order, hours):
        Order.objects.filter(pk=order.pk).update(created_at=timezone.now() - timedelta(hours=hours))
        order.refresh_from_db()

    def test_status_shows_the_terms(self):
        order, token = self.place()
        data = self.client.get(
            reverse("orders:order-status", args=[order.reference]), {"token": token}
        ).json()
        terms = data["cancellation"]
        self.assertTrue(terms["allowed"])
        self.assertTrue(terms["within_free_window"])
        self.assertEqual(terms["fee_percent"], 10.0)
        self.assertEqual((terms["fee"], terms["refund"]), ("0", "0"))  # COD: nothing paid
        self.assertIsNone(terms["cancelled_at"])
        self.assertIsNone(terms["refund_due"])

    def test_cash_on_delivery_cancels_with_nothing_to_refund(self):
        self.product.track_stock = True
        self.product.stock_quantity = 5
        self.product.save()
        order, token = self.place()
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 3)

        response = self.cancel(order, token)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["fulfillment_status"], "CANCELLED")
        self.assertFalse(response.json()["cancellation"]["allowed"])
        order.refresh_from_db()
        self.assertEqual(order.fulfillment_status, FulfillmentStatus.CANCELLED)
        self.assertIsNotNone(order.cancelled_at)
        self.assertEqual(order.cancel_fee, Decimal("0"))
        self.assertIsNone(order.refund_due)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 5)  # given back
        # A COD order cancelled late still costs nothing: nothing was paid.
        late, late_token = self.place()
        self.age(late, 100)
        self.assertEqual(self.cancel(late, late_token).status_code, 200)
        late.refresh_from_db()
        self.assertEqual(late.cancel_fee, Decimal("0"))

    def test_paid_order_within_the_window_is_refunded_in_full(self):
        order, token = self.place()
        self.pay(order)
        self.age(order, 47)
        self.assertEqual(self.cancel(order, token).status_code, 200)
        order.refresh_from_db()
        self.assertEqual(order.cancel_fee, Decimal("0"))
        self.assertEqual(order.refund_due, order.total)
        self.assertIn(order, refunds_pending())

    def test_paid_order_after_the_window_keeps_the_fee(self):
        order, token = self.place()  # total 2845.00
        self.pay(order)
        self.age(order, 49)
        terms = cancellation(order)
        self.assertFalse(terms["within_free_window"])
        self.assertEqual(terms["fee"], Decimal("284.50"))
        response = self.cancel(order, token)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["cancellation"]["refund_due"], "2560.50")
        order.refresh_from_db()
        self.assertEqual(order.cancel_fee, Decimal("284.50"))
        self.assertEqual(order.refund_due, Decimal("2560.50"))

    def test_window_and_fee_come_from_site_settings(self):
        site = SiteSettings.get_solo()
        site.cancel_free_hours = 24
        site.cancel_fee_percent = Decimal("15")
        site.save()
        order, _token = self.place()
        self.pay(order)
        self.age(order, 25)
        terms = cancellation(order)
        self.assertFalse(terms["within_free_window"])
        self.assertEqual(terms["fee"], Decimal("426.75"))

    def test_no_cancelling_once_shipped_or_twice(self):
        order, token = self.place()
        Order.objects.filter(pk=order.pk).update(fulfillment_status=FulfillmentStatus.SHIPPED)
        response = self.cancel(order, token)
        self.assertEqual(response.status_code, 409)
        self.assertIn("no longer be cancelled", response.json()["detail"])
        order.refresh_from_db()
        self.assertEqual(order.fulfillment_status, FulfillmentStatus.SHIPPED)

        other, other_token = self.place()
        self.assertEqual(self.cancel(other, other_token).status_code, 200)
        self.assertEqual(self.cancel(other, other_token).status_code, 409)

    def test_needs_the_order_token(self):
        order, _token = self.place()
        self.assertEqual(self.cancel(order, "forged").status_code, 404)
        order.refresh_from_db()
        self.assertEqual(order.fulfillment_status, FulfillmentStatus.NEW)

    def test_admin_confirms_the_refund(self):
        order, token = self.place()
        self.pay(order)
        self.cancel(order, token)
        order.refresh_from_db()
        self.assertTrue(confirm_refund(order))
        order.refresh_from_db()
        self.assertEqual(order.payment_status, PaymentStatus.REFUNDED)
        self.assertIsNotNone(order.refunded_at)
        self.assertIsNone(order.refund_due)
        self.assertNotIn(order, refunds_pending())
        self.assertFalse(confirm_refund(order))  # once only

    def test_admin_pages_list_and_confirm_refunds(self):
        admin = User.objects.create_superuser("boss", "boss@kent.example", "x")
        self.client.force_login(admin)
        order, token = self.place()
        self.pay(order)
        self.cancel(order, token)

        changelist = reverse("admin:orders_order_changelist")
        listing = self.client.get(changelist, {"refund": "pending"})
        self.assertEqual(listing.status_code, 200)
        self.assertContains(listing, order.reference)
        page = self.client.get(reverse("admin:orders_order_change", args=[order.pk]))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "2,845.00 EGP")
        self.assertContains(page, "?refund=pending")  # the header notification

        url = reverse("admin:orders_order_confirm_refund_action", args=[order.pk])
        self.assertEqual(self.client.get(url).status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.payment_status, PaymentStatus.REFUNDED)
        self.assertNotContains(self.client.get(changelist, {"refund": "pending"}), order.reference)
