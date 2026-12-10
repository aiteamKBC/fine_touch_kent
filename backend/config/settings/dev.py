"""Local development settings. Run Django + Vite locally, the DB in docker-compose.dev.yml."""

import sys

from .base import *  # noqa: F403
from .base import INSTALLED_APPS, MIDDLEWARE, Q_CLUSTER, REST_FRAMEWORK, TEMPLATES, env

DEBUG = env.bool("DEBUG", default=True)
if DEBUG:
    # Local preview servers can run without autoreload; always read edited templates.
    TEMPLATES = [
        {
            **template,
            "APP_DIRS": False,
            "OPTIONS": {
                **template["OPTIONS"],
                "loaders": [
                    "django.template.loaders.filesystem.Loader",
                    "django.template.loaders.app_directories.Loader",
                ],
            },
        }
        for template in TEMPLATES
    ]
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])

# django-cors-headers is dev only (spec §4.2). In normal use the Vite dev server
# proxies /api, so CORS is only needed when calling Django from another origin.
INSTALLED_APPS = [*INSTALLED_APPS, "corsheaders"]
MIDDLEWARE = ["corsheaders.middleware.CorsMiddleware", *MIDDLEWARE]
# This middleware is never installed by the production settings.
LOCAL_PREVIEW_ADMIN = env.bool("LOCAL_PREVIEW_ADMIN", default=True)
PREVIEW_CUSTOMER_URL = env("PREVIEW_CUSTOMER_URL", default="http://localhost:5173")
MIDDLEWARE = [*MIDDLEWARE, "apps.core.preview_access.LocalPreviewAdminMiddleware"]
CORS_ALLOWED_ORIGINS = env.list(
    "CORS_ALLOWED_ORIGINS", default=["http://localhost:5173", "http://127.0.0.1:5173"]
)
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=CORS_ALLOWED_ORIGINS)
# Browsers share localhost cookies across ports: own names keep this admin session apart
# from other Django projects running locally (e.g. on :8000).
SESSION_COOKIE_NAME = env("SESSION_COOKIE_NAME", default="kent_sessionid")
CSRF_COOKIE_NAME = env("CSRF_COOKIE_NAME", default="kent_csrftoken")
# Default port for a bare `manage.py runserver` (Django's own default is 8000).
RUNSERVER_PORT = env("RUNSERVER_PORT", default="8000")

# Public API responses are cached five minutes in the browser (spec §11). On the local dev server
# that hides admin edits, so it is off there; tests keep the production value.
PUBLIC_API_CACHE_SECONDS = env.int(
    "PUBLIC_API_CACHE_SECONDS", default=0 if "runserver" in sys.argv else 300
)

# "Pay online" opens a test card page while Paymob has no keys (see base.PAYMENT_DEMO).
PAYMENT_DEMO = env.bool("PAYMENT_DEMO", default=True)

# Print emails to the console unless a Resend key is configured.
if not env("RESEND_API_KEY", default=""):
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# Run django-q2 tasks inline so a separate `qcluster` is optional in development.
# Set Q_SYNC=False in backend/.env to test the real worker.
if env.bool("Q_SYNC", default=True):
    Q_CLUSTER = {**Q_CLUSTER, "sync": True}

# Browsable API is handy while developing.
REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    ],
}
