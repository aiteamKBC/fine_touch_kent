from django.conf import settings
from django.db import connection
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils.cache import add_never_cache_headers
from django.views.decorators.http import require_GET
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.views import APIView

from .api import PublicReadMixin
from .models import Catalogue, HomePage, Page, SiteSettings, TrustStat
from .serializers import (
    PageSerializer,
    TrustStatSerializer,
    catalogue_payload,
    catalogue_summary_payload,
    home_payload,
    media_slots_payload,
    site_settings_payload,
)


@api_view(["GET"])
def health(request):
    """Liveness + DB check. Used by the Vite proxy smoke test and deploy scripts."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        db_ok = True
    except Exception:  # noqa: BLE001
        db_ok = False
    return Response({"ok": db_ok, "db": "up" if db_ok else "down"}, status=200 if db_ok else 503)


class SettingsView(PublicReadMixin, APIView):
    """GET /api/settings/ — public site settings + trust stats + media slots."""

    def get(self, request):
        return Response(
            {
                "site": site_settings_payload(SiteSettings.get_solo()),
                "trust_stats": TrustStatSerializer(TrustStat.objects.all(), many=True).data,
                "media_slots": media_slots_payload(),
                "home": home_payload(HomePage.get_solo()),
                "catalogue": catalogue_summary_payload(Catalogue.get_solo()),
            }
        )


class CatalogueView(PublicReadMixin, APIView):
    """GET /api/catalogue/ — the online catalogue: texts, cover, PDF and pages."""

    def get(self, request):
        return Response(catalogue_payload(Catalogue.get_solo()))


class PageView(PublicReadMixin, APIView):
    """GET /api/pages/<slug>/ — About and legal page content."""

    def get(self, request, slug):
        page = get_object_or_404(Page, slug=slug)
        return Response(PageSerializer(page).data)


@require_GET
def session_view(request):
    """GET /api/session/ — drives the site's admin/customer view switch.

    The admin address is only given to signed-in staff, or to anyone in local development,
    so the switch never reveals the admin path on the public site.
    """
    user = request.user
    is_staff = bool(user.is_authenticated and user.is_staff)
    admin_url = None
    if is_staff or settings.DEBUG:
        admin_url = settings.BACKEND_URL.rstrip("/") + reverse("admin:index")
    response = JsonResponse(
        {
            "is_staff": is_staff,
            "name": (user.get_full_name() or user.get_username()) if is_staff else "",
            "admin_url": admin_url,
        }
    )
    add_never_cache_headers(response)
    return response
