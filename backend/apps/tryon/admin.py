from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin
from unfold.decorators import display

from .models import TryOn


@admin.register(TryOn)
class TryOnAdmin(ModelAdmin):
    """Customers' desk try-ons: read only, for following up and spotting failures."""

    list_display = ["created_at", "product", "finish", "status", "desk_width_cm"]
    list_filter = ["status"]
    readonly_fields = [
        "created_at",
        "product",
        "finish",
        "status",
        "desk_width_cm",
        "corners",
        "focal_35mm",
        "lighting",
        "error",
        "result_link",
    ]
    fields = readonly_fields

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    @display(description=_("result"))
    def result_link(self, obj):
        if obj.status != TryOn.Status.DONE:
            return "—"
        return format_html('<a href="{}" target="_blank">{}</a>', reverse("tryon:image", args=[obj.pk]), _("Open"))
