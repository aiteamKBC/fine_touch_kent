from django.urls import path

from . import views

app_name = "tryon"

urlpatterns = [
    path("try-on/", views.TryOnCreateView.as_view(), name="create"),
    path("try-on/<uuid:pk>/", views.TryOnStatusView.as_view(), name="status"),
    path("try-on/<uuid:pk>/image/", views.try_on_image, name="image"),
]
