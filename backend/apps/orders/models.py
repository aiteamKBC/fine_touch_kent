"""
Cart & checkout (spec §9.9, §10 apps/orders). Egypt only; prices are always
recalculated on the server from the catalog (never trusted from the client).
"""

from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.utils.translation import pgettext_lazy

from apps.core.models import TimeStampedModel
from apps.core.references import next_reference
from apps.leads.models import Language

REFERENCE_PREFIX = "KO"


class ShippingZone(TimeStampedModel):
    """One Egyptian governorate and its delivery fee (27 seeded by ``seed_shipping_zones``)."""

    governorate = models.CharField(_("governorate"), max_length=80)
    fee_egp = models.DecimalField(
        _("shipping fee (EGP)"),
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(Decimal("0"))],
    )
    is_active = models.BooleanField(_("active"), default=True)
    order = models.PositiveIntegerField(_("order"), default=0, db_index=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = _("Shipping zone")
        verbose_name_plural = _("Shipping zones")

    def __str__(self):
        return self.governorate


class PaymentMethod(models.TextChoices):
    PAYMOB = "PAYMOB", _("Pay online (Paymob)")
    COD = "COD", _("Cash on delivery")


class PaymentStatus(models.TextChoices):
    PENDING = "PENDING", _("Pending")
    PAID = "PAID", _("Paid")
    FAILED = "FAILED", _("Failed")
    REFUNDED = "REFUNDED", _("Refunded")


class FulfillmentStatus(models.TextChoices):
    NEW = "NEW", _("New")
    PROCESSING = "PROCESSING", _("Processing")
    SHIPPED = "SHIPPED", _("Shipped")
    DELIVERED = "DELIVERED", _("Delivered")
    CANCELLED = "CANCELLED", _("Cancelled")


class PaymentAttempt(TimeStampedModel):
    """One provider intention; never contains card numbers or CVV."""

    class State(models.TextChoices):
        CREATING = "CREATING", _("Creating checkout")
        READY = "READY", _("Awaiting payment")
        UNKNOWN = "UNKNOWN", _("Needs payment reconciliation")
        FAILED = "FAILED", _("Failed")
        PAID = "PAID", _("Paid")
        REVIEW = "REVIEW", _("Needs review")

    order = models.ForeignKey("Order", on_delete=models.CASCADE, related_name="payment_attempts")
    number = models.PositiveIntegerField()
    reference = models.CharField(max_length=40, unique=True)
    amount_cents = models.PositiveBigIntegerField()
    currency = models.CharField(max_length=3, default="EGP")
    provider_order_id = models.CharField(max_length=50, null=True, blank=True, unique=True)
    intention_id = models.CharField(max_length=100, blank=True)
    transaction_id = models.CharField(max_length=50, blank=True, db_index=True)
    state = models.CharField(max_length=10, choices=State.choices, default=State.CREATING)
    # Short-lived customer checkout credential: not exposed in admin/logs/status API.
    checkout_url = models.TextField(blank=True, editable=False)
    expires_at = models.DateTimeField()

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["order", "number"], name="unique_order_payment_attempt")
        ]
        verbose_name = _("Payment attempt")
        verbose_name_plural = _("Payment attempts")

    def __str__(self):
        return self.reference


class Order(TimeStampedModel):
    reference = models.CharField(_("reference"), max_length=20, unique=True, editable=False)

    # Customer & delivery
    name = models.CharField(_("name"), max_length=120)
    phone = models.CharField(_("phone"), max_length=30)
    email = models.EmailField(_("email"), blank=True)
    governorate = models.ForeignKey(
        ShippingZone,
        on_delete=models.PROTECT,
        related_name="orders",
        verbose_name=_("governorate"),
    )
    city = models.CharField(_("city / area"), max_length=100)
    address_line1 = models.CharField(_("address line 1"), max_length=200)
    address_line2 = models.CharField(_("address line 2"), max_length=200, blank=True)
    notes = models.TextField(_("customer notes"), blank=True)

    # Money — computed on the server at checkout
    subtotal = models.DecimalField(_("subtotal"), max_digits=10, decimal_places=2)
    shipping_fee = models.DecimalField(_("shipping fee"), max_digits=10, decimal_places=2)
    total = models.DecimalField(_("total"), max_digits=10, decimal_places=2)
    currency = models.CharField(_("currency"), max_length=3, default="EGP", editable=False)

    # Payment & fulfilment
    payment_method = models.CharField(
        _("payment method"), max_length=10, choices=PaymentMethod.choices
    )
    payment_status = models.CharField(
        _("payment status"),
        max_length=10,
        choices=PaymentStatus.choices,
        default=PaymentStatus.PENDING,
        db_index=True,
    )
    fulfillment_status = models.CharField(
        _("fulfillment status"),
        max_length=12,
        choices=FulfillmentStatus.choices,
        default=FulfillmentStatus.NEW,
        db_index=True,
    )
    paid_at = models.DateTimeField(_("paid at"), null=True, blank=True)
    # Cancelled by the customer from the order page (services.cancel_by_customer).
    cancelled_at = models.DateTimeField(_("cancelled by the customer at"), null=True, blank=True)
    cancel_fee = models.DecimalField(
        _("cancellation fee"),
        max_digits=10,
        decimal_places=2,
        default=Decimal("0"),
        help_text=_("Kept from the refund: the customer cancelled after the free window."),
    )
    refunded_at = models.DateTimeField(_("refunded at"), null=True, blank=True)
    # True while this order's items are taken out of stock (cancelling gives them back).
    stock_reserved = models.BooleanField(_("stock reserved"), default=False, editable=False)

    # Paymob (spec §12.1)
    paymob_intention_id = models.CharField(_("Paymob intention ID"), max_length=100, blank=True)
    paymob_order_id = models.CharField(
        _("Paymob order ID"), max_length=50, blank=True, db_index=True
    )
    paymob_transaction_id = models.CharField(
        _("Paymob transaction ID"), max_length=50, blank=True, db_index=True
    )
    paymob_attempts = models.PositiveSmallIntegerField(
        _("Paymob checkout attempts"), default=0, editable=False
    )

    # Workflow (spec §10.2: Sales may change these only)
    internal_notes = models.TextField(_("internal notes"), blank=True)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        limit_choices_to={"is_staff": True, "is_active": True},
        verbose_name=_("assigned to"),
    )

    language = models.CharField(
        _("language"), max_length=2, choices=Language.choices, default=Language.AR
    )
    utm = models.JSONField(_("UTM parameters"), default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]
        # Context keeps it apart from the "Order" (sort position) fields elsewhere.
        verbose_name = pgettext_lazy("purchase order", "Order")
        verbose_name_plural = _("Orders")

    def __str__(self):
        return f"{self.reference} · {self.name}"

    @property
    def refund_due(self) -> Decimal | None:
        """What a cancelled, paid order still owes the customer; None when nothing is owed."""
        if (
            self.fulfillment_status != FulfillmentStatus.CANCELLED
            or self.payment_status != PaymentStatus.PAID
        ):
            return None
        return max(self.total - self.cancel_fee, Decimal("0"))

    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = next_reference(REFERENCE_PREFIX)
        super().save(*args, **kwargs)


class OrderItem(TimeStampedModel):
    order = models.ForeignKey(
        Order, on_delete=models.CASCADE, related_name="items", verbose_name=_("order")
    )
    product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.PROTECT,
        related_name="order_items",
        verbose_name=_("product"),
    )
    finish = models.ForeignKey(
        "catalog.Finish",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("finish"),
    )
    qty = models.PositiveSmallIntegerField(_("quantity"))
    unit_price = models.DecimalField(_("unit price"), max_digits=10, decimal_places=2)
    personalization = models.JSONField(_("personalization"), default=dict, blank=True)

    class Meta:
        ordering = ["id"]
        verbose_name = _("Order item")
        verbose_name_plural = _("Order items")

    def __str__(self):
        return f"{self.product} × {self.qty}"

    @property
    def line_total(self) -> Decimal:
        return (self.unit_price or Decimal("0")) * (self.qty or 0)
