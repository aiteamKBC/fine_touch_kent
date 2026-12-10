"""
POST /api/try-on/                 → 202 {"id", "status"}   (multipart: photo, corners, …)
GET  /api/try-on/<id>/            → {"status", "image", "message"}
GET  /api/try-on/<id>/image/      → the finished JPEG (private, not cached)

The id is a random UUID: whoever holds it (the customer's browser) can see that request only.
"""

import io
import json

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils import translation
from django_q.tasks import async_task
from PIL import ExifTags, Image, ImageOps, UnidentifiedImageError
from rest_framework import serializers, status
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog.models import Finish, Product
from apps.core.forms_api import guard_form_post, honeypot_triggered

from .models import TryOn
from .solve import SolveError, order_corners

MAX_PHOTO_MB = 12
KEEP_SIDE = 2400

MESSAGES = {
    "queued": {"ar": "طلبك في الانتظار…", "en": "Your request is waiting…"},
    "running": {"ar": "نجهّز صورتك…", "en": "Preparing your image…"},
    "done": {"ar": "صورتك جاهزة.", "en": "Your image is ready."},
    "failed": {
        "ar": "تعذّر تجهيز الصورة. جرّب صورة أوضح للمكتب وحدّد أركانه الأربعة بدقة.",
        "en": "We could not prepare the image. Try a clearer desk photo and mark its four corners carefully.",
    },
    "unavailable": {
        "ar": "هذه الخدمة غير مفعّلة على الخادم بعد.",
        "en": "This service is not set up on the server yet.",
    },
    "no_model": {
        "ar": "هذا المنتج ليس له نموذج ثلاثي الأبعاد.",
        "en": "This product has no 3D model.",
    },
    "bad_photo": {"ar": "الملف ليس صورة صالحة.", "en": "This file is not a valid image."},
    "big_photo": {
        "ar": f"الصورة أكبر من {MAX_PHOTO_MB} ميجابايت.",
        "en": f"The photo is larger than {MAX_PHOTO_MB} MB.",
    },
    "bad_corners": {
        "ar": "حدّد أركان سطح المكتب الأربعة.",
        "en": "Mark the four corners of the desk top.",
    },
}


def msg(code):
    lang = (translation.get_language() or "ar")[:2]
    return MESSAGES[code].get(lang, MESSAGES[code]["ar"])


class TryOnCreateSerializer(serializers.Serializer):
    product = serializers.SlugField()
    finish = serializers.SlugField(required=False, allow_blank=True)
    photo = serializers.ImageField()
    corners = serializers.CharField()
    desk_width_cm = serializers.IntegerField(min_value=40, max_value=400)

    def validate_product(self, slug):
        product = Product.objects.filter(slug=slug, is_active=True, collection__is_active=True).first()
        if not product or not product.model_3d:
            raise serializers.ValidationError(msg("no_model"))
        return product

    def validate_photo(self, photo):
        if photo.size > MAX_PHOTO_MB * 1024 * 1024:
            raise serializers.ValidationError(msg("big_photo"))
        return photo

    def validate_corners(self, raw):
        try:
            points = json.loads(raw)
            points = [(float(x), float(y)) for x, y in points]
            if len(points) != 4 or not all(0 <= v <= 1 for p in points for v in p):
                raise ValueError
            order_corners(points)
        except (ValueError, TypeError, SolveError):
            raise serializers.ValidationError(msg("bad_corners")) from None
        # Too small an area cannot be a desk top worth rendering on.
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        if (max(xs) - min(xs)) * (max(ys) - min(ys)) < 0.01:
            raise serializers.ValidationError(msg("bad_corners"))
        return [list(p) for p in points]

    def validate(self, data):
        slug = data.get("finish")
        product = data["product"]
        data["finish"] = product.finishes.filter(slug=slug).first() if slug else product.default_finish
        return data


def clean_photo(upload):
    """Upright (EXIF orientation applied, as the browser showed it), at most KEEP_SIDE, as JPEG
    without metadata (no location). Returns (bytes, 35 mm focal length or None)."""
    try:
        image = Image.open(upload)
        exif = image.getexif()
        image = ImageOps.exif_transpose(image)
        image.load()
    except (UnidentifiedImageError, OSError):
        raise serializers.ValidationError({"photo": msg("bad_photo")}) from None
    focal = None
    try:
        tag = {v: k for k, v in ExifTags.TAGS.items()}["FocalLengthIn35mmFilm"]
        value = exif.get_ifd(ExifTags.IFD.Exif).get(tag) or exif.get(tag)
        focal = float(value) if value else None
    except Exception:  # noqa: BLE001 — EXIF is a hint only
        focal = None
    image = image.convert("RGB")
    image.thumbnail((KEEP_SIDE, KEEP_SIDE))
    buf = io.BytesIO()
    image.save(buf, "JPEG", quality=90)
    return buf.getvalue(), focal


def payload(tryon, request):
    data = {"id": str(tryon.pk), "status": tryon.status, "message": msg(tryon.status), "image": None}
    if tryon.status == TryOn.Status.DONE and tryon.result:
        data["image"] = reverse("tryon:image", args=[tryon.pk])
    return data


class TryOnCreateView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list = []
    parser_classes = [MultiPartParser]

    def post(self, request):
        if refusal := guard_form_post(request, "tryon", rate=settings.TRYON_RATE_LIMIT):
            return refusal
        if honeypot_triggered(request):
            return Response({"detail": msg("bad_photo")}, status=status.HTTP_400_BAD_REQUEST)
        serializer = TryOnCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        photo, focal = clean_photo(data["photo"])
        with transaction.atomic():
            tryon = TryOn(
                product=data["product"],
                finish=data["finish"],
                corners=data["corners"],
                desk_width_cm=data["desk_width_cm"],
                focal_35mm=focal,
                language=(translation.get_language() or "ar")[:2],
            )
            tryon.photo.save(f"{tryon.pk}.jpg", ContentFile(photo), save=False)
            tryon.save()
            transaction.on_commit(lambda: async_task("apps.tryon.tasks.render_try_on", tryon.pk))
        tryon.refresh_from_db()
        return Response(payload(tryon, request), status=status.HTTP_202_ACCEPTED)


class TryOnStatusView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list = []

    def get(self, request, pk):
        tryon = get_object_or_404(TryOn, pk=pk)
        response = Response(payload(tryon, request))
        response["Cache-Control"] = "private, no-store"
        return response


def try_on_image(request, pk):
    tryon = get_object_or_404(TryOn, pk=pk)
    if tryon.status != TryOn.Status.DONE or not tryon.result:
        raise Http404
    response = FileResponse(tryon.result.open("rb"), content_type="image/jpeg")
    response["Content-Disposition"] = f'inline; filename="kent-desk-{str(tryon.pk)[:8]}.jpg"'
    response["Cache-Control"] = "private, no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response
