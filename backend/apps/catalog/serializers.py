"""
Catalog API payloads (spec §11). Every text field is already localized by the
active language (``?lang=``). Prices appear only when ``show_price`` is on.
"""

from django.db.models import Prefetch
from rest_framework import serializers

from apps.core.imaging import image_payload

from .models import Collection, Finish, Product, ProductImage, ProductType


class ProductTypeSerializer(serializers.ModelSerializer):
    # A piece of this type to illustrate it ("shop by piece" on the home page); null when none.
    image = serializers.SerializerMethodField()

    class Meta:
        model = ProductType
        fields = ["slug", "name", "image"]

    def get_image(self, obj):
        for product in getattr(obj, "tile_products", []):
            primary, _ = pick_tile_images(product)
            if primary and (payload := product_image_payload(primary, product)):
                return payload
        return None


class FinishSerializer(serializers.ModelSerializer):
    swatch_image = serializers.SerializerMethodField()

    class Meta:
        model = Finish
        fields = ["slug", "name", "swatch_hex", "swatch_image"]

    def get_swatch_image(self, obj):
        payload = image_payload(obj, "swatch_image", obj.name)
        return payload["src"] if payload else None


class CollectionRefSerializer(serializers.ModelSerializer):
    # The designs set collection names in Latin letters in both languages.
    latin_name = serializers.CharField(source="name_en", read_only=True)

    class Meta:
        model = Collection
        fields = ["slug", "name", "latin_name"]


# --------------------------------------------------------------------------- images


def product_image_payload(img: ProductImage, product: Product) -> dict | None:
    payload = image_payload(img, "image", img.alt or product.name)
    if payload is None and img.image_url:
        payload = {"src": img.image_url, "alt": img.alt or product.name}
    if payload is None:
        return None
    return {
        "id": img.pk,
        "finish": img.finish.slug if img.finish_id else None,
        "is_primary": img.is_primary,
        **payload,
    }


def _images(product: Product) -> list[ProductImage]:
    # Uses the prefetch from the views; ordering is the model's (order, id).
    return list(product.images.all())


def pick_tile_images(product: Product) -> tuple[ProductImage | None, ProductImage | None]:
    """Primary image for the tile, plus a second one for the hover crossfade (spec §9.1)."""
    images = _images(product)
    if not images:
        return None, None
    in_default = [i for i in images if i.finish_id in (product.default_finish_id, None)]
    primary = next((i for i in images if i.is_primary), None) or (in_default or images)[0]
    rest = [i for i in (in_default or images) if i.pk != primary.pk] or [
        i for i in images if i.pk != primary.pk
    ]
    return primary, (rest[0] if rest else None)


# --------------------------------------------------------------------------- products


class ProductTileSerializer(serializers.ModelSerializer):
    """Grid tile: image → name → finish swatches."""

    collection = CollectionRefSerializer()
    product_type = serializers.SlugRelatedField(slug_field="slug", read_only=True)
    finishes = FinishSerializer(many=True)
    default_finish = serializers.SlugRelatedField(slug_field="slug", read_only=True)
    price = serializers.DecimalField(
        source="public_price", max_digits=10, decimal_places=2, coerce_to_string=False
    )
    currency = serializers.SerializerMethodField()
    image = serializers.SerializerMethodField()
    hover_image = serializers.SerializerMethodField()
    card_image = serializers.SerializerMethodField()
    in_stock = serializers.BooleanField(read_only=True)
    # Units left when the product's stock is tracked; null = made to order.
    stock_left = serializers.SerializerMethodField()
    # True when the product has a 3D model (badge on cards, 3D showroom).
    has_3d = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            "has_3d",
            "slug",
            "name",
            "subtitle",
            "card_title",
            "card_image",
            "in_stock",
            "stock_left",
            "collection",
            "product_type",
            "finishes",
            "default_finish",
            "price",
            "currency",
            "is_purchasable",
            "is_personalizable",
            "is_full_set",
            "piece_count",
            "image",
            "hover_image",
        ]

    def _tile_images(self, obj):
        cache = self.context.setdefault("_tile_images", {})
        if obj.pk not in cache:
            cache[obj.pk] = pick_tile_images(obj)
        return cache[obj.pk]

    def get_has_3d(self, obj):
        return bool(obj.model_3d)

    def get_currency(self, obj):
        return "EGP" if obj.public_price is not None else None

    def get_card_image(self, obj):
        return image_payload(obj, "card_image", obj.name)

    def get_stock_left(self, obj):
        return obj.stock_quantity if obj.track_stock else None

    def get_image(self, obj):
        primary, _ = self._tile_images(obj)
        if primary:
            return product_image_payload(primary, obj)
        return image_payload(obj, "card_image", obj.name)

    def get_hover_image(self, obj):
        _, hover = self._tile_images(obj)
        return product_image_payload(hover, obj) if hover else None


class SetComponentSerializer(serializers.Serializer):
    """One line of a full set: the piece, its finish in the set and how many the set holds."""

    slug = serializers.CharField(source="piece.slug")
    name = serializers.CharField(source="piece.name")
    product_type = serializers.CharField(source="piece.product_type.slug")
    quantity = serializers.IntegerField()
    finish = serializers.SerializerMethodField()
    finishes = FinishSerializer(source="piece.finishes", many=True, read_only=True)
    dimensions = serializers.SerializerMethodField()
    price = serializers.DecimalField(
        source="piece.public_price", max_digits=10, decimal_places=2, coerce_to_string=False
    )
    is_purchasable = serializers.BooleanField(source="piece.is_purchasable")
    in_stock = serializers.BooleanField(source="piece.in_stock")
    is_available = serializers.SerializerMethodField()
    image = serializers.SerializerMethodField()

    def get_finish(self, obj):
        return FinishSerializer(obj.finish).data if obj.finish_id else None

    def get_dimensions(self, obj):
        return obj.piece.dimensions or obj.piece.measurements_text()

    def get_is_available(self, obj):
        # A hidden piece (inactive or in a hidden collection) gets no link on the site.
        return obj.piece.is_active and obj.piece.collection.is_active

    def get_image(self, obj):
        images = list(obj.piece.images.all())
        chosen = None
        if obj.finish_id:
            in_finish = [i for i in images if i.finish_id == obj.finish_id]
            chosen = next((i for i in in_finish if i.is_primary), None) or (
                in_finish[0] if in_finish else None
            )
        if chosen is None:
            chosen, _ = pick_tile_images(obj.piece)
        return product_image_payload(chosen, obj.piece) if chosen else None


class ProductDetailSerializer(ProductTileSerializer):
    dimensions = serializers.SerializerMethodField()
    components = serializers.SerializerMethodField()
    images = serializers.SerializerMethodField()
    images_by_finish = serializers.SerializerMethodField()
    related = serializers.SerializerMethodField()
    seo = serializers.SerializerMethodField()
    model_3d = serializers.SerializerMethodField()
    hotspots = serializers.SerializerMethodField()

    class Meta(ProductTileSerializer.Meta):
        fields = [
            *ProductTileSerializer.Meta.fields,
            "short_description",
            "description",
            "materials",
            "dimensions",
            "care",
            "images",
            "images_by_finish",
            "components",
            "model_3d",
            "model_material",
            "hotspots",
            "related",
            "seo",
        ]

    def get_dimensions(self, obj):
        return obj.dimensions or obj.measurements_text()

    def get_model_3d(self, obj):
        return obj.model_3d.url if obj.model_3d else None

    def get_hotspots(self, obj):
        if not obj.model_3d:
            return []
        return [
            {
                "id": h.pk,
                "kind": h.kind,
                "title": h.title,
                "text": h.text,
                "position": h.position,
                "normal": h.normal,
            }
            for h in obj.hotspots.all()
        ]

    def get_components(self, obj):
        """The pieces of a full set, in their admin order (empty for a single piece)."""
        if not obj.is_full_set:
            return []
        components = (
            obj.components.select_related(
                "piece__collection", "piece__product_type", "piece__default_finish", "finish"
            )
            .prefetch_related(
                Prefetch("piece__images", queryset=ProductImage.objects.select_related("finish"))
            )
            .order_by("order", "id")
        )
        return SetComponentSerializer(components, many=True, context=self.context).data

    def get_images(self, obj):
        return [p for img in _images(obj) if (p := product_image_payload(img, obj))]

    def get_images_by_finish(self, obj):
        """finish slug → gallery. Images without a finish apply to every finish."""
        images = _images(obj)
        shared = [i for i in images if i.finish_id is None]
        slugs = [f.slug for f in obj.finishes.all()]
        slugs += [i.finish.slug for i in images if i.finish_id and i.finish.slug not in slugs]
        galleries = {}
        for slug in slugs:
            own = [i for i in images if i.finish_id and i.finish.slug == slug]
            galleries[slug] = [
                p
                for i in sorted(own + shared, key=lambda i: (i.order, i.pk))
                if (p := product_image_payload(i, obj))
            ]
        if not slugs:
            galleries["_all"] = [p for i in shared if (p := product_image_payload(i, obj))]
        return galleries

    def get_related(self, obj):
        related = self.context.get("related", [])
        return ProductTileSerializer(related, many=True, context={}).data

    def get_seo(self, obj):
        return {
            "title": obj.seo_title or obj.name,
            "description": obj.seo_description or obj.short_description,
        }


# --------------------------------------------------------------------------- collections


class CollectionListSerializer(serializers.ModelSerializer):
    latin_name = serializers.CharField(source="name_en", read_only=True)
    piece_count = serializers.SerializerMethodField()
    product_count = serializers.IntegerField(read_only=True)
    cover_image = serializers.SerializerMethodField()
    hero_image = serializers.SerializerMethodField()
    preview = serializers.SerializerMethodField()

    class Meta:
        model = Collection
        fields = [
            "slug",
            "name",
            "latin_name",
            "descriptor",
            "is_featured",
            "piece_count",
            "product_count",
            "cover_image",
            "hero_image",
            "preview",
        ]

    def get_piece_count(self, obj):
        annotated = getattr(obj, "max_piece_count", None)
        return annotated if hasattr(obj, "max_piece_count") else obj.piece_count

    def get_cover_image(self, obj):
        return image_payload(obj, "cover_image", obj.name)

    def get_hero_image(self, obj):
        return image_payload(obj, "hero_image", obj.name)

    def get_preview(self, obj):
        """Up to 3 individual pieces (not full sets) for the All Collections rows (spec §9.2)."""
        pieces = [p for p in getattr(obj, "active_products", []) if not p.is_full_set][:3]
        out = []
        for product in pieces:
            primary, _ = pick_tile_images(product)
            out.append(
                {
                    "slug": product.slug,
                    "name": product.name,
                    "image": product_image_payload(primary, product) if primary else None,
                }
            )
        return out


class CollectionDetailSerializer(CollectionListSerializer):
    story = serializers.CharField()
    product_types = serializers.SerializerMethodField()
    finishes = serializers.SerializerMethodField()
    products = serializers.SerializerMethodField()
    full_set = serializers.SerializerMethodField()
    seo = serializers.SerializerMethodField()

    class Meta(CollectionListSerializer.Meta):
        fields = [
            *CollectionListSerializer.Meta.fields,
            "story",
            "product_types",
            "finishes",
            "products",
            "full_set",
            "seo",
        ]

    def _products(self, obj):
        return getattr(obj, "active_products", [])

    def get_product_types(self, obj):
        """Only the types present in this collection (spec §9.3 sub-bar tabs)."""
        seen = {}
        for p in self._products(obj):
            seen.setdefault(p.product_type_id, p.product_type)
        types = sorted(seen.values(), key=lambda t: (t.order, t.pk))
        return ProductTypeSerializer(types, many=True).data

    def get_finishes(self, obj):
        seen = {}
        for p in self._products(obj):
            for f in p.finishes.all():
                seen.setdefault(f.pk, f)
        return FinishSerializer(
            sorted(seen.values(), key=lambda f: (f.order, f.pk)), many=True
        ).data

    def get_products(self, obj):
        return ProductTileSerializer(self._products(obj), many=True, context={}).data

    def get_full_set(self, obj):
        """The complete set: the full-set product with the most pieces."""
        sets = [p for p in self._products(obj) if p.is_full_set]
        if not sets:
            return None
        best = max(sets, key=lambda p: (p.piece_count or 0, -p.order))
        return ProductTileSerializer(best, context={}).data

    def get_seo(self, obj):
        return {
            "title": obj.seo_title or obj.name,
            "description": obj.seo_description or obj.descriptor,
        }
