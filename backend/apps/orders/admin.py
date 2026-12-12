from django.contrib import admin, messages
from django.db.models import Q
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.translation import get_language
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin, TabularInline
from unfold.decorators import action, display

from apps.core.roles import is_admin_user

from .models import (
    FulfillmentStatus,
    Order,
    OrderItem,
    PaymentAttempt,
    PaymentMethod,
    PaymentStatus,
    ShippingZone,
)
from .services import confirm_refund, refunds_pending, release_stock, reserve_stock

PAYMENT_TONES = {
    PaymentStatus.PENDING.label: "warning",
    PaymentStatus.PAID.label: "success",
    PaymentStatus.FAILED.label: "danger",
    PaymentStatus.REFUNDED.label: "info",
}

# Fields the Sales group may change on an order (spec §10.2). Everything else is read-only.
SALES_EDITABLE = ("fulfillment_status", "internal_notes", "assigned_to")


class RefundFilter(admin.SimpleListFilter):
    """Cancelled online orders whose money still has to go back, and those already refunded."""

    title = _("refund")
    parameter_name = "refund"

    def lookups(self, request, model_admin):
        return [("pending", _("Refund to send")), ("done", _("Refunded"))]

    def queryset(self, request, queryset):
        if self.value() == "pending":
            return queryset.filter(pk__in=refunds_pending().values("pk"))
        if self.value() == "done":
            return queryset.filter(payment_status=PaymentStatus.REFUNDED)
        return queryset


def new_orders_badge(request):
    """Sidebar badge: orders still NEW that need handling (COD, or Paymob once paid)."""
    count = Order.objects.filter(
        Q(payment_method=PaymentMethod.COD) | Q(payment_status=PaymentStatus.PAID),
        fulfillment_status=FulfillmentStatus.NEW,
    ).count()
    return count or None


class OrderItemInline(TabularInline):
    model = OrderItem
    fields = ["product", "finish", "qty", "unit_price", "line_total_display", "personalization"]
    readonly_fields = fields
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    @display(description=_("line total"))
    def line_total_display(self, obj):
        return obj.line_total


class PaymentAttemptInline(TabularInline):
    model = PaymentAttempt
    fields = readonly_fields = (
        "reference",
        "state",
        "amount_cents",
        "currency",
        "provider_order_id",
        "transaction_id",
        "created_at",
    )
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return request.user.has_perm("orders.view_order")


@admin.register(Order)
class OrderAdmin(ModelAdmin):
    list_before_template = "admin/kent/page_head.html"
    kent_head_title = _("Purchase orders")
    kent_head_subtitle = _("Review order details, payment and fulfillment.")
    kent_head_count_label = _("orders")
    inlines = [OrderItemInline, PaymentAttemptInline]

    def get_inlines(self, request, obj=None):
        return self.inlines if obj and obj.payment_attempts.exists() else [OrderItemInline]
    list_display = [
        "reference",
        "name",
        "phone",
        "items_summary",
        "governorate",
        "total",
        "payment_method",
        "payment_badge",
        "fulfillment_status",
        "created_at",
    ]
    list_display_links = ["reference", "name"]
    list_editable = ["fulfillment_status"]
    list_filter = [
        RefundFilter,
        "payment_method",
        "payment_status",
        "fulfillment_status",
        "created_at",
        "governorate",
        "assigned_to",
    ]
    search_fields = ["reference", "name", "phone", "email", "paymob_transaction_id"]
    date_hierarchy = "created_at"
    list_select_related = ["governorate", "assigned_to"]
    fieldsets = [
        (
            _("Workflow"),
            {
                "fields": [
                    "reference",
                    "fulfillment_status",
                    "assigned_to",
                    "internal_notes",
                    "created_at",
                ]
            },
        ),
        (
            _("Payment"),
            {
                "fields": [
                    "payment_method",
                    "payment_status",
                    "paid_at",
                    "subtotal",
                    "shipping_fee",
                    "total",
                    "currency",
                ]
            },
        ),
        (
            _("Cancellation & refund"),
            {"fields": ["cancelled_at", "cancel_fee", "refund_due_display", "refunded_at"]},
        ),
        (
            _("Customer & delivery"),
            {
                "fields": [
                    "name",
                    "phone",
                    "email",
                    "governorate",
                    "city",
                    "address_line1",
                    "address_line2",
                    "notes",
                    "language",
                ]
            },
        ),
        (
            _("Paymob"),
            {
                "classes": ["collapse"],
                "fields": ["paymob_intention_id", "paymob_order_id", "paymob_transaction_id"],
            },
        ),
        (_("Attribution"), {"classes": ["collapse"], "fields": ["utm"]}),
    ]
    all_fields = [f for _, opts in fieldsets for f in opts["fields"]]
    # Money, payment method and Paymob data are never edited by hand.
    admin_readonly_fields = [
        "reference",
        "created_at",
        "payment_method",
        "paid_at",
        "subtotal",
        "shipping_fee",
        "total",
        "currency",
        "governorate",
        "language",
        "paymob_intention_id",
        "paymob_order_id",
        "paymob_transaction_id",
        "utm",
        "cancelled_at",
        "cancel_fee",
        "refund_due_display",
        "refunded_at",
    ]
    actions_detail = ["confirm_refund_action"]

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("items__product")

    @display(description=_("items"))
    def items_summary(self, obj):
        separator = "، " if (get_language() or "").startswith("ar") else ", "
        return separator.join(f"{item.product.name} × {item.qty}" for item in obj.items.all())

    @display(description=_("payment status"), ordering="payment_status", label=PAYMENT_TONES)
    def payment_badge(self, obj):
        return obj.get_payment_status_display()

    @display(description=_("refund to send"))
    def refund_due_display(self, obj):
        due = obj.refund_due
        return f"{due:,.2f} EGP" if due is not None else "—"

    def has_confirm_refund_permission(self, request, object_id=None):
        return is_admin_user(request.user)

    @action(
        description=_("Confirm refund sent"),
        permissions=["confirm_refund"],
        icon="currency_exchange",
    )
    def confirm_refund_action(self, request, object_id):
        order = self.get_object(request, object_id)
        if order is not None and confirm_refund(order):
            messages.success(request, _("Refund recorded: the order is now marked refunded."))
        else:
            messages.info(request, _("No refund is due on this order."))
        return redirect(reverse("admin:orders_order_change", args=[object_id]))

    def save_model(self, request, obj, form, change):
        before = (
            Order.objects.filter(pk=obj.pk).values_list("fulfillment_status", flat=True).first()
            if change
            else None
        )
        super().save_model(request, obj, form, change)
        # Cancelling gives the items back to stock; reopening takes them again.
        if before != obj.fulfillment_status:
            if obj.fulfillment_status == FulfillmentStatus.CANCELLED:
                release_stock(obj)
            elif before == FulfillmentStatus.CANCELLED:
                reserve_stock(obj)

    def has_add_permission(self, request):
        return False  # orders come from the website checkout only

    def get_readonly_fields(self, request, obj=None):
        if is_admin_user(request.user):
            return self.admin_readonly_fields
        return [f for f in self.all_fields if f not in SALES_EDITABLE]

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "assigned_to":
            from django.contrib.auth import get_user_model

            kwargs["queryset"] = get_user_model().objects.filter(is_staff=True, is_active=True)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(ShippingZone)
class ShippingZoneAdmin(ModelAdmin):
    list_display = ["governorate", "fee_egp", "is_active"]
    list_editable = ["fee_egp", "is_active"]
    ordering_field = "order"
    hide_ordering_field = True
    search_fields = ["governorate_ar", "governorate_en"]
    list_filter = ["is_active"]
    fields = ["governorate_ar", "governorate_en", "fee_egp", "is_active"]
