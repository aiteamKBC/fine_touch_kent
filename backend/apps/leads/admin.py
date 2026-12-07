import csv

from django.contrib import admin
from django.http import HttpResponse
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin
from unfold.decorators import action

from apps.core.roles import is_admin_user

from .models import ContactMessage, LeadStatus, QuoteAttachment, QuoteRequest

# Fields the Sales group may change (spec §10.2). Everything else is read-only for them.
SALES_EDITABLE = ("status", "internal_notes", "assigned_to")


def new_quotes_badge(request):
    """Sidebar badge: how many quote requests are still NEW."""
    quotes = QuoteRequest.objects.filter(status=LeadStatus.NEW)
    if not is_admin_user(request.user):
        quotes = quotes.filter(confidential=False)
    count = quotes.count()
    return count or None


def csv_safe(value) -> str:
    """Neutralise spreadsheet formulas while keeping phone numbers like +2010… readable."""
    text = "" if value is None else str(value)
    if text[:1] in ("=", "@", "\t", "\r", "\n") or (
        text[:1] in ("+", "-") and not text[1:].isdigit()
    ):
        return "'" + text
    return text


def csv_response(filename: str, header: list[str], rows) -> HttpResponse:
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    response.write("﻿")  # BOM so Excel opens Arabic text correctly
    writer = csv.writer(response)
    writer.writerow(header)
    for row in rows:
        writer.writerow([csv_safe(v) for v in row])
    return response


def new_contacts_badge(request):
    """Sidebar badge: how many contact messages are still NEW."""
    return ContactMessage.objects.filter(status=LeadStatus.NEW).count() or None


class LeadAdminMixin:
    """Shared rules for every lead type: no manual creation, Sales edits workflow only."""

    def has_add_permission(self, request):
        return False

    def get_readonly_fields(self, request, obj=None):
        if is_admin_user(request.user):
            return self.admin_readonly_fields
        return [f for f in self.all_fields if f not in SALES_EDITABLE]

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "assigned_to":
            from django.contrib.auth import get_user_model

            kwargs["queryset"] = get_user_model().objects.filter(is_staff=True, is_active=True)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


class QuoteAttachmentInline(admin.TabularInline):
    model = QuoteAttachment
    fields = ["original_name", "download"]
    readonly_fields = fields
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return request.user.has_perm("leads.view_quoterequest") and (
            obj is None or not obj.confidential or is_admin_user(request.user)
        )

    def has_change_permission(self, request, obj=None):
        return False

    @admin.display(description=_("Download"))
    def download(self, obj):
        return format_html(
            '<a href="{}">{}</a>',
            reverse("leads:attachment-download", args=[obj.pk]),
            _("Download private file"),
        )


@admin.register(QuoteRequest)
class QuoteRequestAdmin(LeadAdminMixin, ModelAdmin):
    inlines = [QuoteAttachmentInline]

    def get_inlines(self, request, obj=None):
        return self.inlines if obj and obj.attachments.exists() else []

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset if is_admin_user(request.user) else queryset.filter(confidential=False)

    list_display = [
        "reference",
        "name",
        "organization",
        "country",
        "product",
        "status",
        "assigned_to",
        "created_at",
    ]
    list_display_links = ["reference", "name"]
    list_editable = ["status"]  # changeable inline (spec §10.1)
    list_filter = ["request_kind", "status", "country", "created_at", "language", "assigned_to"]
    search_fields = ["reference", "name", "phone", "email", "organization"]
    date_hierarchy = "created_at"
    list_select_related = ["product", "assigned_to"]
    actions = ["export_csv"]
    fieldsets = [
        (
            _("Workflow"),
            {"fields": ["reference", "status", "assigned_to", "internal_notes", "created_at"]},
        ),
        (
            _("Customer"),
            {"fields": ["name", "phone", "email", "organization", "country", "language"]},
        ),
        (
            _("Request"),
            {
                "fields": [
                    "product",
                    "collection",
                    "finish",
                    "quantity",
                    "message",
                    "personalization",
                    "personalization_preview",
                    "request_kind",
                    "request_details",
                    "confidential",
                ]
            },
        ),
        (_("Attribution"), {"classes": ["collapse"], "fields": ["page_url", "utm"]}),
    ]
    all_fields = [f for _, opts in fieldsets for f in opts["fields"]]
    admin_readonly_fields = ["reference", "created_at", "language", "page_url", "utm"]

    @action(description=_("Export selected to CSV"), permissions=["view"])
    def export_csv(self, request, queryset):
        header = [
            "reference",
            "created_at",
            "status",
            "name",
            "phone",
            "email",
            "organization",
            "country",
            "quantity",
            "product",
            "collection",
            "finish",
            "message",
            "language",
            "page_url",
            "utm",
            "assigned_to",
        ]
        rows = (
            [
                q.reference,
                timezone.localtime(q.created_at).strftime("%Y-%m-%d %H:%M"),
                q.get_status_display(),
                q.name,
                q.phone,
                q.email,
                q.organization,
                q.country,
                q.quantity,
                q.product.slug if q.product else "",
                q.collection.slug if q.collection else "",
                q.finish.slug if q.finish else "",
                q.message,
                q.language,
                q.page_url,
                "; ".join(f"{k}={v}" for k, v in q.utm.items()),
                q.assigned_to.get_username() if q.assigned_to else "",
            ]
            for q in queryset.select_related("product", "collection", "finish", "assigned_to")
        )
        stamp = timezone.localdate().isoformat()
        return csv_response(f"quote-requests-{stamp}.csv", header, rows)


@admin.register(ContactMessage)
class ContactMessageAdmin(LeadAdminMixin, ModelAdmin):
    list_display = ["name", "subject", "email", "phone", "status", "created_at"]
    list_display_links = ["name"]
    list_editable = ["status"]
    list_filter = ["status", "subject", "created_at", "language"]
    search_fields = ["name", "phone", "email", "message"]
    date_hierarchy = "created_at"
    actions = ["export_csv"]
    fieldsets = [
        (_("Workflow"), {"fields": ["status", "internal_notes", "created_at"]}),
        (
            _("Message"),
            {"fields": ["name", "phone", "email", "subject", "message", "language"]},
        ),
        (_("Attribution"), {"classes": ["collapse"], "fields": ["utm"]}),
    ]
    all_fields = [f for _, opts in fieldsets for f in opts["fields"]]
    admin_readonly_fields = ["created_at", "language", "utm"]

    @action(description=_("Export selected to CSV"), permissions=["view"])
    def export_csv(self, request, queryset):
        header = [
            "created_at",
            "status",
            "subject",
            "name",
            "phone",
            "email",
            "message",
            "language",
            "utm",
        ]
        rows = (
            [
                timezone.localtime(m.created_at).strftime("%Y-%m-%d %H:%M"),
                m.get_status_display(),
                m.subject,
                m.name,
                m.phone,
                m.email,
                m.message,
                m.language,
                "; ".join(f"{k}={v}" for k, v in m.utm.items()),
            ]
            for m in queryset
        )
        stamp = timezone.localdate().isoformat()
        return csv_response(f"contact-messages-{stamp}.csv", header, rows)
