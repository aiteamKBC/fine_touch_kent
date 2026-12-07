from django.test import RequestFactory, SimpleTestCase, override_settings

from .forms_api import origin_is_trusted


@override_settings(
    ALLOWED_HOSTS=["testserver"],
    SITE_URL="https://example.test",
    CSRF_TRUSTED_ORIGINS=[],
    CORS_ALLOWED_ORIGINS=[],
)
class FormOriginTests(SimpleTestCase):
    def test_malformed_origins_are_rejected_without_crashing(self):
        for value in ("https://[broken", "https://[not-an-ip]/", "null", "not-a-url"):
            with self.subTest(origin=value):
                request = RequestFactory().post("/api/quotes/", HTTP_ORIGIN=value)
                self.assertFalse(origin_is_trusted(request))

    def test_trusted_site_is_accepted_and_other_sites_are_rejected(self):
        for value, expected in (
            ("https://example.test", True),
            ("https://unrelated.test", False),
            ("https://example.test.unrelated.test", False),
        ):
            with self.subTest(origin=value):
                request = RequestFactory().post("/api/quotes/", HTTP_ORIGIN=value)
                self.assertEqual(origin_is_trusted(request), expected)

    def test_malformed_referer_is_rejected_without_crashing(self):
        request = RequestFactory().post("/api/quotes/", HTTP_REFERER="https://[broken")
        self.assertFalse(origin_is_trusted(request))
