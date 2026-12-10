from django.conf import settings
from rest_framework import serializers

from .imaging import image_payload
from .models import (
    Catalogue,
    CataloguePage,
    HomePage,
    HomeSection,
    MediaSlot,
    Page,
    SiteSettings,
    TrustStat,
)


class TrustStatSerializer(serializers.ModelSerializer):
    class Meta:
        model = TrustStat
        fields = ["value", "label"]


class PageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Page
        fields = ["slug", "title", "body", "seo_title", "seo_description", "updated_at"]


def site_settings_payload(site: SiteSettings) -> dict:
    """Public settings only. sales_email and every secret are deliberately absent."""
    return {
        "company_name": site.company_name,
        "founded_year": site.founded_year,
        "phone": site.phone,
        "whatsapp": site.whatsapp,
        "public_email": site.public_email,
        "address": site.address,
        "hours": site.hours,
        "map_embed_url": site.map_embed_url,
        "social": {
            "facebook": site.facebook_url,
            "instagram": site.instagram_url,
            "linkedin": site.linkedin_url,
        },
        "free_shipping_threshold": float(site.free_shipping_threshold or 0),
        # null = personalized pieces are not sold online, only by quote request.
        "personalization_fee": (
            float(site.personalization_fee_egp)
            if site.personalization_fee_egp is not None
            else None
        ),
        "cancellation": {
            "free_hours": site.cancel_free_hours,
            "fee_percent": float(site.cancel_fee_percent),
        },
        "currency": "EGP",
        "default_og_image": site.default_og_image.url if site.default_og_image else None,
        "analytics": {"ga4_id": settings.GA4_ID, "meta_pixel_id": settings.META_PIXEL_ID},
        "features": {"try_on": _try_on_enabled()},
    }


def _try_on_enabled() -> bool:
    from apps.tryon.tasks import try_on_enabled

    return try_on_enabled()


def home_payload(home: HomePage) -> dict:
    """Admin → Site content → Home page. Empty texts mean "use the design's wording"."""
    return {
        "sections": home_sections_payload(),
        "title": home.title,
        "subtitle": home.subtitle,
        "show_filters": home.show_filters,
        "sets_per_page": home.sets_per_page,
        "corporate": {
            "show": home.show_corporate,
            "title": home.corporate_title,
            "button": home.corporate_button,
            "image": home.corporate_image.url if home.corporate_image else None,
        },
    }


def home_sections_payload():
    from apps.catalog.serializers import ProductTileSerializer

    sections = HomeSection.objects.prefetch_related(
        "items",
        "products__collection",
        "products__product_type",
        "products__finishes",
        "products__images",
    )
    return [
        {
            "key": s.key,
            "visible": s.is_visible,
            "order": s.order,
            "title": s.title,
            "subtitle": s.subtitle,
            "eyebrow": s.eyebrow,
            "image": s.image.url if s.image else None,
            "video": s.video.url if s.video else None,
            "button_text": s.button_text,
            "button_url": s.button_url,
            "secondary_text": s.secondary_text,
            "secondary_url": s.secondary_url,
            "products_selected": bool(s.products.all()),
            "products": ProductTileSerializer(
                [p for p in s.products.all() if p.is_active and p.collection.is_active], many=True
            ).data,
            "items": [
                {
                    "id": i.pk,
                    "title": i.title,
                    "body": i.body,
                    "image": i.image.url if i.image else None,
                    "video": i.video.url if i.video else None,
                    "url": i.url,
                    "group": i.group,
                    "visible": i.is_visible,
                }
                for i in s.items.all()
            ],
        }
        for s in sections
    ]


def media_slots_payload() -> dict:
    """Every §17 slot key → image payload, or null when the client hasn't uploaded it yet."""
    slots = {slot.key: slot for slot in MediaSlot.objects.all()}
    payload = {}
    for key in MediaSlot.Key.values:
        slot = slots.get(key)
        payload[key] = image_payload(slot, "image", slot.alt) if slot else None
    return payload


def catalogue_summary_payload(catalogue: Catalogue) -> dict:
    """What the home section needs. Empty texts mean "use the design's wording"."""
    return {
        "visible": catalogue.is_visible,
        "eyebrow": catalogue.eyebrow,
        "title": catalogue.title,
        "tagline": catalogue.tagline,
        "description": catalogue.description,
        "browse_label": catalogue.browse_label,
        "download_label": catalogue.download_label,
        "highlights": [h.strip() for h in (catalogue.highlights or "").splitlines() if h.strip()],
        "showcase_image": image_payload(catalogue, "showcase_image"),
        "cover_image": image_payload(catalogue, "cover_image"),
        "pdf": catalogue.pdf.url if catalogue.pdf else None,
        "page_count": CataloguePage.objects.filter(is_visible=True).count(),
    }


def catalogue_payload(catalogue: Catalogue) -> dict:
    """GET /api/catalogue/: the summary plus every visible page with its photos."""
    pages = (
        CataloguePage.objects.filter(is_visible=True)
        .select_related("product__collection")
        .prefetch_related("photos")
    )
    return {
        **catalogue_summary_payload(catalogue),
        "pages": [
            {
                "id": page.pk,
                "title": page.title,
                "subtitle": page.subtitle,
                "image": image_payload(page, "image", page.title),
                "product": (
                    page.product.slug
                    if page.product and page.product.is_active and page.product.collection.is_active
                    else None
                ),
                "photos": [
                    {
                        "id": photo.pk,
                        "caption": photo.caption,
                        "image": image_payload(photo, "image", photo.caption),
                    }
                    for photo in page.photos.all()
                ],
            }
            for page in pages
        ],
    }
