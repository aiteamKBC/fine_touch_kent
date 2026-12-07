from django.utils.cache import patch_cache_control
from rest_framework.permissions import AllowAny


class PublicReadMixin:
    """Public, cacheable read endpoint: ``Cache-Control: public, max-age=300`` (spec §11)."""

    permission_classes = [AllowAny]
    authentication_classes: list = []
    cache_seconds = 300

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        if request.method in ("GET", "HEAD") and response.status_code == 200:
            patch_cache_control(response, public=True, max_age=self.cache_seconds)
        return response
