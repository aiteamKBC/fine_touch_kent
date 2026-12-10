from django.db.models import Count, Max, Prefetch, Q
from django.http import Http404
from rest_framework import generics
from rest_framework.pagination import PageNumberPagination

from apps.core.api import PublicReadMixin

from .models import Collection, Finish, Product, ProductImage, ProductType
from .serializers import (
    CollectionDetailSerializer,
    CollectionListSerializer,
    FinishSerializer,
    ProductDetailSerializer,
    ProductTileSerializer,
    ProductTypeSerializer,
)

RELATED_LIMIT = 4
TRUTHY = {"1", "true", "yes", "on"}


def product_queryset():
    """Active products in active collections, with everything a tile needs prefetched."""
    return (
        Product.objects.active()
        .filter(collection__is_active=True)
        .select_related("collection", "product_type", "default_finish")
        .prefetch_related(
            "finishes",
            Prefetch("images", queryset=ProductImage.objects.select_related("finish")),
        )
        .order_by("collection__order", "order", "id")
    )


def collection_queryset():
    active = Q(products__is_active=True)
    return (
        Collection.objects.active()
        .annotate(
            product_count=Count("products", filter=active),
            max_piece_count=Max("products__piece_count", filter=active),
        )
        .prefetch_related(
            Prefetch(
                "products",
                queryset=product_queryset().order_by("order", "id"),
                to_attr="active_products",
            )
        )
    )


class CatalogPagination(PageNumberPagination):
    page_size = 12  # spec §11
    page_size_query_param = "page_size"
    max_page_size = 48


class ProductTypeListView(PublicReadMixin, generics.ListAPIView):
    serializer_class = ProductTypeSerializer
    pagination_class = None

    def get_queryset(self):
        # The first few products of each type, in catalog order, to pick an illustration from.
        return ProductType.objects.prefetch_related(
            Prefetch("products", queryset=product_queryset(), to_attr="tile_products")
        )


class FinishListView(PublicReadMixin, generics.ListAPIView):
    queryset = Finish.objects.all()
    serializer_class = FinishSerializer
    pagination_class = None


class CollectionListView(PublicReadMixin, generics.ListAPIView):
    serializer_class = CollectionListSerializer
    pagination_class = None

    def get_queryset(self):
        return collection_queryset()


class CollectionDetailView(PublicReadMixin, generics.RetrieveAPIView):
    serializer_class = CollectionDetailSerializer
    lookup_field = "slug"

    def get_queryset(self):
        return collection_queryset()


class ProductListView(PublicReadMixin, generics.ListAPIView):
    """GET /api/products/?type=&collection=&featured=&has_3d=&page="""

    serializer_class = ProductTileSerializer
    pagination_class = CatalogPagination

    def get_queryset(self):
        qs = product_queryset()
        params = self.request.query_params
        if product_type := params.get("type"):
            qs = qs.filter(product_type__slug=product_type)
        if collection := params.get("collection"):
            qs = qs.filter(collection__slug__in=collection.split(",")[:20])
        if finish := params.get("finish"):
            qs = qs.filter(finishes__slug__in=finish.split(",")[:20]).distinct()
        if params.get("personalizable", "").lower() in TRUTHY:
            qs = qs.filter(is_personalizable=True)
        if search := params.get("q", "").strip()[:120]:
            qs = qs.filter(
                Q(name_ar__icontains=search)
                | Q(name_en__icontains=search)
                | Q(collection__name_ar__icontains=search)
                | Q(collection__name_en__icontains=search)
            )
        # "position" = the order set in the admin (sets are dragged into place there).
        ordering = {"name": "name", "newest": "-created_at", "position": "order"}.get(
            params.get("sort")
        )
        if ordering:
            qs = qs.order_by(ordering, "id")
        if params.get("featured", "").lower() in TRUTHY:
            qs = qs.filter(is_featured=True)
        # 3D showroom: only products that have a model.
        if params.get("has_3d", "").lower() in TRUTHY:
            qs = qs.exclude(model_3d="")
        return qs


class ProductDetailView(PublicReadMixin, generics.RetrieveAPIView):
    serializer_class = ProductDetailSerializer
    lookup_field = "slug"

    def get_queryset(self):
        return product_queryset()

    def get_object(self):
        try:
            return super().get_object()
        except Product.DoesNotExist as exc:  # pragma: no cover - get_object raises Http404
            raise Http404 from exc

    def get_serializer_context(self):
        context = super().get_serializer_context()
        if "slug" in self.kwargs:
            context["related"] = self.related_products()
        return context

    def related_products(self):
        """Manual "completes the set" relation, falling back to the same collection."""
        product = (
            Product.objects.filter(slug=self.kwargs["slug"]).only("id", "collection_id").first()
        )
        if product is None:
            return []
        manual = list(
            product_queryset().filter(pk__in=product.related_products.values("pk"))[:RELATED_LIMIT]
        )
        if manual:
            return manual
        return list(
            product_queryset()
            .filter(collection_id=product.collection_id)
            .exclude(pk=product.pk)
            .order_by("is_full_set", "order", "id")[:RELATED_LIMIT]
        )
