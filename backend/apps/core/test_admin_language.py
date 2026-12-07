from django.conf import settings
from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase
from django.utils import translation

from .middleware import AdminLocaleMiddleware


class AdminLanguageTests(SimpleTestCase):
    def tearDown(self):
        translation.deactivate()

    def language(self, cookie=None, path=None):
        request = RequestFactory().get(
            path or f"/{settings.ADMIN_PATH}/", HTTP_ACCEPT_LANGUAGE="en-US,en;q=0.9"
        )
        if cookie is not None:
            request.COOKIES[settings.LANGUAGE_COOKIE_NAME] = cookie
        response = AdminLocaleMiddleware(
            lambda r: HttpResponse(f"{r.LANGUAGE_CODE}:{translation.get_language_bidi()}")
        )(request)
        return response.content.decode()

    def test_arabic_default_ignores_browser_english(self):
        self.assertEqual(self.language(), "ar:True")

    def test_explicit_english_and_arabic(self):
        self.assertEqual(self.language("en"), "en:False")
        self.assertEqual(self.language("ar"), "ar:True")

    def test_invalid_cookie_uses_arabic(self):
        self.assertEqual(self.language("fr"), "ar:True")

    def test_nested_admin_pages_and_login_use_same_default(self):
        self.assertEqual(self.language(path=f"/{settings.ADMIN_PATH}/login/"), "ar:True")
        self.assertEqual(self.language(path=f"/{settings.ADMIN_PATH}/catalog/product/"), "ar:True")
