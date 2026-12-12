from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from apps.catalog.models import Product
from apps.orders.models import Order
from apps.orders.services import read_token

from .models import Review, ReviewKind


class ReviewCreateSerializer(serializers.ModelSerializer):
    """Public submission. Anyone may post; an order is linked only when a valid
    reference + token pair is supplied (the customer came from their order page)."""

    order_reference = serializers.CharField(required=False, allow_blank=True, write_only=True)
    order_token = serializers.CharField(required=False, allow_blank=True, write_only=True)
    product_slug = serializers.SlugField(required=False, allow_blank=True, write_only=True)

    class Meta:
        model = Review
        fields = [
            "kind",
            "rating",
            "comment",
            "image",
            "author_name",
            "author_email",
            "consent_display",
            "order_reference",
            "order_token",
            "product_slug",
        ]

    def validate_rating(self, value):
        if value is not None and not (1 <= value <= 5):
            raise serializers.ValidationError(_("Rating must be between 1 and 5."))
        return value

    def validate(self, attrs):
        kind = attrs.get("kind") or ReviewKind.ORDER
        if kind == ReviewKind.ORDER and not attrs.get("rating"):
            raise serializers.ValidationError({"rating": _("Choose a rating from 1 to 5.")})
        if kind == ReviewKind.SITE and not (attrs.get("comment") or "").strip():
            raise serializers.ValidationError({"comment": _("Write your note.")})

        # Resolve an order only when the signed token matches its reference.
        reference = (attrs.pop("order_reference", "") or "").strip()
        token = (attrs.pop("order_token", "") or "").strip()
        attrs["_order"] = None
        if reference and token and read_token(token) == reference:
            attrs["_order"] = Order.objects.filter(reference=reference).first()

        slug = (attrs.pop("product_slug", "") or "").strip()
        attrs["_product"] = Product.objects.filter(slug=slug).first() if slug else None
        return attrs

    def create(self, validated_data):
        order = validated_data.pop("_order", None)
        product = validated_data.pop("_product", None)
        if order is not None:
            validated_data["order"] = order
            validated_data.setdefault("author_email", order.email or "")
        if product is not None:
            validated_data["product"] = product
        return super().create(validated_data)


class ReviewPublicSerializer(serializers.ModelSerializer):
    """What «آراء عملائنا» shows on the site: no contact details, reply included."""

    product_name = serializers.SerializerMethodField()
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = [
            "id",
            "author_name",
            "rating",
            "comment",
            "reply",
            "product_name",
            "image_url",
            "created_at",
        ]

    def get_product_name(self, obj):
        return obj.product.name if obj.product else ""

    def get_image_url(self, obj):
        request = self.context.get("request")
        if not obj.image:
            return ""
        url = obj.image.url
        return request.build_absolute_uri(url) if request else url
