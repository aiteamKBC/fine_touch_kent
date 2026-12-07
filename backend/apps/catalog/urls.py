from django.urls import path

from . import views

app_name = "catalog"

urlpatterns = [
    path("collections/", views.CollectionListView.as_view(), name="collection-list"),
    path(
        "collections/<slug:slug>/",
        views.CollectionDetailView.as_view(),
        name="collection-detail",
    ),
    path("product-types/", views.ProductTypeListView.as_view(), name="product-type-list"),
    path("finishes/", views.FinishListView.as_view(), name="finish-list"),
    path("products/", views.ProductListView.as_view(), name="product-list"),
    path("products/<slug:slug>/", views.ProductDetailView.as_view(), name="product-detail"),
]
