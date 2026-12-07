from django.urls import path

from . import views

app_name = "orders"

urlpatterns = [
    path("shipping-zones/", views.ShippingZoneListView.as_view(), name="shipping-zone-list"),
    path("orders/", views.OrderCreateView.as_view(), name="order-create"),
    path(
        "orders/<str:reference>/status/",
        views.OrderStatusView.as_view(),
        name="order-status",
    ),
    path(
        "orders/<str:reference>/retry-payment/",
        views.OrderRetryPaymentView.as_view(),
        name="order-retry-payment",
    ),
    path(
        "orders/<str:reference>/cancel/",
        views.OrderCancelView.as_view(),
        name="order-cancel",
    ),
    path(
        "payments/demo/<str:reference>/",
        views.demo_payment_view,
        name="demo-payment",
    ),
    path(
        "payments/paymob/webhook/",
        views.PaymobWebhookView.as_view(),
        name="paymob-webhook",
    ),
]
