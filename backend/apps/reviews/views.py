from django.db import transaction
from rest_framework import status
from rest_framework.generics import ListAPIView
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.forms_api import guard_form_post, honeypot_triggered

from .models import Review
from .serializers import ReviewCreateSerializer, ReviewPublicSerializer


class ReviewCreateView(APIView):
    """POST /api/reviews/ → 201 {"ok": true}. Open to anyone, rate-limited + honeypot."""

    permission_classes = [AllowAny]
    authentication_classes: list = []
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def post(self, request):
        if refusal := guard_form_post(request, "reviews"):
            return refusal
        if honeypot_triggered(request):
            return Response({"ok": True}, status=status.HTTP_201_CREATED)

        serializer = ReviewCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        language = request.LANGUAGE_CODE
        with transaction.atomic():
            serializer.save(language=language)
        return Response({"ok": True}, status=status.HTTP_201_CREATED)


class PublishedReviewsView(ListAPIView):
    """GET /api/reviews/published/ → the reviews chosen for «آراء عملائنا»."""

    permission_classes = [AllowAny]
    authentication_classes: list = []
    serializer_class = ReviewPublicSerializer
    pagination_class = None

    def get_queryset(self):
        return (
            Review.objects.filter(is_published=True)
            .select_related("product")
            .order_by("-created_at")[:24]
        )
