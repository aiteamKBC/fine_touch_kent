"""
Paymob Intention API + Unified Checkout (spec §12.1), isolated from the rest of the app.

* ``POST {BASE_URL}/v1/intention/`` with ``Authorization: Token <secret key>`` creates an
  intention; its ``client_secret`` opens Unified Checkout at
  ``{BASE_URL}/unifiedcheckout/?publicKey=…&clientSecret=…``.
* ``special_reference`` must be unique per intention and comes back in the transaction
  callback as ``obj.order.merchant_order_id``. The first attempt uses the order reference;
  a retry uses ``<reference>-<attempt>``.
* The transaction callback is verified with HMAC-SHA512 over the documented fields.
  Only that callback marks an order PAID; the browser redirect is informational.
"""

import hashlib
import hmac
import logging
import re
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal
from urllib.parse import urlencode

import requests
from django.conf import settings
from django.db import transaction
from django.urls import reverse
from django.utils import timezone, translation

from .models import FulfillmentStatus, Order, PaymentAttempt, PaymentStatus

logger = logging.getLogger(__name__)

TIMEOUT = 20  # seconds

# Transaction-callback HMAC fields, in Paymob's documented (lexicographic) order.
HMAC_FIELDS = (
    "amount_cents",
    "created_at",
    "currency",
    "error_occured",
    "has_parent_transaction",
    "id",
    "integration_id",
    "is_3d_secure",
    "is_auth",
    "is_capture",
    "is_refunded",
    "is_standalone_payment",
    "is_voided",
    "order.id",
    "owner",
    "pending",
    "source_data.pan",
    "source_data.sub_type",
    "source_data.type",
    "success",
)

SPECIAL_REFERENCE_RE = re.compile(r"^(KO-\d{4}-\d{6})(?:-\d+)?$")


class PaymobError(Exception):
    """Paymob is not configured, unreachable, or refused the request."""

    def __init__(self, message, *, uncertain=False):
        super().__init__(message)
        self.uncertain = uncertain


def config() -> dict:
    return getattr(settings, "PAYMOB", {}) or {}


def is_configured() -> bool:
    cfg = config()
    return bool(
        cfg.get("SECRET_KEY")
        and cfg.get("PUBLIC_KEY")
        and cfg.get("HMAC_SECRET")
        and integration_ids()
    )


def integration_ids() -> list[int]:
    ids = []
    for raw in config().get("INTEGRATION_IDS") or []:
        try:
            value = int(str(raw).strip())
            if value > 0 and value not in ids:
                ids.append(value)
        except ValueError:
            logger.warning("Ignoring a non-numeric Paymob integration ID.")
    return ids


def base_url() -> str:
    return (config().get("BASE_URL") or "https://accept.paymob.com").rstrip("/")


def to_piasters(amount: Decimal) -> int:
    return int((Decimal(amount) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def special_reference_for(order) -> str:
    return (
        order.reference
        if order.paymob_attempts <= 1
        else f"{order.reference}-{order.paymob_attempts}"
    )


def reference_from_special(value) -> str | None:
    match = SPECIAL_REFERENCE_RE.match(str(value or "").strip())
    return match.group(1) if match else None


def checkout_url(client_secret: str) -> str:
    query = urlencode({"publicKey": config().get("PUBLIC_KEY", ""), "clientSecret": client_secret})
    return f"{base_url()}/unifiedcheckout/?{query}"


def notification_url() -> str:
    explicit = config().get("NOTIFICATION_URL")
    if explicit:
        return explicit
    return f"{settings.BACKEND_URL.rstrip('/')}{reverse('orders:paymob-webhook')}"


def result_url(order, token: str) -> str:
    query = urlencode({"ref": order.reference, "token": token})
    return f"{settings.SITE_URL.rstrip('/')}/{order.language}/checkout/result?{query}"


def _billing_data(order) -> dict:
    first, _, last = order.name.strip().partition(" ")
    return {
        "first_name": first[:50] or "NA",
        "last_name": last.strip()[:50] or "NA",
        "email": order.email or "NA",
        "phone_number": order.phone,
        "street": order.address_line1[:200] or "NA",
        "building": "NA",
        "floor": "NA",
        "apartment": "NA",
        "city": order.city[:100] or "NA",
        "state": order.governorate.governorate_en or order.governorate.governorate_ar or "NA",
        "country": "EG",
        "postal_code": "NA",
    }


def _items(order) -> list[dict]:
    """One entry per line (quantity 1, amount = line total) plus shipping, so the item
    amounts always add up to the intention amount whatever Paymob's per-unit rules are."""
    with translation.override(order.language):
        items = []
        for item in order.items.select_related("product", "finish"):
            name = item.product.name
            if item.qty > 1:
                name = f"{name} × {item.qty}"
            items.append(
                {
                    "name": name[:50],
                    "amount": to_piasters(item.line_total),
                    "description": (item.finish.name if item.finish else item.product.name)[:255],
                    "quantity": 1,
                }
            )
        if order.shipping_fee > 0:
            label = "الشحن" if order.language == "ar" else "Shipping"
            items.append(
                {
                    "name": label,
                    "amount": to_piasters(order.shipping_fee),
                    "description": str(order.governorate.governorate),
                    "quantity": 1,
                }
            )
    return items


def create_intention(order, token: str) -> dict:
    """Create a Paymob intention for ``order``; returns Paymob's JSON response."""
    if not is_configured():
        raise PaymobError("Paymob is not configured")
    billing = _billing_data(order)
    payload = {
        "amount": to_piasters(order.total),
        "currency": order.currency,
        "payment_methods": integration_ids(),
        "items": _items(order),
        "billing_data": billing,
        "customer": {
            "first_name": billing["first_name"],
            "last_name": billing["last_name"],
            "email": billing["email"],
        },
        "extras": {"reference": order.reference},
        "special_reference": special_reference_for(order),
        "expiration": 3600,
        "notification_url": notification_url(),
        "redirection_url": result_url(order, token),
    }
    try:
        response = requests.post(
            f"{base_url()}/v1/intention/",
            json=payload,
            headers={"Authorization": f"Token {config()['SECRET_KEY']}"},
            timeout=TIMEOUT,
        )
    except requests.RequestException as exc:
        logger.warning(
            "Paymob intention request failed for %s (%s)", order.reference, type(exc).__name__
        )
        raise PaymobError("Paymob is unreachable", uncertain=True) from exc
    if response.status_code not in (200, 201):
        logger.warning(
            "Paymob refused the intention for %s (HTTP %s)",
            order.reference,
            response.status_code,
        )
        raise PaymobError(
            f"Paymob HTTP {response.status_code}",
            uncertain=response.status_code >= 500 or response.status_code in (409, 429),
        )
    try:
        data = response.json()
    except ValueError as exc:
        raise PaymobError("Paymob returned invalid JSON", uncertain=True) from exc
    if (
        not isinstance(data, dict)
        or not isinstance(data.get("client_secret"), str)
        or not data.get("client_secret")
        or not data.get("intention_order_id")
        or not data.get("id")
    ):
        raise PaymobError("Paymob response is incomplete", uncertain=True)
    return data


def start_checkout(order, token: str) -> str:
    """Reserve an attempt under a row lock, then call Paymob outside the transaction."""
    with transaction.atomic():
        locked = Order.objects.select_for_update().get(pk=order.pk)
        if (
            locked.payment_status not in (PaymentStatus.PENDING, PaymentStatus.FAILED)
            or locked.fulfillment_status == FulfillmentStatus.CANCELLED
        ):
            raise PaymobError("This order cannot be paid")
        latest = locked.payment_attempts.first()
        if latest and latest.state in (
            PaymentAttempt.State.CREATING,
            PaymentAttempt.State.UNKNOWN,
            PaymentAttempt.State.REVIEW,
        ):
            raise PaymobError("Payment requires reconciliation", uncertain=True)
        if (
            latest
            and latest.state == PaymentAttempt.State.READY
            and latest.expires_at > timezone.now()
        ):
            return latest.checkout_url
        locked.paymob_attempts += 1
        locked.save(update_fields=["paymob_attempts", "updated_at"])
        attempt = PaymentAttempt.objects.create(
            order=locked,
            number=locked.paymob_attempts,
            reference=special_reference_for(locked),
            amount_cents=to_piasters(locked.total),
            currency=locked.currency,
            expires_at=timezone.now() + timedelta(hours=1),
        )
    try:
        data = create_intention(locked, token)
    except PaymobError as exc:
        attempt.state = (
            PaymentAttempt.State.UNKNOWN if exc.uncertain else PaymentAttempt.State.FAILED
        )
        attempt.save(update_fields=["state", "updated_at"])
        raise
    url = checkout_url(data["client_secret"])
    with transaction.atomic():
        attempt.provider_order_id = str(data["intention_order_id"])
        attempt.intention_id = str(data["id"])
        attempt.checkout_url = url
        attempt.expires_at = timezone.now() + timedelta(hours=1)
        attempt.state = PaymentAttempt.State.READY
        attempt.save()
        Order.objects.filter(pk=order.pk).update(
            paymob_intention_id=attempt.intention_id, paymob_order_id=attempt.provider_order_id
        )
    order.refresh_from_db()
    return url


# --------------------------------------------------------------------------- webhook HMAC


def _lookup(obj: dict, dotted: str):
    value = obj
    for part in dotted.split("."):
        if not isinstance(value, dict):
            return ""
        value = value.get(part)
    return value


def _hmac_value(value) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return ""
    return str(value)


def transaction_hmac(obj: dict, secret: str | None = None) -> str:
    secret = config().get("HMAC_SECRET", "") if secret is None else secret
    message = "".join(_hmac_value(_lookup(obj, field)) for field in HMAC_FIELDS)
    return hmac.new(secret.encode(), message.encode(), hashlib.sha512).hexdigest()


def verify_hmac(obj: dict, received: str) -> bool:
    secret = config().get("HMAC_SECRET", "")
    if (
        not secret
        or not isinstance(received, str)
        or not re.fullmatch(r"[0-9a-fA-F]{128}", received)
        or not isinstance(obj, dict)
    ):
        return False
    return hmac.compare_digest(transaction_hmac(obj, secret), str(received).strip().lower())
