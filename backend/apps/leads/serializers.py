import json
import re

from django.conf import settings
from django.utils import translation
from rest_framework import serializers

from apps.catalog.models import Collection, Finish, Product
from apps.core.forms_api import msg

from .models import ContactMessage, Country, Language, QuoteAttachment, QuoteRequest
from .request_details import CorporateDetails, PersonalizationDetails, validate_attachment

PHONE_RE = re.compile(r"^\+?[0-9][0-9\s\-().]{6,24}$")
UTM_KEYS = (
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "gclid",
    "fbclid",
)


def clean_phone(value: str) -> str:
    value = value.strip()
    digits = re.sub(r"\D", "", value)
    if not PHONE_RE.match(value) or not 7 <= len(digits) <= 15:
        raise serializers.ValidationError(msg("invalid_phone"))
    return value


def clean_utm(value) -> dict:
    """UTM params captured on landing (spec §13.2). Accepts a dict or a JSON string (multipart)."""
    if value in (None, ""):
        return {}
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return {}
    if not isinstance(value, dict):
        return {}
    return {k: str(v)[:200] for k, v in value.items() if k in UTM_KEYS and v not in (None, "")}


class QuoteRequestCreateSerializer(serializers.ModelSerializer):
    files = serializers.ListField(
        child=serializers.FileField(validators=[validate_attachment]),
        max_length=3,
        required=False,
        write_only=True,
    )
    privacy_consent = serializers.BooleanField(required=False, write_only=True)
    request_details = serializers.JSONField(required=False)
    phone = serializers.CharField(max_length=30)
    country = serializers.ChoiceField(choices=Country.choices)
    quantity = serializers.IntegerField(
        min_value=1, max_value=100000, required=False, allow_null=True
    )
    message = serializers.CharField(max_length=3000, required=False, allow_blank=True)
    product = serializers.SlugRelatedField(
        slug_field="slug",
        queryset=Product.objects.active().filter(collection__is_active=True),
        required=False,
        allow_null=True,
    )
    collection = serializers.SlugRelatedField(
        slug_field="slug",
        queryset=Collection.objects.active(),
        required=False,
        allow_null=True,
    )
    finish = serializers.SlugRelatedField(
        slug_field="slug", queryset=Finish.objects.all(), required=False, allow_null=True
    )
    language = serializers.ChoiceField(choices=Language.choices, required=False)
    utm = serializers.JSONField(required=False)
    page_url = serializers.CharField(max_length=500, required=False, allow_blank=True)

    class Meta:
        model = QuoteRequest
        fields = [
            "name",
            "phone",
            "email",
            "organization",
            "country",
            "quantity",
            "message",
            "product",
            "collection",
            "finish",
            "page_url",
            "language",
            "utm",
            "request_kind",
            "request_details",
            "confidential",
            "files",
            "privacy_consent",
        ]

    def validate_name(self, value):
        return value.strip()

    def validate_phone(self, value):
        return clean_phone(value)

    def validate_utm(self, value):
        return clean_utm(value)

    def validate(self, attrs):
        kind = attrs.get("request_kind", "quote")
        if kind != "quote":
            if not attrs.get("privacy_consent"):
                raise serializers.ValidationError(
                    {
                        "privacy_consent": "Please accept the privacy notice / يرجى الموافقة على سياسة الخصوصية"
                    }
                )
            details_class = (
                PersonalizationDetails if kind == "personalization" else CorporateDetails
            )
            details = details_class(data=attrs.get("request_details", {}))
            if not details.is_valid():
                raise serializers.ValidationError({"request_details": details.errors})
            attrs["request_details"] = details.validated_data
            if kind == "corporate" and (not attrs.get("organization") or not attrs.get("email")):
                raise serializers.ValidationError(
                    {
                        "organization": "Organization and email are required / اسم الجهة والبريد الإلكتروني مطلوبان"
                    }
                )
        product = attrs.get("product")
        finish = attrs.get("finish")
        if product is not None:
            collection = attrs.get("collection")
            if collection is not None and collection.pk != product.collection_id:
                raise serializers.ValidationError({"collection": msg("invalid_collection")})
            if finish is not None and not product.finishes.filter(pk=finish.pk).exists():
                raise serializers.ValidationError({"finish": msg("invalid_finish")})
            attrs.setdefault("collection", product.collection)
            if attrs.get("collection") is None:
                attrs["collection"] = product.collection
        return attrs

    def create(self, validated_data):
        files = validated_data.pop("files", [])
        validated_data.pop("privacy_consent", None)
        if validated_data.get("request_kind") == "personalization":
            validated_data["personalization"] = validated_data.get("request_details", {})
        quote = super().create(validated_data)
        for file in files:
            QuoteAttachment.objects.create(quote=quote, file=file, original_name=file.name[:255])
        return quote


CONTACT_REQUIRED = {
    "ar": "يرجى إدخال البريد الإلكتروني أو رقم الموبايل.",
    "en": "Please enter an email address or a mobile number.",
}


class ContactMessageCreateSerializer(serializers.ModelSerializer):
    """POST /api/contact/ (spec §9.8). The home-page form sends only name, email, message."""

    name = serializers.CharField(max_length=120)
    phone = serializers.CharField(max_length=30, required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    subject = serializers.ChoiceField(
        choices=ContactMessage.Subject.choices, required=False, default="general"
    )
    message = serializers.CharField(max_length=3000)
    utm = serializers.JSONField(required=False)

    class Meta:
        model = ContactMessage
        fields = ["name", "phone", "email", "subject", "message", "utm"]

    def validate_name(self, value):
        return value.strip()

    def validate_phone(self, value):
        return clean_phone(value) if value.strip() else ""

    def validate_utm(self, value):
        return clean_utm(value)

    def validate(self, attrs):
        if not attrs.get("email") and not attrs.get("phone"):
            lang = (translation.get_language() or settings.LANGUAGE_CODE)[:2]
            raise serializers.ValidationError(
                {"email": CONTACT_REQUIRED.get(lang, CONTACT_REQUIRED["ar"])}
            )
        return attrs
