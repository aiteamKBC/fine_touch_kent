from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.catalog.models import Collection, Product, ProductType

from .models import QuoteRequest


@override_settings(
    CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}},
    FORM_RATE_LIMIT="100/m",
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
)
class QuoteIntegrityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.collection = Collection.objects.create(slug="qa-main", name_ar="مجموعة")
        cls.other_collection = Collection.objects.create(slug="qa-other", name_ar="أخرى")
        product_type = ProductType.objects.create(slug="qa-pad", name_ar="مسند")
        cls.product = Product.objects.create(
            slug="qa-product",
            name_ar="منتج",
            collection=cls.collection,
            product_type=product_type,
        )

    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.queue = self.enterContext(patch("apps.leads.views.queue_quote_emails"))
        self.payload = {
            "name": "QA visitor",
            "phone": "+201001234567",
            "country": "EG",
            "product": self.product.slug,
        }

    def test_quote_infers_collection_and_queues_notification(self):
        response = self.client.post("/api/quotes/?lang=en", self.payload, format="json")

        self.assertEqual(response.status_code, 201, response.data)
        quote = QuoteRequest.objects.get()
        self.assertEqual(quote.collection_id, self.collection.pk)
        self.assertEqual(quote.language, "en")
        self.assertEqual(response.data["reference"], quote.reference)
        self.queue.assert_called_once_with(quote)

    def test_mismatched_product_collection_is_rejected(self):
        response = self.client.post(
            "/api/quotes/",
            {**self.payload, "collection": self.other_collection.slug},
            format="json",
        )

        self.assertEqual(response.status_code, 400, response.data)
        self.assertIn("collection", response.data)
        self.assertFalse(QuoteRequest.objects.exists())
        self.queue.assert_not_called()

    def test_honeypot_does_not_create_a_lead_or_send_notifications(self):
        response = self.client.post(
            "/api/quotes/", {**self.payload, "website": "https://bot.invalid"}, format="json"
        )

        self.assertEqual(response.status_code, 201)
        self.assertFalse(QuoteRequest.objects.exists())
        self.queue.assert_not_called()

    def test_malformed_origin_returns_403_without_creating_a_lead(self):
        response = self.client.post(
            "/api/quotes/", self.payload, format="json", HTTP_ORIGIN="https://[broken"
        )

        self.assertEqual(response.status_code, 403)
        self.assertFalse(QuoteRequest.objects.exists())
        self.queue.assert_not_called()
