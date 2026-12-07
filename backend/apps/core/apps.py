import mimetypes

from django.apps import AppConfig, apps
from django.db.models.signals import post_migrate, post_save
from django.utils.translation import gettext_lazy as _


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.core"
    label = "core"
    verbose_name = _("Core")

    def ready(self):
        # Some OS MIME tables (e.g. Windows) lack WebP; Django's dev media serving needs it.
        mimetypes.add_type("image/webp", ".webp")

        # Local dev: `manage.py runserver` with no address uses RUNSERVER_PORT (dev settings),
        # so this project never lands on another local project's :8000.
        from django.conf import settings

        if port := getattr(settings, "RUNSERVER_PORT", None):
            from django.core.management.commands import runserver

            runserver.Command.default_port = str(port)

        from .imaging import renditions_post_save
        from .roles import sync_roles

        # Generate WebP renditions in the background for every model that declares them.
        for model in apps.get_models():
            if getattr(model, "RENDITIONS", None):
                post_save.connect(
                    renditions_post_save,
                    sender=model,
                    dispatch_uid=f"renditions:{model._meta.label}",
                )

        # Keep the Admin / Sales groups in step with the models after every migrate.
        # Runs after each app migrates, i.e. after that app's permissions exist.
        post_migrate.connect(sync_roles, dispatch_uid="core:sync_roles")
