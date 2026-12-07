"""One-click admin access for the loopback-only development preview."""

from ipaddress import ip_address

from django.conf import settings
from django.contrib.auth import get_user_model, login


class LocalPreviewAdminMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        enabled = settings.DEBUG and getattr(settings, "LOCAL_PREVIEW_ADMIN", False)
        try:
            local = ip_address(request.META.get("REMOTE_ADDR", "")).is_loopback
        except ValueError:
            local = False
        host = request.get_host().split(":")[0]
        if (
            enabled
            and local
            and host in {"localhost", "127.0.0.1"}
            and request.path.startswith(f"/{settings.ADMIN_PATH}/")
            and not request.user.is_authenticated
        ):
            users = get_user_model()
            user, created = users.objects.get_or_create(
                username="kent_local_preview",
                defaults={"is_active": True, "is_staff": True, "is_superuser": True},
            )
            if created:
                user.set_unusable_password()
                user.save(update_fields=["password"])
            if user.is_active and user.is_staff and user.is_superuser:
                login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        return self.get_response(request)
