"""Order pricing, creation, status tokens and payment-state changes (spec §9.9, §12.1)."""

import logging
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core import signing
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from apps.catalog.models import Product
from apps.core.models import SiteSettings

from .models import FulfillmentStatus, Order, OrderItem, PaymentMethod, PaymentStatus

logger = logging.getLogger(__name__)

TOKEN_SALT = "orders.status"  # noqa: S105 - a signing namespace, not a secret
CENT = Decimal("0.01")


# --------------------------------------------------------------------------- tokens


def make_token(reference: str) -> str:
    """Signed token that lets the buyer (only) read their order status."""
    return signing.dumps(reference, salt=TOKEN_SALT)


def read_token(token: str | None) -> str | None:
    if not token:
        return None
    try:
        value = signing.loads(str(token), salt=TOKEN_SALT, max_age=settings.ORDER_TOKEN_MAX_AGE)
    except signing.BadSignature:  # includes SignatureExpired
        return None
    return value if isinstance(value, str) else None


# --------------------------------------------------------------------------- pricing


def shipping_fee_for(zone, subtotal: Decimal) -> Decimal:
    """The zone's fee, or free when the subtotal reaches the free-shipping threshold."""
    threshold = SiteSettings.get_solo().free_shipping_threshold or Decimal("0")
    if threshold > 0 and subtotal >= threshold:
        return Decimal("0.00")
    return Decimal(zone.fee_egp).quantize(CENT)


def personalization_fee() -> Decimal | None:
    """The engraving fee for a piece bought online with a name; None = quote only."""
    fee = SiteSettings.get_solo().personalization_fee_egp
    return Decimal(fee).quantize(CENT) if fee is not None else None


def price_lines(items: list[dict]) -> tuple[list[dict], Decimal]:
    """Unit prices come from the catalog only; anything the client sent is ignored."""
    lines, subtotal = [], Decimal("0")
    fee = personalization_fee()
    for item in items:
        unit = Decimal(item["product"].price_egp).quantize(CENT)
        if item.get("personalization") and fee:
            unit += fee
        lines.append({**item, "unit_price": unit})
        subtotal += unit * item["qty"]
    return lines, subtotal.quantize(CENT)


# --------------------------------------------------------------------------- stock


class OutOfStock(Exception):
    """A tracked product no longer has enough stock (checked under a row lock)."""

    def __init__(self, product: Product):
        super().__init__(product.slug)
        self.product = product


def _quantities(order: Order) -> dict[int, int]:
    wanted: dict[int, int] = {}
    for item in order.items.all():
        wanted[item.product_id] = wanted.get(item.product_id, 0) + item.qty
    return wanted


def take_stock(wanted: dict[int, int], strict: bool = True) -> bool:
    """Subtract quantities from tracked products. Call inside a transaction.

    strict: refuse (OutOfStock) when there is not enough; otherwise stop at 0 (used when staff
    reopen a cancelled order). Returns True when at least one tracked product was touched.
    """
    tracked = Product.objects.select_for_update().filter(pk__in=wanted, track_stock=True)
    touched = False
    for product in tracked.order_by("pk"):
        qty = wanted[product.pk]
        if strict and product.stock_quantity < qty:
            raise OutOfStock(product)
        product.stock_quantity = max(product.stock_quantity - qty, 0)
        product.save(update_fields=["stock_quantity", "updated_at"])
        touched = True
    return touched


def release_stock(order: Order) -> None:
    """Give a cancelled order's items back to stock (once)."""
    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=order.pk)
        if not order.stock_reserved:
            return
        for product_id, qty in _quantities(order).items():
            Product.objects.filter(pk=product_id, track_stock=True).update(
                stock_quantity=F("stock_quantity") + qty
            )
        order.stock_reserved = False
        order.save(update_fields=["stock_reserved", "updated_at"])


def reserve_stock(order: Order) -> None:
    """Take a reopened order's items out of stock again (never below 0)."""
    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=order.pk)
        if order.stock_reserved:
            return
        order.stock_reserved = take_stock(_quantities(order), strict=False)
        order.save(update_fields=["stock_reserved", "updated_at"])


# --------------------------------------------------------------------------- orders


def create_order(data: dict, language: str) -> Order:
    """Raises OutOfStock when a tracked product sold out since the cart was checked."""
    lines, subtotal = price_lines(data["items"])
    zone = data["governorate"]
    shipping = shipping_fee_for(zone, subtotal)
    wanted: dict[int, int] = {}
    for line in lines:
        wanted[line["product"].pk] = wanted.get(line["product"].pk, 0) + line["qty"]
    with transaction.atomic():
        reserved = take_stock(wanted)
        order = Order.objects.create(
            stock_reserved=reserved,
            name=data["name"],
            phone=data["phone"],
            email=data.get("email", ""),
            governorate=zone,
            city=data["city"],
            address_line1=data["address_line1"],
            address_line2=data.get("address_line2", ""),
            notes=data.get("notes", ""),
            subtotal=subtotal,
            shipping_fee=shipping,
            total=subtotal + shipping,
            payment_method=data["payment_method"],
            language=language,
            utm=data.get("utm") or {},
        )
        OrderItem.objects.bulk_create(
            OrderItem(
                order=order,
                product=line["product"],
                finish=line.get("finish"),
                qty=line["qty"],
                unit_price=line["unit_price"],
                personalization=line.get("personalization") or {},
            )
            for line in lines
        )
    return order


# --------------------------------------------------------------------------- payment state


def mark_paid(order: Order, transaction_id: str) -> bool:
    """Returns True when the order just became PAID (emails should go out)."""
    if order.payment_status in (PaymentStatus.PAID, PaymentStatus.REFUNDED):
        return False
    order.payment_status = PaymentStatus.PAID
    order.paymob_transaction_id = transaction_id
    order.paid_at = timezone.now()
    order.save(update_fields=["payment_status", "paymob_transaction_id", "paid_at", "updated_at"])
    return True


def mark_failed(order: Order, transaction_id: str) -> bool:
    """Returns True when the order just became FAILED (the customer gets a retry link)."""
    if order.payment_status in (PaymentStatus.PAID, PaymentStatus.REFUNDED):
        return False
    became_failed = order.payment_status != PaymentStatus.FAILED
    order.payment_status = PaymentStatus.FAILED
    order.paymob_transaction_id = transaction_id
    order.save(update_fields=["payment_status", "paymob_transaction_id", "updated_at"])
    return became_failed


# --------------------------------------------------------------------------- cancellation

# The customer may cancel until the order ships; afterwards it goes through customer service.
CANCELLABLE = (FulfillmentStatus.NEW, FulfillmentStatus.PROCESSING)


def cancellation(order: Order, now=None) -> dict:
    """The cancellation terms for this order right now, as the order page shows them.

    Free within the window set in Site settings; after it, a paid online order keeps
    ``cancel_fee_percent`` of its total. Nothing was paid on a cash-on-delivery or unpaid order,
    so there is nothing to keep or refund.
    """
    site = SiteSettings.get_solo()
    now = now or timezone.now()
    free_until = order.created_at + timedelta(hours=site.cancel_free_hours)
    paid = order.payment_status == PaymentStatus.PAID
    within = now <= free_until
    fee = Decimal("0")
    if paid and not within:
        fee = (order.total * site.cancel_fee_percent / 100).quantize(CENT)
    return {
        "allowed": order.fulfillment_status in CANCELLABLE,
        "free_until": free_until,
        "within_free_window": within,
        "fee_percent": site.cancel_fee_percent,
        "fee": fee,
        "refund": (order.total - fee) if paid else Decimal("0"),
    }


def cancel_by_customer(order: Order) -> bool:
    """Cancel from the order page. Returns False when the order can no longer be cancelled
    (it shipped, or was cancelled already). Stock goes back; a paid online order then waits
    for the admin to send the refund (``confirm_refund``)."""
    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=order.pk)
        terms = cancellation(order)
        if not terms["allowed"]:
            return False
        order.fulfillment_status = FulfillmentStatus.CANCELLED
        order.cancelled_at = timezone.now()
        order.cancel_fee = terms["fee"]
        order.save(update_fields=["fulfillment_status", "cancelled_at", "cancel_fee", "updated_at"])
    release_stock(order)
    return True


def confirm_refund(order: Order) -> bool:
    """The admin sent the refund of a cancelled, paid order. Returns False if none was due."""
    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=order.pk)
        if order.refund_due is None:
            return False
        order.payment_status = PaymentStatus.REFUNDED
        order.refunded_at = timezone.now()
        order.save(update_fields=["payment_status", "refunded_at", "updated_at"])
    return True


def refunds_pending():
    """Cancelled online orders whose money has not gone back yet (admin notifications)."""
    return Order.objects.filter(
        payment_method=PaymentMethod.PAYMOB,
        payment_status=PaymentStatus.PAID,
        fulfillment_status=FulfillmentStatus.CANCELLED,
    )
