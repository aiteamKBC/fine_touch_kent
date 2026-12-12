from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.generic import RedirectView

from apps.core.password_change import password_change
from apps.core.seo import robots, sitemap, storefront

urlpatterns = [
    path("robots.txt", robots, name="robots"),
    path("sitemap.xml", sitemap, name="sitemap"),
    # Before admin.site.urls: replaces Django's password change with the emailed-code flow.
    path(f"{settings.ADMIN_PATH}/password_change/", password_change),
    path(f"{settings.ADMIN_PATH}/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),  # admin language switch
    path("api/", include("apps.core.urls")),
    path("api/", include("apps.catalog.urls")),
    path("api/", include("apps.leads.urls")),
    path("api/", include("apps.orders.urls")),
    path("api/", include("apps.reviews.urls")),
    path("api/", include("apps.assistant.urls")),
    path("api/", include("apps.tryon.urls")),
]

urlpatterns += [
    path("", RedirectView.as_view(url="/ar", permanent=False)),
    re_path(r"^(?P<public_path>(?:ar|en)(?:/.*)?)$", storefront, name="storefront"),
]

if settings.DEBUG:
    # Development only: Nginx serves /media/public/ in production (spec §19.3).
    # Private uploads are never served this way.
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.PUBLIC_MEDIA_ROOT)
    urlpatterns += static("/assets/", document_root=settings.FRONTEND_DIST / "assets")
    urlpatterns += static("/images/", document_root=settings.FRONTEND_DIST / "images")
    urlpatterns += static("/placeholders/", document_root=settings.FRONTEND_DIST / "placeholders")
