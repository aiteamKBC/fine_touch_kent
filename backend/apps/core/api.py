from django.conf import settings
from django.utils.cache import patch_cache_control
from rest_framework.permissions import AllowAny


class PublicReadMixin:
    """Public, cacheable read endpoint: ``Cache-Control: public, max-age=300`` (spec §11).

    In development (DEBUG, or PUBLIC_API_CACHE_SECONDS=0 on the local dev server) the browser is
    told not to store responses, so admin edits and renamed media (e.g. re-cropped product photos)
    show on the next page load instead of a stale cached payload; production keeps the 5-minute
    public cache.
    """

    permission_classes = [AllowAny]
    authentication_classes: list = []

    @property
    def cache_seconds(self):
        return getattr(settings, "PUBLIC_API_CACHE_SECONDS", 300)

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        if request.method in ("GET", "HEAD") and response.status_code == 200:
            if settings.DEBUG or not self.cache_seconds:
                patch_cache_control(response, no_cache=True, no_store=True, max_age=0)
            else:
                patch_cache_control(response, public=True, max_age=self.cache_seconds)
        return response
