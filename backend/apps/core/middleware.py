from django.conf import settings
from django.middleware.locale import LocaleMiddleware
from django.utils import translation

API_PREFIX = "/api/"


class AdminLocaleMiddleware(LocaleMiddleware):
    """Default the admin to Arabic, while honoring an explicit language choice."""

    def process_request(self, request):
        super().process_request(request)
        if request.path.startswith(f"/{settings.ADMIN_PATH}/"):
            language = request.COOKIES.get(settings.LANGUAGE_COOKIE_NAME)
            if language not in {"ar", "en"}:
                language = "ar"
            translation.activate(language)
            request.LANGUAGE_CODE = language


class ApiLanguageMiddleware:
    """API language comes from ``?lang=ar|en`` (default ``ar``), not cookies or headers.

    Responses then carry already-localized fields (``name``, not ``name_ar``) — spec §11.
    """

    def __init__(self, get_response):
        self.get_response = get_response
        self.languages = {code for code, _ in settings.LANGUAGES}

    def __call__(self, request):
        if not request.path.startswith(API_PREFIX):
            return self.get_response(request)
        lang = request.GET.get("lang", settings.LANGUAGE_CODE)
        if lang not in self.languages:
            lang = settings.LANGUAGE_CODE
        with translation.override(lang):
            request.LANGUAGE_CODE = lang
            response = self.get_response(request)
        response.headers["Content-Language"] = lang
        return response
