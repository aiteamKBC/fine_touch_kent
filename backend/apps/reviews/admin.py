from django.contrib import admin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin

from .models import Review, ReviewKind


def reviews_need_reply_badge(request):
    """Sidebar badge: how many reviews are still waiting for a reply."""
    return Review.objects.filter(reply="").count() or None


class ReplyStateFilter(admin.SimpleListFilter):
    """The admin tabs «بحاجة للرد / تم الرد» as a filter."""

    title = _("reply status")
    parameter_name = "reply_state"

    def lookups(self, request, model_admin):
        return [("pending", _("Needs reply")), ("replied", _("Replied"))]

    def queryset(self, request, queryset):
        if self.value() == "pending":
            return queryset.filter(reply="")
        if self.value() == "replied":
            return queryset.exclude(reply="")
        return queryset


@admin.register(Review)
class ReviewAdmin(ModelAdmin):
    # Kent page header (big title + subtitle + count), shown above the Unfold tab bar.
    kent_head_title = _("Customer reviews")
    kent_head_subtitle = _("Ratings and notes in one place.")
    kent_head_count_label = _("reviews")
    list_before_template = "admin/kent/page_head.html"

    list_display = [
        "stars_display",
        "author_name",
        "kind",
        "linked",
        "reply_state",
        "display_state",
        "created_at",
    ]
    list_display_links = ["author_name"]
    list_filter = [ReplyStateFilter, "kind", "is_published", "rating", "created_at"]
    search_fields = ["author_name", "author_email", "author_phone", "comment", "order__reference"]
    date_hierarchy = "created_at"
    list_select_related = ["order", "product", "replied_by"]
    ordering = ["-created_at"]

    readonly_fields = [
        "kind",
        "rating",
        "author_name",
        "author_email",
        "author_phone",
        "comment",
        "image",
        "order",
        "product",
        "language",
        "consent_display",
        "replied_at",
        "replied_by",
        "created_at",
        "utm",
    ]
    fieldsets = [
        (
            _("The review"),
            {
                "fields": [
                    "kind",
                    "rating",
                    "comment",
                    "image",
                    "order",
                    "product",
                    "created_at",
                ]
            },
        ),
        (
            _("Customer"),
            {"fields": ["author_name", "author_email", "author_phone", "language"]},
        ),
        (
            _("Reply to the customer"),
            {"fields": ["reply", "replied_at", "replied_by"]},
        ),
        (
            _("Show on the site"),
            {"fields": ["consent_display", "is_published", "internal_notes"]},
        ),
        (_("Attribution"), {"classes": ["collapse"], "fields": ["utm"]}),
    ]

    def has_add_permission(self, request):
        # Reviews only ever arrive from customers; never created by hand.
        return False

    def save_model(self, request, obj, form, change):
        obj.mark_replied(request.user)
        super().save_model(request, obj, form, change)

    # ---- display helpers -------------------------------------------------
    @admin.display(description=_("rating"), ordering="rating")
    def stars_display(self, obj):
        if not obj.rating:
            return format_html('<span style="color:var(--admin-font-subtle,#999)">—</span>')
        full = "★" * obj.stars
        empty = "☆" * (5 - obj.stars)
        return format_html('<span style="color:#b9892f;letter-spacing:1px">{}{}</span>', full, empty)

    @admin.display(description=_("linked to"))
    def linked(self, obj):
        if obj.order:
            return format_html("#{}", obj.order.reference)
        if obj.kind == ReviewKind.SITE:
            return _("Site note")
        return "—"

    @admin.display(description=_("reply"))
    def reply_state(self, obj):
        return _("Replied") if obj.is_replied else _("Needs reply")

    @admin.display(description=_("display"), boolean=True)
    def display_state(self, obj):
        return obj.is_published
