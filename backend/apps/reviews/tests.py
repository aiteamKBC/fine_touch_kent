from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from apps.orders.models import Order, ShippingZone
from apps.orders.services import make_token

from .models import Review, ReviewKind


class ReviewApiTests(TestCase):
    def _post(self, payload):
        # No Origin header → treated as same-site (see core.forms_api.origin_is_trusted).
        return self.client.post(reverse("reviews:review-create"), payload, content_type="application/json")

    def test_anyone_can_post_a_site_note(self):
        res = self._post({"kind": "SITE", "author_name": "A", "comment": "nice site"})
        self.assertEqual(res.status_code, 201)
        review = Review.objects.get()
        self.assertEqual(review.kind, ReviewKind.SITE)
        self.assertIsNone(review.order)
        self.assertFalse(review.is_published)  # never auto-published

    def test_order_rating_requires_stars(self):
        res = self._post({"kind": "ORDER", "author_name": "A", "comment": "no stars"})
        self.assertEqual(res.status_code, 400)
        self.assertFalse(Review.objects.exists())

    def test_rating_out_of_range_rejected(self):
        res = self._post({"kind": "ORDER", "author_name": "A", "rating": 9})
        self.assertEqual(res.status_code, 400)

    def test_links_the_order_only_with_a_valid_token(self):
        zone = ShippingZone.objects.create(governorate="Cairo", fee_egp=Decimal("0"))
        order = Order.objects.create(
            reference="KO-2026-009999",
            name="Buyer",
            phone="01000000000",
            governorate=zone,
            city="Cairo",
            address_line1="x",
            subtotal=Decimal("100"),
            shipping_fee=Decimal("0"),
            total=Decimal("100"),
        )
        token = make_token(order.reference)
        ok = self._post({
            "kind": "ORDER", "author_name": "A", "rating": 5,
            "order_reference": order.reference, "order_token": token,
        })
        self.assertEqual(ok.status_code, 201)
        self.assertEqual(Review.objects.get().order_id, order.id)

        Review.objects.all().delete()
        bad = self._post({
            "kind": "ORDER", "author_name": "A", "rating": 5,
            "order_reference": order.reference, "order_token": "forged",
        })
        self.assertEqual(bad.status_code, 201)  # still accepted, just not linked
        self.assertIsNone(Review.objects.get().order_id)

    def test_published_endpoint_shows_only_published(self):
        Review.objects.create(kind=ReviewKind.ORDER, author_name="Shown", rating=5, is_published=True)
        Review.objects.create(kind=ReviewKind.ORDER, author_name="Hidden", rating=4, is_published=False)
        res = self.client.get(reverse("reviews:reviews-published"))
        self.assertEqual(res.status_code, 200)
        names = [row["author_name"] for row in res.json()]
        self.assertEqual(names, ["Shown"])


class ReviewModelTests(TestCase):
    def test_mark_replied_stamps_once(self):
        review = Review.objects.create(kind=ReviewKind.SITE, author_name="A", comment="hi")
        self.assertFalse(review.is_replied)
        review.reply = "thanks"
        review.mark_replied(None)
        self.assertTrue(review.is_replied)
        self.assertIsNotNone(review.replied_at)
        # clearing the reply clears the stamp
        review.reply = ""
        review.mark_replied(None)
        self.assertIsNone(review.replied_at)
