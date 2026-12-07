import json
import logging
import uuid
from urllib.parse import urlencode

from django.conf import settings
from django.db import transaction
from django.db.models import Prefetch
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils import translation
from django.utils.cache import add_never_cache_headers
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from rest_framework import generics, status
from rest_framework.parsers import JSONParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog.models import ProductImage
from apps.core.api import PublicReadMixin
from apps.core.forms_api import decoy_reference, guard_form_post, honeypot_triggered
from apps.core.models import SiteSettings
from apps.notifications.tasks import queue_order_emails

from . import paymob
from .models import (
    REFERENCE_PREFIX,
    FulfillmentStatus,
    Order,
    PaymentAttempt,
    PaymentMethod,
    PaymentStatus,
    ShippingZone,
)
from .serializers import OrderCreateSerializer, OrderStatusSerializer, ShippingZoneSerializer, msg
from .services import (
    OutOfStock,
    cancel_by_customer,
    create_order,
    make_token,
    mark_failed,
    mark_paid,
    read_token,
    release_stock,
)

logger = logging.getLogger(__name__)


class ShippingZoneListView(PublicReadMixin, generics.ListAPIView):
    """GET /api/shipping-zones/ → active governorates and their fees (spec §11)."""

    queryset = ShippingZone.objects.filter(is_active=True)
    serializer_class = ShippingZoneSerializer
    pagination_class = None


def demo_payments() -> bool:
    """Development only: a fake card page stands in for Paymob while it has no keys."""
    cfg = paymob.config()
    return bool(
        settings.DEBUG
        and settings.PAYMENT_DEMO
        and not any(cfg.get(key) for key in ("SECRET_KEY", "PUBLIC_KEY", "INTEGRATION_IDS"))
    )


def demo_checkout_url(order: Order, token: str) -> str:
    query = urlencode({"token": token})
    return f"{settings.SITE_URL.rstrip('/')}/api/payments/demo/{order.reference}/?{query}"


def _sold_out(exc: OutOfStock) -> Response:
    return Response(
        {"detail": msg("out_of_stock").format(name=exc.product.name, count=0)},
        status=status.HTTP_409_CONFLICT,
    )


def _created(order: Order, token: str, checkout_url: str | None) -> Response:
    return Response(
        {
            "reference": order.reference,
            "total": str(order.total),
            "created_at": order.created_at.isoformat(),
            "payment_method": order.payment_method,
            "token": token,
            "checkout_url": checkout_url,
        },
        status=status.HTTP_201_CREATED,
    )


class OrderCreateView(APIView):
    """POST /api/orders/ → 201 {reference, payment_method, token, checkout_url}."""

    permission_classes = [AllowAny]
    authentication_classes: list = []
    parser_classes = [JSONParser]

    def post(self, request):
        if refusal := guard_form_post(request, "orders"):
            return refusal
        if honeypot_triggered(request):
            reference = decoy_reference(REFERENCE_PREFIX)
            method = request.data.get("payment_method")
            return Response(
                {
                    "reference": reference,
                    "payment_method": method if method in PaymentMethod.values else "COD",
                    "token": make_token(reference),
                    "checkout_url": None,
                },
                status=status.HTTP_201_CREATED,
            )

        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        online = data["payment_method"] == PaymentMethod.PAYMOB
        if online and not (paymob.is_configured() or demo_payments()):
            return Response(
                {"detail": msg("payment_unavailable")}, status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        try:
            if not online:
                with transaction.atomic():
                    order = create_order(data, request.LANGUAGE_CODE)
                    queue_order_emails(order, "placed")
                return _created(order, make_token(order.reference), None)
            order = create_order(data, request.LANGUAGE_CODE)
        except OutOfStock as exc:
            return _sold_out(exc)

        token = make_token(order.reference)
        if demo_payments():
            return _created(order, token, demo_checkout_url(order, token))
        try:
            url = paymob.start_checkout(order, token)
        except paymob.PaymobError as exc:
            if exc.uncertain:
                # The provider may have accepted payment: preserve the order and stock.
                return _created(order, token, None)
            release_stock(order)
            order.delete()  # never seen by anyone: no email was sent for it
            return Response(
                {"detail": msg("payment_unavailable")}, status=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        return _created(order, token, url)


def _order_for_token(reference: str, token) -> Order | None:
    if read_token(token) != reference:
        return None
    return Order.objects.filter(reference=reference).first()


class OrderStatusView(APIView):
    """GET /api/orders/<reference>/status/?token= → the result page's order summary."""

    permission_classes = [AllowAny]
    authentication_classes: list = []

    def get(self, request, reference):
        if read_token(request.GET.get("token")) != reference:
            response = Response({"detail": msg("order_not_found")}, status=404)
        else:
            order = (
                Order.objects.filter(reference=reference)
                .select_related("governorate")
                .prefetch_related(
                    "items__product__collection",
                    "items__finish",
                    Prefetch(
                        "items__product__images",
                        queryset=ProductImage.objects.select_related("finish"),
                    ),
                )
                .first()
            )
            if order is None:
                response = Response({"detail": msg("order_not_found")}, status=404)
            else:
                response = Response(OrderStatusSerializer(order).data)
        add_never_cache_headers(response)
        return response


class OrderRetryPaymentView(APIView):
    """POST /api/orders/<reference>/retry-payment/ {token} → a fresh Paymob checkout URL."""

    permission_classes = [AllowAny]
    authentication_classes: list = []
    parser_classes = [JSONParser]

    def post(self, request, reference):
        if refusal := guard_form_post(request, "orders-retry"):
            return refusal
        token = request.data.get("token") or request.GET.get("token")
        order = _order_for_token(reference, token)
        if order is None:
            return Response({"detail": msg("order_not_found")}, status=404)
        if (
            order.fulfillment_status == FulfillmentStatus.CANCELLED
            or order.payment_method != PaymentMethod.PAYMOB
            or order.payment_status
            not in (
                PaymentStatus.PENDING,
                PaymentStatus.FAILED,
            )
        ):
            return Response({"detail": msg("retry_not_allowed")}, status=409)
        if demo_payments():
            url = demo_checkout_url(order, token)
        elif not paymob.is_configured():
            return Response({"detail": msg("payment_unavailable")}, status=503)
        else:
            try:
                url = paymob.start_checkout(order, token)
            except paymob.PaymobError:
                return Response({"detail": msg("payment_unavailable")}, status=503)
        if order.payment_status == PaymentStatus.FAILED:
            Order.objects.filter(pk=order.pk, payment_status=PaymentStatus.FAILED).update(
                payment_status=PaymentStatus.PENDING
            )
            order.refresh_from_db()
        return _created(order, token, url)


class OrderCancelView(APIView):
    """POST /api/orders/<reference>/cancel/ {token} → the customer cancels from the order page.

    Allowed until the order ships. The response is the updated order (with the refund owed).
    """

    permission_classes = [AllowAny]
    authentication_classes: list = []
    parser_classes = [JSONParser]

    def post(self, request, reference):
        if refusal := guard_form_post(request, "orders-cancel"):
            return refusal
        token = request.data.get("token") or request.GET.get("token")
        order = _order_for_token(reference, token)
        if order is None:
            return Response({"detail": msg("order_not_found")}, status=404)
        if not cancel_by_customer(order):
            return Response({"detail": msg("cancel_not_allowed")}, status=409)
        order.refresh_from_db()
        response = Response(OrderStatusSerializer(order).data)
        add_never_cache_headers(response)
        return response


class PaymobWebhookView(APIView):
    """POST /api/payments/paymob/webhook/?hmac=… — Paymob's transaction callback.

    HMAC-verified, idempotent on the transaction ID. Only this callback marks an order PAID.
    DRF views are CSRF-exempt when no session authentication is used.
    """

    permission_classes = [AllowAny]
    authentication_classes: list = []

    def post(self, request):
        try:
            payload = json.loads(request.body or b"{}")
        except ValueError:
            return Response({"detail": "invalid JSON"}, status=400)
        if not isinstance(payload, dict):
            return Response({"detail": "invalid payload"}, status=400)
        obj = payload.get("obj")
        received = request.GET.get("hmac") or payload.get("hmac")
        if not isinstance(obj, dict) or not paymob.verify_hmac(obj, received):
            logger.warning("Paymob webhook with a missing or invalid HMAC refused.")
            return Response({"detail": "invalid hmac"}, status=403)
        if payload.get("type", "TRANSACTION") != "TRANSACTION":
            return Response({"ok": True, "ignored": True})

        transaction_id = str(obj.get("id") or "")
        if not transaction_id:
            return Response({"detail": "missing transaction id"}, status=400)
        # merchant_order_id and special_reference are NOT signed HMAC fields.
        # Bind only to the signed provider order ID, keeping earlier retry attempts.
        order_data = obj.get("order") if isinstance(obj.get("order"), dict) else {}
        provider_order_id = str(order_data.get("id") or "")
        if not provider_order_id:
            return Response({"detail": "missing provider order id"}, status=400)
        try:
            integration = int(obj.get("integration_id"))
        except (TypeError, ValueError):
            return Response({"detail": "invalid integration"}, status=400)
        if integration not in paymob.integration_ids():
            return Response({"detail": "unexpected integration"}, status=403)
        flags = (
            "pending",
            "success",
            "error_occured",
            "is_auth",
            "is_capture",
            "is_standalone_payment",
            "is_voided",
            "is_refunded",
            "has_parent_transaction",
        )
        if any(type(obj.get(flag)) is not bool for flag in flags):
            return Response({"detail": "invalid transaction flags"}, status=400)
        # Auth-only, refund, void and child operations are not sale confirmations.
        if (
            obj["is_voided"]
            or obj["is_refunded"]
            or obj["has_parent_transaction"]
            or (obj["is_auth"] and not obj["is_capture"])
        ):
            return Response({"ok": True, "ignored": True})
        if obj["pending"]:
            return Response({"ok": True, "pending": True})

        attempt = PaymentAttempt.objects.filter(provider_order_id=provider_order_id).first()
        lookup = Order.objects.filter(payment_method=PaymentMethod.PAYMOB)
        lookup = (
            lookup.filter(pk=attempt.order_id)
            if attempt
            else lookup.filter(paymob_order_id=provider_order_id)
        )
        with transaction.atomic():
            order = lookup.select_for_update().first()
            if order is None:
                # The callback can arrive before the intention response is saved.
                return Response({"detail": "payment mapping not available yet"}, status=503)
            if attempt:
                attempt = PaymentAttempt.objects.select_for_update().get(pk=attempt.pk)
            if (
                str(obj.get("amount_cents")) != str(paymob.to_piasters(order.total))
                or obj.get("currency") != order.currency
            ):
                logger.error("Paymob amount/currency mismatch for transaction %s", transaction_id)
                if attempt:
                    attempt.state = PaymentAttempt.State.REVIEW
                    attempt.save(update_fields=["state", "updated_at"])
                return Response({"ok": True, "amount_mismatch": True})
            succeeded = (
                obj["success"]
                and not obj["error_occured"]
                and (obj["is_standalone_payment"] or obj["is_capture"])
            )
            if attempt and attempt.state == PaymentAttempt.State.PAID and not succeeded:
                return Response({"ok": True, "ignored": True})
            if order.paymob_transaction_id == transaction_id and (
                order.payment_status == PaymentStatus.PAID
                or (order.payment_status == PaymentStatus.FAILED and not succeeded)
            ):
                return Response({"ok": True, "duplicate": True})
            if attempt:
                attempt.transaction_id = transaction_id
                attempt.state = (
                    PaymentAttempt.State.PAID if succeeded else PaymentAttempt.State.FAILED
                )
                attempt.checkout_url = ""
                attempt.save(
                    update_fields=["transaction_id", "state", "checkout_url", "updated_at"]
                )
            if succeeded:
                if (
                    order.payment_status in (PaymentStatus.PAID, PaymentStatus.REFUNDED)
                    and order.paymob_transaction_id != transaction_id
                ):
                    if attempt:
                        attempt.state = PaymentAttempt.State.REVIEW
                        attempt.save(update_fields=["state", "updated_at"])
                    logger.error(
                        "Additional Paymob payment needs review for order %s", order.reference
                    )
                elif mark_paid(order, transaction_id):
                    queue_order_emails(order, "placed")
            elif (not attempt or attempt.number == order.paymob_attempts) and mark_failed(
                order, transaction_id
            ):
                queue_order_emails(order, "failed")
            return Response({"ok": True, "payment_status": order.payment_status})


@csrf_exempt  # guarded by the signed order token, and DEBUG only
@require_http_methods(["GET", "POST"])
def demo_payment_view(request, reference):
    """/api/payments/demo/<reference>/?token= — development stand-in for Paymob's card page.

    GET shows the order and a test card; POST pays or fails it exactly like Paymob's
    callback would, then returns to the site's result page.
    """
    if not demo_payments():
        raise Http404
    token = request.GET.get("token") or request.POST.get("token")
    order = _order_for_token(reference, token)
    if order is None or order.payment_method != PaymentMethod.PAYMOB:
        raise Http404
    if request.method == "POST" and order.payment_status in (
        PaymentStatus.PENDING,
        PaymentStatus.FAILED,
    ):
        transaction_id = f"DEMO-{uuid.uuid4().hex[:10].upper()}"
        with transaction.atomic():
            if request.POST.get("outcome") == "success":
                if mark_paid(order, transaction_id):
                    queue_order_emails(order, "placed")
            elif mark_failed(order, transaction_id):
                queue_order_emails(order, "failed")
        return redirect(paymob.result_url(order, token))
    with translation.override(order.language):
        return render(
            request,
            "orders/demo_payment.html",
            {
                "order": order,
                "items": order.items.select_related("product", "finish"),
                "site": SiteSettings.get_solo(),  # the cancellation policy shown before paying
            },
        )
