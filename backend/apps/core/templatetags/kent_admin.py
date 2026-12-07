"""Header extras for the admin (design: search, theme, notifications, “preview site”)."""

from django import template
from django.conf import settings
from django.db.models import Q
from django.urls import reverse
from django.utils.translation import gettext as _

from apps.core.roles import is_admin_user
from apps.leads.models import ContactMessage, LeadStatus, QuoteRequest
from apps.orders.models import FulfillmentStatus, Order, PaymentMethod, PaymentStatus
from apps.orders.services import refunds_pending

register = template.Library()


def _navigation(request):
    """Reuse sidebar labels, permissions and active rules for the compact top navigation."""
    routes = {
        reverse(name)
        for name in (
            "admin:index",
            "admin:catalog_deskset_changelist",
            "admin:catalog_piece_changelist",
            "admin:leads_quoterequest_changelist",
            "admin:orders_order_changelist",
            "admin:core_page_changelist",
        )
    }
    items = []
    for group in settings.UNFOLD["SIDEBAR"]["navigation"]:
        for item in group.get("items", []):
            url = str(item["link"])
            permission = item.get("permission")
            if url not in routes or (permission and not permission(request)):
                continue
            active = item.get("active")
            items.append(
                {
                    "title": item["title"],
                    "url": url,
                    "active": active(request) if callable(active) else request.path == url,
                }
            )
    return items


def _notifications(user):
    """What is waiting for this user, one line per kind, only what they may see."""
    items = []
    if user.has_perm("orders.view_order"):
        orders = Order.objects.filter(
            Q(payment_method=PaymentMethod.COD) | Q(payment_status=PaymentStatus.PAID),
            fulfillment_status=FulfillmentStatus.NEW,
        ).count()
        items.append(
            {
                "label": _("New orders to prepare"),
                "count": orders,
                "icon": "shopping_bag",
                "url": reverse("admin:orders_order_changelist")
                + f"?fulfillment_status__exact={FulfillmentStatus.NEW}",
            }
        )
        if is_admin_user(user):
            items.append(
                {
                    "label": _("Refunds to send"),
                    "count": refunds_pending().count(),
                    "icon": "currency_exchange",
                    "url": reverse("admin:orders_order_changelist") + "?refund=pending",
                }
            )
    if user.has_perm("leads.view_quoterequest"):
        quotes = QuoteRequest.objects.filter(status=LeadStatus.NEW)
        if not is_admin_user(user):
            quotes = quotes.filter(confidential=False)
        items.append(
            {
                "label": _("New quote requests"),
                "count": quotes.count(),
                "icon": "request_quote",
                "url": reverse("admin:leads_quoterequest_changelist")
                + f"?status__exact={LeadStatus.NEW}",
            }
        )
    if user.has_perm("leads.view_contactmessage"):
        messages = ContactMessage.objects.filter(status=LeadStatus.NEW)
        items.append(
            {
                "label": _("New customer messages"),
                "count": messages.count(),
                "icon": "chat",
                "url": reverse("admin:leads_contactmessage_changelist")
                + f"?status__exact={LeadStatus.NEW}",
            }
        )
        after_sales = messages.filter(subject=ContactMessage.Subject.AFTER_SALES).count()
        items.append(
            {
                "label": _("After-sales issues"),
                "count": after_sales,
                "icon": "support_agent",
                "url": reverse("admin:leads_contactmessage_changelist")
                + f"?status__exact={LeadStatus.NEW}"
                + f"&subject__exact={ContactMessage.Subject.AFTER_SALES}",
            }
        )
    return items


@register.simple_tag(takes_context=True)
def kent_header(context):
    request = context.get("request")
    user = getattr(request, "user", None)
    notifications = []
    if user is not None and user.is_authenticated:
        notifications = _notifications(user)
    # After-sales issues are already counted among the new messages.
    total = sum(n["count"] for n in notifications if n["icon"] != "support_agent")
    return {
        "site_url": getattr(settings, "PREVIEW_CUSTOMER_URL", settings.SITE_URL).rstrip("/"),
        "notifications": notifications,
        "new_leads": total,
        "navigation": _navigation(request) if user is not None and user.is_authenticated else [],
    }
