"""
python manage.py seed_site [--force]

Seeds the §1 SiteSettings from backend/.env (SITE_* keys), the four trust stats,
every §17 media slot (empty → frontend fallback) and the About/legal pages.

Only empty fields are filled unless --force. Bracketed placeholders such as
``[SALES_EMAIL]`` are skipped for fields that must validate (emails, URLs, WhatsApp,
year) so the admin form stays saveable; free-text fields keep them as visible reminders.
"""

import re
from decimal import Decimal

import environ
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand
from django.core.validators import EmailValidator, RegexValidator, URLValidator

from apps.core.models import MediaSlot, Page, SiteSettings, TrustStat, whatsapp_validator

env = environ.Env()
PLACEHOLDER = re.compile(r"^\[[A-Z0-9_]+\]$")

# SiteSettings field → (env key, validator or None)
SITE_FIELDS = {
    "company_name_ar": ("SITE_COMPANY_NAME_AR", None),
    "company_name_en": ("SITE_COMPANY_NAME_EN", None),
    "founded_year": ("SITE_FOUNDED_YEAR", RegexValidator(r"\A\d{4}\Z")),
    "phone": ("SITE_PHONE", None),
    "whatsapp": ("SITE_WHATSAPP", whatsapp_validator),
    "sales_email": ("SITE_SALES_EMAIL", EmailValidator()),
    "public_email": ("SITE_PUBLIC_EMAIL", EmailValidator()),
    "address_ar": ("SITE_ADDRESS_AR", None),
    "address_en": ("SITE_ADDRESS_EN", None),
    "map_embed_url": ("SITE_MAP_EMBED_URL", URLValidator()),
    "hours_ar": ("SITE_HOURS_AR", None),
    "hours_en": ("SITE_HOURS_EN", None),
    "facebook_url": ("SITE_FACEBOOK_URL", URLValidator()),
    "instagram_url": ("SITE_INSTAGRAM_URL", URLValidator()),
    "linkedin_url": ("SITE_LINKEDIN_URL", URLValidator()),
    "free_shipping_threshold": ("SITE_FREE_SHIPPING_THRESHOLD", RegexValidator(r"\A\d+(\.\d+)?\Z")),
}

TRUST_STATS = [
    ("SITE_STAT_OFFICES", "+500", "مكتب تنفيذي تم تجهيزه", "executive offices furnished"),
    ("SITE_STAT_GOV_ENTITIES", "+20", "جهة حكومية", "government entities"),
    ("SITE_STAT_YEARS", "[STAT_YEARS]", "عامًا من الحرفية", "years of craftsmanship"),
    ("SITE_STAT_COUNTRIES", "[STAT_COUNTRIES]", "دولة نخدمها", "countries served"),
]

LEGAL = "<p><strong>[LEGAL REVIEW REQUIRED]</strong></p>"
PAGES = {
    Page.Slug.ABOUT: ("عن كنت", "About Kent", "<p>[COPY REVIEW]</p>", "<p>[COPY REVIEW]</p>"),
    Page.Slug.PRIVACY: ("سياسة الخصوصية", "Privacy Policy", LEGAL, LEGAL),
    Page.Slug.SHIPPING_RETURNS: ("الشحن والاسترجاع", "Shipping & Returns", LEGAL, LEGAL),
    Page.Slug.TERMS: ("الشروط والأحكام", "Terms & Conditions", LEGAL, LEGAL),
}


def valid(value, validator):
    if validator is None:
        return True
    if PLACEHOLDER.match(value):
        return False
    try:
        result = validator(value)
    except ValidationError:
        return False
    return result is not False and (result is None or bool(result))


class Command(BaseCommand):
    help = "Seed site settings, trust stats, media slots and pages from backend/.env."

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true", help="Overwrite non-empty values.")

    def handle(self, *args, force, **options):
        self.seed_settings(force)
        self.seed_trust_stats()
        created = sum(MediaSlot.objects.get_or_create(key=key)[1] for key in MediaSlot.Key.values)
        self.stdout.write(f"Media slots: {created} created ({len(MediaSlot.Key.values)} total).")
        self.seed_pages()
        self.stdout.write(self.style.SUCCESS("Site seeded."))

    def seed_settings(self, force):
        site = SiteSettings.get_solo()
        changed, skipped = [], []
        for field, (key, validator) in SITE_FIELDS.items():
            value = env.str(key, default="").strip()
            if not value:
                continue
            if not valid(value, validator):
                skipped.append(key)
                continue
            current = getattr(site, field)
            if (
                force
                or current in (None, "")
                # A 0 threshold is the "unset" default; only replace it with a real amount.
                or (field == "free_shipping_threshold" and not current and Decimal(value) != 0)
            ):
                setattr(site, field, value)
                changed.append(field)
        if changed:
            site.save()
        self.stdout.write(f"Site settings: {len(changed)} fields set.")
        if skipped:
            self.stdout.write(
                self.style.WARNING("Left empty (placeholder or invalid): " + ", ".join(skipped))
            )

    def seed_trust_stats(self):
        if TrustStat.objects.exists():
            self.stdout.write("Trust stats: already present, left unchanged.")
            return
        for order, (key, default, ar, en) in enumerate(TRUST_STATS, start=1):
            TrustStat.objects.create(
                value=env.str(key, default=default) or default,
                label_ar=ar,
                label_en=en,
                order=order,
            )
        self.stdout.write(f"Trust stats: {len(TRUST_STATS)} created.")

    def seed_pages(self):
        created = 0
        for slug, (title_ar, title_en, body_ar, body_en) in PAGES.items():
            _, was_created = Page.objects.get_or_create(
                slug=slug,
                defaults={
                    "title_ar": title_ar,
                    "title_en": title_en,
                    "body_ar": body_ar,
                    "body_en": body_en,
                },
            )
            created += was_created
        self.stdout.write(f"Pages: {created} created.")
