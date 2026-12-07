"""Bilingual transactional email (spec §12.2): HTML + plain-text, sent via Resend/anymail."""

import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils import translation

from apps.core.models import SiteSettings

logger = logging.getLogger(__name__)


def sales_recipients() -> list[str]:
    """[SALES_EMAIL] from Site settings, falling back to the SALES_EMAIL env var."""
    site = SiteSettings.get_solo()
    address = site.sales_email or settings.SALES_EMAIL
    return [address] if address else []


def admin_url(path: str) -> str:
    return f"{settings.BACKEND_URL.rstrip('/')}/{settings.ADMIN_PATH}/{path.lstrip('/')}"


def send_templated(template: str, to: list[str], lang: str, context: dict, reply_to=None) -> int:
    """Render emails/<lang>/<template>.{subject.txt,txt,html} and send one message."""
    lang = lang if lang in ("ar", "en") else "ar"
    site = SiteSettings.get_solo()
    with translation.override(lang):
        ctx = {
            "site": site,
            "lang": lang,
            "dir": "rtl" if lang == "ar" else "ltr",
            "site_url": settings.SITE_URL.rstrip("/"),
            **context,
        }
        subject = " ".join(render_to_string(f"emails/{lang}/{template}.subject.txt", ctx).split())
        text = render_to_string(f"emails/{lang}/{template}.txt", ctx)
        html = render_to_string(f"emails/{lang}/{template}.html", ctx)
    message = EmailMultiAlternatives(
        subject=subject,
        body=text,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=to,
        reply_to=reply_to or None,
    )
    message.attach_alternative(html, "text/html")
    return message.send()
