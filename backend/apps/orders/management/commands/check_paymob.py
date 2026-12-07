"""Check deployment configuration locally, without printing secrets or contacting Paymob."""

import re
from urllib.parse import urlsplit

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.orders import paymob


def key_mode(value, kind):
    match = re.fullmatch(r"(?:[a-z]{2,3}_)?" + kind + r"_(test|live)_\S+", value)
    return match.group(1) if match else None


class Command(BaseCommand):
    help = "Validate Paymob keys, integration IDs and callback URLs without making a payment."

    def handle(self, *args, **options):
        cfg = paymob.config()
        missing = [key for key in ("SECRET_KEY", "PUBLIC_KEY", "HMAC_SECRET") if not cfg.get(key)]
        if not paymob.integration_ids():
            missing.append("INTEGRATION_IDS")
        if missing:
            raise CommandError("Missing Paymob settings: " + ", ".join(missing))
        secret_mode = key_mode(cfg["SECRET_KEY"], "sk")
        public_mode = key_mode(cfg["PUBLIC_KEY"], "pk")
        if not secret_mode or secret_mode != public_mode:
            raise CommandError("Secret/public keys must use matching test or live modes.")
        for label, value in (
            ("notification URL", paymob.notification_url()),
            ("site URL", settings.SITE_URL),
        ):
            parsed = urlsplit(value)
            if (
                parsed.scheme != "https"
                or not parsed.hostname
                or parsed.hostname in {"localhost", "127.0.0.1", "::1"}
            ):
                raise CommandError(
                    f"The {label} must be a public HTTPS address for Paymob callbacks."
                )
        self.stdout.write(
            self.style.SUCCESS(
                f"Paymob {secret_mode} configuration is structurally valid. Integration ownership and actual checkout still require sandbox verification."
            )
        )
