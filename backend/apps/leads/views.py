from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.forms_api import decoy_reference, guard_form_post, honeypot_triggered
from apps.core.roles import is_admin_user
from apps.notifications.tasks import queue_contact_email, queue_quote_emails

from .models import QuoteAttachment
from .serializers import ContactMessageCreateSerializer, QuoteRequestCreateSerializer


@staff_member_required(login_url=reverse_lazy("admin:login"))
def attachment_download(request, pk):
    attachment = get_object_or_404(QuoteAttachment.objects.select_related("quote"), pk=pk)
    if not request.user.has_perm("leads.view_quoterequest") or (
        attachment.quote.confidential and not is_admin_user(request.user)
    ):
        raise PermissionDenied
    response = FileResponse(
        attachment.file.open("rb"),
        as_attachment=True,
        filename=attachment.original_name,
        content_type="application/octet-stream",
    )
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"
    return response


class QuoteCreateView(APIView):
    """POST /api/quotes/ → 201 {"reference": "KQ-2026-000123"} (spec §11)."""

    permission_classes = [AllowAny]
    authentication_classes: list = []
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def post(self, request):
        if refusal := guard_form_post(request, "quotes"):
            return refusal
        if honeypot_triggered(request):
            return Response({"reference": decoy_reference("KQ")}, status=status.HTTP_201_CREATED)

        serializer = QuoteRequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        language = serializer.validated_data.get("language") or request.LANGUAGE_CODE
        with transaction.atomic():
            quote = serializer.save(language=language)
            queue_quote_emails(quote)
        return Response({"reference": quote.reference}, status=status.HTTP_201_CREATED)


class ContactCreateView(APIView):
    """POST /api/contact/ → 201 {"ok": true} (spec §11)."""

    permission_classes = [AllowAny]
    authentication_classes: list = []
    parser_classes = [JSONParser, FormParser]

    def post(self, request):
        if refusal := guard_form_post(request, "contact"):
            return refusal
        if honeypot_triggered(request):
            return Response({"ok": True}, status=status.HTTP_201_CREATED)
        serializer = ContactMessageCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            message = serializer.save(language=request.LANGUAGE_CODE)
            queue_contact_email(message)
        return Response({"ok": True}, status=status.HTTP_201_CREATED)
