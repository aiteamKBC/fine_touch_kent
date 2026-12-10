from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class TryOnConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.tryon"
    verbose_name = _("Try on your desk")
