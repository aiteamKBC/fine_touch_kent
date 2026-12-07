"""Builds catalogue pages from the published sets (admin → Catalogue pages → “Add pages”).

Each set gets one page: its name, its studio/main photo and up to four of its pieces with their
names as captions (or, for a set without listed pieces, its other gallery photos). Photos are copied, so editing or deleting a page never touches the product.
"""

from __future__ import annotations

import logging
from pathlib import PurePosixPath

from django.core.files.base import ContentFile
from django.db import transaction
from django.db.models import Max

from .models import CataloguePage, CataloguePhoto

logger = logging.getLogger(__name__)

MAX_PHOTOS = 4


def _primary(product):
    images = list(product.images.all())
    return next((i for i in images if i.is_primary), images[0] if images else None)


def _copy(field_file) -> ContentFile | None:
    """The file's bytes under its own name, or None when it is missing from storage."""
    try:
        with field_file.open("rb") as source:
            data = source.read()
    except (FileNotFoundError, OSError, ValueError):
        logger.warning("Catalogue: image %s is missing; skipped.", field_file.name)
        return None
    return ContentFile(data, name=PurePosixPath(field_file.name).name)


def pages_from_sets() -> int:
    """Add a page for every published set that has none yet. Returns the number added."""
    from apps.catalog.models import Product

    linked = set(
        CataloguePage.objects.filter(product__isnull=False).values_list("product_id", flat=True)
    )
    sets = (
        Product.objects.filter(is_full_set=True, is_active=True, collection__is_active=True)
        .exclude(pk__in=linked)
        .select_related("collection")
        .prefetch_related("images", "components__piece__images")
        .order_by("collection__order", "pk")
    )
    order = (CataloguePage.objects.aggregate(n=Max("order"))["n"] or 0) + 1
    created = 0
    for product in sets:
        main = product.card_image or (image.image if (image := _primary(product)) else None)
        main_file = _copy(main) if main else None
        if main_file is None:
            continue
        with transaction.atomic():
            page = CataloguePage(
                title_ar=product.collection.name_ar or product.name_ar or product.name,
                title_en=product.card_title or product.collection.name_en or product.name_en or "",
                subtitle_ar=product.subtitle_ar or "",
                subtitle_en=product.subtitle_en or "",
                product=product,
                order=order,
            )
            page.image.save(main_file.name, main_file, save=False)
            page.save()
            seen = set()
            photo_order = 0
            for component in product.components.all():
                piece = component.piece
                if piece.pk in seen or photo_order >= MAX_PHOTOS:
                    continue
                seen.add(piece.pk)
                image = _primary(piece)
                content = _copy(image.image) if image else None
                if content is None:
                    continue
                photo = CataloguePhoto(
                    page=page,
                    caption_ar=piece.name_ar or piece.name,
                    caption_en=piece.name_en or "",
                    order=photo_order,
                )
                photo.image.save(content.name, content, save=False)
                photo.save()
                photo_order += 1
            # A set without listed pieces: its other gallery photos, uncaptioned.
            main_name = main.name
            for image in product.images.all():
                if photo_order >= MAX_PHOTOS:
                    break
                if image.image.name == main_name:
                    continue
                content = _copy(image.image)
                if content is None:
                    continue
                photo = CataloguePhoto(page=page, order=photo_order)
                photo.image.save(content.name, content, save=False)
                photo.save()
                photo_order += 1
        order += 1
        created += 1
    return created
