from django.urls import path

from . import views
from .seo import seo_api

app_name = "core"

urlpatterns = [
    path("seo/", seo_api, name="seo"),
    path("health/", views.health, name="health"),
    path("settings/", views.SettingsView.as_view(), name="settings"),
    path("catalogue/", views.CatalogueView.as_view(), name="catalogue"),
    path("pages/<slug:slug>/", views.PageView.as_view(), name="page"),
    path("session/", views.session_view, name="session"),
]
