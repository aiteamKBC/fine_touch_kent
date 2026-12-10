"""
Shared protection for public form endpoints (spec §11, §13.5):
rate limit 5/min per IP, honeypot field, and a same-site Origin check
(the endpoints are session-less, so there is no cookie to forge — the Origin
check stops other sites from posting through a visitor's browser).
"""

import secrets
from urllib.parse import urlsplit

from django.conf import settings
from django.utils import timezone, translation
from django_ratelimit.core import is_ratelimited
from rest_framework import status
from rest_framework.response import Response

HONEYPOT_FIELD = "website"

MESSAGES = {
    "rate_limited": {
        "ar": "لقد أرسلتم طلبات كثيرة خلال وقت قصير. يُرجى المحاولة بعد دقيقة.",
        "en": "Too many requests in a short time. Please try again in a minute.",
    },
    "rate_limited_later": {
        "ar": "لقد أرسلتم طلبات كثيرة. يُرجى المحاولة بعد قليل.",
        "en": "Too many requests. Please try again a little later.",
    },
    "bad_origin": {
        "ar": "تعذّر قبول الطلب من هذا المصدر.",
        "en": "This request cannot be accepted from this origin.",
    },
    "invalid_phone": {"ar": "رقم الموبايل غير صحيح", "en": "Invalid mobile number"},
    "invalid_finish": {
        "ar": "اللون المختار غير متاح لهذا المنتج.",
        "en": "The selected finish is not available for this product.",
    },
    "invalid_collection": {
        "ar": "المنتج لا ينتمي إلى المجموعة المختارة.",
        "en": "The product does not belong to the selected collection.",
    },
}


def msg(code: str) -> str:
    lang = translation.get_language() or settings.LANGUAGE_CODE
    texts = MESSAGES[code]
    return texts.get(lang[:2], texts["ar"])


def _origin_of(url: str) -> str | None:
    try:
        parts = urlsplit(url)
    except ValueError:
        return None
    if not parts.scheme or not parts.netloc:
        return None
    return f"{parts.scheme}://{parts.netloc}".lower()


def trusted_origins(request) -> set[str]:
    origins = {o.lower().rstrip("/") for o in getattr(settings, "CSRF_TRUSTED_ORIGINS", [])}
    origins |= {o.lower().rstrip("/") for o in getattr(settings, "CORS_ALLOWED_ORIGINS", [])}
    if site := _origin_of(settings.SITE_URL):
        origins.add(site)
    origins.add(f"{request.scheme}://{request.get_host()}".lower())
    return origins


def origin_is_trusted(request) -> bool:
    """Browsers always send Origin (or at least Referer) on cross-site POSTs; a request
    without either did not come from another site's page."""
    header = request.META.get("HTTP_ORIGIN") or request.META.get("HTTP_REFERER")
    if not header or header == "null":
        return header is None
    origin = _origin_of(header)
    return origin is not None and origin in trusted_origins(request)


def guard_form_post(request, group: str, rate: str | None = None):
    """Return an error Response if the POST must be refused, else None.

    rate: this endpoint's own limit (e.g. "3/h"); default FORM_RATE_LIMIT."""
    django_request = getattr(request, "_request", request)
    limited = is_ratelimited(
        django_request,
        group=f"form:{group}",
        key="ip",
        rate=rate or settings.FORM_RATE_LIMIT,
        method="POST",
        increment=True,
    )
    if limited:
        code = "rate_limited_later" if rate else "rate_limited"
        return Response({"detail": msg(code)}, status=status.HTTP_429_TOO_MANY_REQUESTS)
    if not origin_is_trusted(django_request):
        return Response({"detail": msg("bad_origin")}, status=status.HTTP_403_FORBIDDEN)
    return None


def honeypot_triggered(request) -> bool:
    return bool(str(request.data.get(HONEYPOT_FIELD, "")).strip())


def decoy_reference(prefix: str) -> str:
    """What a bot that filled the honeypot gets back — nothing is saved or emailed."""
    return f"{prefix}-{timezone.localdate().year}-{secrets.randbelow(10**6):06d}"
