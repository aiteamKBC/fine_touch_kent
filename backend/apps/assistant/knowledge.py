"""
What “Ask Kent” knows about the store: built from the live catalog and Site settings,
so admin edits reach the assistant without code changes. Cached briefly because every
chat turn needs it; the text is deterministic (stable ordering) so the model-side prompt
cache keeps hitting between turns.
"""

from __future__ import annotations

from django.core.cache import cache

from apps.catalog.models import Collection, Product
from apps.core.models import SiteSettings

CACHE_KEY = "assistant:knowledge:v1"
CACHE_SECONDS = 300

# Site pages the assistant may link to (frontend routes, see frontend/src/app/router.tsx).
PAGES = [
    ("sets", "الأطقم والمجموعات", "Desk sets"),
    ("products", "حسب القطعة", "Shop by piece"),
    ("collections", "المجموعات", "Collections"),
    ("personalization", "التخصيص (نقش الاسم والشعار)", "Personalization (name and logo engraving)"),
    ("corporate", "طلبات الشركات والجهات", "Corporate orders"),
    ("contact", "تواصل معنا", "Contact us"),
    ("about", "عن كنت", "About Kent"),
]


def _both(obj, field: str) -> str:
    """“عربي / English” from a modeltranslation field, skipping empty halves."""
    ar = (getattr(obj, f"{field}_ar", "") or "").strip()
    en = (getattr(obj, f"{field}_en", "") or "").strip()
    if ar and en and ar != en:
        return f"{ar} / {en}"
    return ar or en


def _one_line(text: str, limit: int = 220) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def _product_line(p: Product) -> str:
    parts = [f"- {_both(p, 'name')}"]
    if p.product_type_id:
        parts.append(_both(p.product_type, "name"))
    if p.collection_id:
        parts.append(f"collection: {_both(p.collection, 'name')}")
    if p.is_full_set:
        count = p.piece_count or p.component_piece_total
        parts.append(f"full set ({count} pieces)" if count else "full set")
    finishes = [_both(f, "name") for f in p.finishes.all()]
    if finishes:
        parts.append("finishes: " + ", ".join(finishes))
    if p.public_price is not None:
        parts.append(f"price: {p.public_price:f} EGP")
    else:
        parts.append("price: on quotation")
    parts.append("can be bought online" if p.is_purchasable else "order by quote request")
    if p.is_personalizable:
        parts.append("personalizable")
    if not p.in_stock:
        parts.append("currently out of stock")
    size = p.measurements_text() or _one_line(p.dimensions_en or p.dimensions_ar or "", 80)
    if size:
        parts.append(f"size: {size}")
    materials = _one_line(p.materials_en or p.materials_ar or "", 120)
    if materials:
        parts.append(f"materials: {materials}")
    summary = _one_line(p.short_description_ar or p.short_description_en or "", 160)
    if summary:
        parts.append(summary)
    parts.append(f"page: /{{lang}}/products/{p.slug}")
    return " | ".join(parts)


def build_knowledge() -> str:
    site = SiteSettings.get_solo()
    lines = ["# Store facts"]
    facts = {
        "Company": site.company_name,
        "Founded": getattr(site, "founded_year", ""),
        "Phone": site.phone,
        "WhatsApp": site.whatsapp,
        "Email": site.public_email,
        "Address": site.address,
        "Working hours": site.hours,
        "Free shipping above (EGP)": getattr(site, "free_shipping_threshold", None),
        "Personalization fee (EGP)": getattr(site, "personalization_fee_egp", None),
    }
    for label, value in facts.items():
        # Skip unset values, zero amounts and seed placeholders such as “[PHONE]”.
        if value in (None, "") or (not isinstance(value, str) and not value):
            continue
        if isinstance(value, str) and value.strip().startswith("["):
            continue
        lines.append(f"- {label}: {value}")
    lines += [
        "- Shipping inside Egypt: a flat fee per governorate, shown at checkout.",
        "- Personalized items cannot be returned unless they arrive defective.",
        "- Prices marked “on quotation” are given by the sales team after a quote request.",
        "",
        "# Site pages (replace {lang} with ar or en)",
    ]
    lines += [f"- /{{lang}}/{path}: {ar} / {en}" for path, ar, en in PAGES]

    lines += ["", "# Collections"]
    for c in Collection.objects.active().order_by("order", "id"):
        descriptor = _one_line(_both(c, "descriptor"), 160)
        line = f"- {_both(c, 'name')}" + (f" | {descriptor}" if descriptor else "")
        lines.append(f"{line} | page: /{{lang}}/collections/{c.slug}")

    products = (
        Product.objects.active()
        .select_related("collection", "product_type")
        .prefetch_related("finishes", "components")
        .order_by("-is_full_set", "order", "id")
    )
    lines += ["", "# Products (full sets first, then single pieces)"]
    lines += [_product_line(p) for p in products]
    return "\n".join(lines)


def store_knowledge() -> str:
    text = cache.get(CACHE_KEY)
    if text is None:
        text = build_knowledge()
        cache.set(CACHE_KEY, text, CACHE_SECONDS)
    return text
