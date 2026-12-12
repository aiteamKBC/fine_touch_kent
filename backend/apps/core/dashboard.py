"""
Admin overview (approved design 23): counts that need attention, the latest requests, unfinished
catalog work, shortcuts and how much of the catalog is published.

Wired through ``UNFOLD["DASHBOARD_CALLBACK"]``; rendered by ``templates/admin/index.html``.
"""

from django.contrib.admin.models import LogEntry
from django.db.models import Avg, Count, Q, Sum
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.catalog.models import MISSING, Product, ProductImage
from apps.core.models import HomeSection
from apps.core.roles import is_admin_user
from apps.leads.models import ContactMessage, LeadStatus, QuoteRequest
from apps.orders.models import FulfillmentStatus, Order, PaymentMethod, PaymentStatus

LATEST_REQUESTS = 5
LATEST_ORDERS = 5
LOW_STOCK = 3

# Payment status → badge style in the latest-orders table.
PAYMENT_TONE = {
    PaymentStatus.PAID: "done",
    PaymentStatus.PENDING: "new",
    PaymentStatus.FAILED: "out",
    PaymentStatus.REFUNDED: "muted",
}

# Status → badge style in the latest-requests table.
STATUS_TONE = {
    LeadStatus.NEW: "new",
    LeadStatus.CONTACTED: "done",
    LeadStatus.PROPOSAL_SENT: "sent",
    LeadStatus.WON: "done",
    LeadStatus.LOST: "muted",
}


def _url(name, query=""):
    return reverse(name) + (f"?{query}" if query else "")


def _stats(user):
    stats = []
    if user.has_perm("leads.view_quoterequest"):
        new = QuoteRequest.objects.filter(status=LeadStatus.NEW)
        if not is_admin_user(user):
            new = new.filter(confidential=False)
        stats += [
            {
                "label": _("New quote requests"),
                "value": new.exclude(request_kind="corporate").count(),
                "icon": "request_quote",
                "url": _url("admin:leads_quoterequest_changelist", "status__exact=NEW"),
            },
            {
                "label": _("Corporate requests"),
                "value": new.filter(request_kind="corporate").count(),
                "icon": "groups",
                "url": _url(
                    "admin:leads_quoterequest_changelist",
                    "status__exact=NEW&request_kind__exact=corporate",
                ),
            },
        ]
    if user.has_perm("orders.view_order"):
        today = timezone.localdate()
        stats += [
            {
                "label": _("Orders today"),
                "value": Order.objects.filter(created_at__date=today).count(),
                "icon": "shopping_cart",
                "url": _url("admin:orders_order_changelist"),
            },
            {
                "label": _("Cash on delivery not collected"),
                "value": Order.objects.filter(
                    payment_method=PaymentMethod.COD, payment_status=PaymentStatus.PENDING
                )
                .exclude(fulfillment_status=FulfillmentStatus.CANCELLED)
                .count(),
                "icon": "package_2",
                "url": _url(
                    "admin:orders_order_changelist",
                    "payment_method__exact=COD&payment_status__exact=PENDING",
                ),
            },
        ]
    return stats


def _latest_requests(user):
    if not user.has_perm("leads.view_quoterequest"):
        return None
    qs = QuoteRequest.objects.select_related("assigned_to").order_by("-created_at")
    if not is_admin_user(user):
        qs = qs.filter(confidential=False)
    return [
        {
            "reference": q.reference,
            "kind": q.get_request_kind_display(),
            "status": q.get_status_display(),
            "tone": STATUS_TONE.get(q.status, "muted"),
            "assignee": (
                (q.assigned_to.get_full_name() or q.assigned_to.get_username())
                if q.assigned_to
                else "—"
            ),
            "url": reverse("admin:leads_quoterequest_change", args=[q.pk]),
        }
        for q in qs[:LATEST_REQUESTS]
    ]


def _egp(value):
    return f"{value or 0:,.0f} {_('EGP')}"


def _sales(user, period="month", query=""):
    """This month's sales: orders that count as sold (cash on delivery, or paid online)."""
    if not user.has_perm("orders.view_order"):
        return None
    start = timezone.localdate() if period == "today" else timezone.localdate().replace(day=1)
    period_orders = Order.objects.all()
    if period != "all":
        period_orders = period_orders.filter(created_at__date__gte=start)
    sold = period_orders.filter(
        Q(payment_method=PaymentMethod.COD) | Q(payment_status=PaymentStatus.PAID)
    ).exclude(fulfillment_status=FulfillmentStatus.CANCELLED)
    totals = sold.aggregate(revenue=Sum("total"), count=Count("id"), average=Avg("total"))
    latest = Order.objects.prefetch_related("items__product").order_by("-created_at")
    if query:
        latest = latest.filter(Q(reference__icontains=query) | Q(name__icontains=query))
    return {
        "total": _egp(totals["revenue"]),
        "count": totals["count"],
        "order_count": period_orders.count(),
        "average": _egp(totals["average"]),
        "delivered": sold.filter(fulfillment_status=FulfillmentStatus.DELIVERED).count(),
        "url": _url("admin:orders_order_changelist"),
        "orders": [
            {
                "reference": o.reference,
                "customer": o.name,
                "product": ", ".join(item.product.name for item in o.items.all()[:2]),
                "total": _egp(o.total),
                "method": o.get_payment_method_display(),
                "status": o.get_payment_status_display(),
                "tone": PAYMENT_TONE.get(o.payment_status, "muted"),
                "fulfillment": o.get_fulfillment_status_display(),
                "url": reverse("admin:orders_order_change", args=[o.pk]),
            }
            for o in latest[:LATEST_ORDERS]
        ],
    }


def _tasks(user):
    if not user.has_perm("catalog.view_product"):
        return []
    # Counted on pieces, so each number matches the list its link opens.
    pieces = Product.objects.filter(is_full_set=False)
    no_images = pieces.filter(MISSING["images"]).count()
    no_measurements = pieces.filter(MISSING["measurements"]).count()
    no_english = pieces.filter(MISSING["english"]).count()
    restock = Product.objects.filter(
        is_active=True, track_stock=True, stock_quantity__lte=LOW_STOCK
    ).count()
    return [
        {
            "title": _("Stock"),
            "text": _("Sets and pieces out of stock or about to run out"),
            "count": restock,
            "icon": "inventory_2",
            "url": _url("admin:catalog_pricestock_changelist", "stock=low"),
        },
        {
            "title": _("Product photos"),
            "text": _("Upload the final photos for new pieces"),
            "count": no_images,
            "icon": "image",
            "url": _url("admin:catalog_piece_changelist", "missing=images"),
        },
        {
            "title": _("Piece measurements"),
            "text": _("Enter the measurements of every piece"),
            "count": no_measurements,
            "icon": "straighten",
            "url": _url("admin:catalog_piece_changelist", "missing=measurements"),
        },
        {
            "title": _("Content translation"),
            "text": _("Finish translating the texts (EN)"),
            "count": no_english,
            "icon": "translate",
            "url": _url("admin:catalog_piece_changelist", "missing=english"),
        },
    ]


def _shortcuts(user):
    items = []
    if user.has_perm("catalog.add_deskset"):
        items.append(
            {
                "title": _("Add a set"),
                "text": _("A complete desk set (several pieces)"),
                "icon": "layers",
                "image": static("admin/kent/shortcut-set.webp"),
                "url": reverse("admin:catalog_deskset_add"),
                "cta": _("Add"),
            }
        )
    if user.has_perm("catalog.add_piece"):
        items.append(
            {
                "title": _("Add a piece"),
                "text": _("A new piece in the catalog"),
                "icon": "deployed_code",
                "image": static("admin/kent/shortcut-piece.webp"),
                "url": reverse("admin:catalog_piece_add"),
                "cta": _("Add"),
            }
        )
    if user.has_perm("core.change_homesection"):
        items.append(
            {
                "title": _("Edit the home page"),
                "text": _("Update the home photo and sections"),
                "icon": "view_agenda",
                "image": static("admin/kent/shortcut-home.webp"),
                "url": reverse("admin:core_homesection_changelist"),
                "cta": _("Edit"),
            }
        )
        hero = HomeSection.objects.filter(key="hero").only("pk").first()
        if hero:
            items.append(
                {
                    "title": _("Hero photo or video"),
                    "text": _("Change the big photo at the top of the home page, or use a video"),
                    "icon": "movie",
                    "image": static("admin/kent/shortcut-home.webp"),
                    "url": reverse("admin:core_homesection_change", args=[hero.pk]),
                    "cta": _("Edit"),
                }
            )
    return items


# Fulfilment status → badge style in the delivery panel.
FULFILLMENT_TONE = {
    FulfillmentStatus.NEW: "new",
    FulfillmentStatus.PROCESSING: "sent",
    FulfillmentStatus.SHIPPED: "sent",
    FulfillmentStatus.DELIVERED: "done",
    FulfillmentStatus.CANCELLED: "muted",
}
NOT_DELIVERED = (FulfillmentStatus.NEW, FulfillmentStatus.PROCESSING, FulfillmentStatus.SHIPPED)

# Fulfilment status → icon in the delivery list.
FULFILLMENT_ICON = {
    FulfillmentStatus.NEW: "inventory_2",
    FulfillmentStatus.PROCESSING: "settings",
    FulfillmentStatus.SHIPPED: "local_shipping",
    FulfillmentStatus.DELIVERED: "task_alt",
    FulfillmentStatus.CANCELLED: "cancel",
}


def _delivery(user):
    """Where every real order stands (cash on delivery, or paid online), all time: one tile
    per fulfilment status, each opening the filtered order list."""
    if not user.has_perm("orders.view_order"):
        return None
    orders = Order.objects.filter(
        Q(payment_method=PaymentMethod.COD) | Q(payment_status=PaymentStatus.PAID)
    )
    counts = dict(orders.values_list("fulfillment_status").annotate(n=Count("id")).order_by())
    return {
        "rows": [
            {
                "label": status.label,
                "value": counts.get(status, 0),
                "tone": FULFILLMENT_TONE[status],
                "icon": FULFILLMENT_ICON[status],
                "url": _url("admin:orders_order_changelist", f"fulfillment_status__exact={status}"),
            }
            for status in FulfillmentStatus
        ],
        "not_delivered": sum(counts.get(s, 0) for s in NOT_DELIVERED),
        "delivered": counts.get(FulfillmentStatus.DELIVERED, 0),
    }


STOCK_PRODUCTS_LIMIT = 3


def _stock_products(user):
    """Low-stock products with their primary image, for the stock monitoring cards."""
    if not user.has_perm("catalog.view_pricestock"):
        return []
    qs = (
        Product.objects.filter(is_active=True, track_stock=True, stock_quantity__lte=LOW_STOCK)
        .order_by("stock_quantity", "name")[:STOCK_PRODUCTS_LIMIT]
    )
    products = list(qs)
    if not products:
        return []
    primary_images = {
        pi.product_id: pi
        for pi in ProductImage.objects.filter(
            product__in=products, is_primary=True
        ).select_related("product")
    }
    fallback_images = {}
    missing = [p.pk for p in products if p.pk not in primary_images]
    if missing:
        for pi in ProductImage.objects.filter(product_id__in=missing).order_by("order", "id"):
            fallback_images.setdefault(pi.product_id, pi)
    result = []
    for p in products:
        img = primary_images.get(p.pk) or fallback_images.get(p.pk)
        result.append({
            "name": p.name,
            "stock": p.stock_quantity,
            "out": p.stock_quantity == 0,
            "image_url": img.image.url if img else "",
            "url": reverse("admin:catalog_pricestock_changelist") + f"?stock=low",
        })
    return result


def dashboard_callback(request, context):
    user = request.user
    period = request.GET.get("period", "month")
    if period not in {"month", "today", "all"}:
        period = "month"
    query = request.GET.get("q", "").strip()[:120]
    published = Product.objects.filter(is_active=True).count()
    context.update(
        {
            "kent_stats": _stats(user),
            "kent_requests": _latest_requests(user),
            "kent_tasks": _tasks(user),
            "kent_sales": _sales(user, period, query),
            "kent_delivery": _delivery(user),
            "kent_period": period,
            "kent_order_query": query,
            "kent_shortcuts": _shortcuts(user),
            "kent_content": (
                {
                    "published": published,
                    "draft": Product.objects.count() - published,
                }
                if user.has_perm("catalog.view_product")
                else None
            ),
            "kent_add_url": (
                reverse("admin:catalog_piece_add") if user.has_perm("catalog.add_piece") else None
            ),
            "kent_catalog_url": (
                reverse("admin:catalog_deskset_changelist")
                if user.has_perm("catalog.view_deskset")
                else None
            ),
        }
    )
    sales = context["kent_sales"]
    stats = []
    if sales:
        stats.extend(
            [
                {
                    "label": _("Purchase orders"),
                    "value": sales["order_count"],
                    "icon": "shopping_bag",
                    "url": sales["url"],
                    "hint": _("Orders in the selected period"),
                },
                {
                    "label": _("Sales"),
                    "value": sales["total"],
                    "icon": "payments",
                    "url": sales["url"],
                    "hint": _("Order value in the selected period"),
                },
            ]
        )
    attention = []
    if user.has_perm("leads.view_quoterequest"):
        quotes = QuoteRequest.objects.filter(status=LeadStatus.NEW)
        if not is_admin_user(user):
            quotes = quotes.filter(confidential=False)
        item = {
            "label": _("New quote requests"),
            "value": quotes.count(),
            "icon": "chat_bubble",
            "url": _url("admin:leads_quoterequest_changelist", "status__exact=NEW"),
            "hint": _("Awaiting review and reply"),
            "tone": "new",
        }
        stats.append(item)
        attention.append(item)
    if user.has_perm("leads.view_contactmessage"):
        messages = ContactMessage.objects.filter(status=LeadStatus.NEW)
        after_sales = messages.filter(subject=ContactMessage.Subject.AFTER_SALES).count()
        if after_sales:
            attention.append(
                {
                    "label": _("After-sales issues"),
                    "value": after_sales,
                    "icon": "support_agent",
                    "url": _url(
                        "admin:leads_contactmessage_changelist",
                        f"status__exact=NEW&subject__exact={ContactMessage.Subject.AFTER_SALES}",
                    ),
                    "hint": _("Customers waiting for a reply"),
                    "tone": "out",
                }
            )
        attention.append(
            {
                "label": _("New customer messages"),
                "value": messages.count(),
                "icon": "chat",
                "url": _url("admin:leads_contactmessage_changelist", "status__exact=NEW"),
                "hint": _("From the contact form"),
                "tone": "new",
            }
        )
    if user.has_perm("catalog.view_pricestock"):
        stock = Product.objects.filter(
            is_active=True, track_stock=True, stock_quantity__lte=LOW_STOCK
        )
        stock_url = _url("admin:catalog_pricestock_changelist", "stock=low")
        item = {
            "label": _("Low stock"),
            "value": stock.count(),
            "icon": "inventory_2",
            "url": stock_url,
            "hint": _("Products that need restocking"),
            "tone": "sent",
        }
        stats.append({**item, "label": _("Products needing attention")})
        attention.append(item)
        for product in stock.filter(stock_quantity=0)[:1]:
            attention.append(
                {
                    "label": product.name,
                    "value": _("Out of stock"),
                    "icon": "layers",
                    "url": stock_url,
                    "hint": _("Currently unavailable in stock"),
                    "tone": "out",
                }
            )
        context["kent_stock_url"] = stock_url
    updates = []
    logs = LogEntry.objects.select_related("content_type", "user").order_by("-action_time")
    if not user.is_superuser:
        logs = logs.filter(user=user)
    for entry in logs[:20]:
        ct = entry.content_type
        if ct and user.has_perm(f"{ct.app_label}.view_{ct.model}"):
            updates.append(
                {
                    "title": entry.object_repr,
                    "text": entry.get_change_message(),
                    "time": entry.action_time,
                    "url": entry.get_admin_url(),
                    "icon": "layers" if ct.app_label == "catalog" else "web",
                }
            )
        if len(updates) == 2:
            break
    quick = [item for item in context["kent_shortcuts"] if item["icon"] != "layers"]
    if user.has_perm("catalog.view_finish"):
        quick.append(
            {
                "title": _("Manage finishes"),
                "icon": "palette",
                "url": reverse("admin:catalog_finish_changelist"),
            }
        )
    context.update(
        kent_overview_stats=stats,
        kent_attention=attention,
        kent_updates=updates,
        kent_quick_actions=quick,
    )
    if user.has_perm("catalog.add_deskset"):
        context["kent_add_set_url"] = reverse("admin:catalog_deskset_add")
    if user.has_perm("catalog.view_product"):
        context["kent_catalog_counts"] = {
            "sets": Product.objects.filter(is_full_set=True).count(),
            "pieces": Product.objects.filter(is_full_set=False).count(),
        }
    context["kent_stock_products"] = _stock_products(user)
    return context
