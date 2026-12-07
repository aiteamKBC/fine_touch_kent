"""Shared metadata for the public HTML response and client-side navigation."""

import json
import re
from urllib.parse import parse_qs, urlsplit
from xml.etree.ElementTree import Element, SubElement, tostring

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.utils.translation import override
from django.views.decorators.http import require_safe

from apps.catalog.models import Collection, Product

from .models import Page, SiteSettings

BRAND = "Kent Fine Touch"
# The brand as visitors read it in the tab title: each page stays in one language.
BRAND_TITLE = {"ar": "كنت فاين تاتش", "en": BRAND}
PAGES = {
    "": (
        ("أطقم وإكسسوارات مكاتب تنفيذية", "Executive desk sets and accessories"),
        (
            "اكتشف أطقم وإكسسوارات المكاتب من كنت: خشب وجلد وتفاصيل معدنية، مع تخصيص لوحات الأسماء وطلبات الشركات في مصر.",
            "Explore Kent wood and leather desk sets, executive accessories, personalized nameplates and corporate orders in Egypt.",
        ),
    ),
    "sets": (
        ("أطقم المكاتب", "Desk sets"),
        (
            "تصفح أطقم المكاتب الخشبية والجلدية من كنت، وقارن القطع والتشطيبات لاختيار الطقم المناسب لمساحة عملك.",
            "Browse Kent wood and leather desk sets. Compare pieces and finishes to find the right set for your workspace.",
        ),
    ),
    "products": (
        ("إكسسوارات وقطع المكاتب", "Desk accessories"),
        (
            "اكتشف قطع المكاتب من كنت: قواعد المكتب وحوامل الأقلام ولوحات الأسماء والصواني، بتشطيبات متنوعة.",
            "Discover Kent desk pads, pen holders, nameplates and trays in a choice of coordinated finishes.",
        ),
    ),
    "collections": (
        ("مجموعات كنت", "Kent collections"),
        (
            "استكشف مجموعات كنت للمكاتب التنفيذية وتعرف على خامات كل مجموعة وتشطيباتها وقطعها المتناسقة.",
            "Explore Kent executive desk collections, their materials, finishes and coordinating accessories.",
        ),
    ),
    "personalization": (
        ("تخصيص لوحات الأسماء", "Personalized nameplates"),
        (
            "صمم لوحة اسمك مع كنت، واختر النص والشعار المناسبين لمكتبك مع مراجعة التصميم قبل التنفيذ.",
            "Personalize your Kent nameplate with your name and emblem, with artwork reviewed before production.",
        ),
    ),
    "corporate": (
        ("طلبات الشركات والمؤسسات", "Corporate orders"),
        (
            "تواصل مع كنت لتنسيق أطقم المكاتب والهدايا المؤسسية وتخصيص لوحات الأسماء بما يناسب هوية شركتك.",
            "Discuss executive desk sets, business gifts and personalized nameplates for your organization with Kent.",
        ),
    ),
    "about": (
        ("عن كنت", "About Kent"),
        (
            "تعرف على كنت فاين تاتش ومجموعاتها من إكسسوارات المكاتب التنفيذية الخشبية والجلدية وتفاصيل التخصيص.",
            "Discover Kent Fine Touch and its wood and leather executive desk accessories and personalization options.",
        ),
    ),
    "catalogue": (
        ("كتالوج أطقم كنت", "Kent catalogue"),
        (
            "استعرض كتالوج أطقم كنت المكتبية: المجموعات والتشطيبات وتفاصيل القطع في مكان واحد.",
            "Browse the Kent desk set catalogue: collections, finishes and piece details in one place.",
        ),
    ),
    "contact": (
        ("تواصل معنا", "Contact Kent"),
        (
            "تواصل مع فريق كنت للاستفسار عن أطقم المكاتب والقطع والتخصيص وطلبات الشركات في مصر.",
            "Contact Kent for help with desk sets, accessories, personalization and corporate orders in Egypt.",
        ),
    ),
}
PRIVATE_PATHS = {
    "orders",
    "cart",
    "checkout",
    "checkout/result",
    "legal/privacy",
    "legal/terms",
    "legal/shipping-returns",
}


def origin():
    return settings.SITE_URL.rstrip("/")


def absolute(path):
    if urlsplit(path).scheme in {"http", "https"}:
        return path
    return origin() + "/" + path.lstrip("/")


def clean(text):
    return " ".join(strip_tags(text or "").split())


def metadata(path):
    parts = urlsplit(path)
    match = re.fullmatch(r"/(ar|en)(?:/(.*?))?/?", parts.path)
    lang, route = (
        (match.group(1), (match.group(2) or "").rstrip("/")) if match else ("ar", "__missing__")
    )
    index = 0 if lang == "ar" else 1
    canonical = absolute(f"/{lang}" + (f"/{route}" if route != "" else ""))
    title, description = PAGES.get(route, PAGES[""])
    title, description = title[index], description[index]
    status = 200
    indexable = route in PAGES
    image = ""
    schema = []
    with override(lang):
        site = SiteSettings.objects.first()
        if site and site.default_og_image:
            image = absolute(site.default_og_image.url)
        if route.startswith("products/"):
            product = (
                Product.objects.filter(slug=route[9:], is_active=True, collection__is_active=True)
                .prefetch_related("images")
                .first()
            )
            if product:
                indexable = True
                title = getattr(product, f"seo_title_{lang}") or product.name
                description = (
                    getattr(product, f"seo_description_{lang}")
                    or product.short_description
                    or product.description
                    or product.name
                )
                photo = next((p for p in product.images.all() if p.is_primary), None) or next(
                    iter(product.images.all()), None
                )
                if photo:
                    image = absolute(photo.image.url)
                elif product.card_image:
                    image = absolute(product.card_image.url)
                item = {
                    "@context": "https://schema.org",
                    "@type": "Product",
                    "name": product.name,
                    "description": clean(description),
                    "url": canonical,
                    "brand": {"@type": "Brand", "name": BRAND},
                }
                if image:
                    item["image"] = [image]
                if product.code:
                    item["sku"] = product.code
                if (
                    product.show_price
                    and product.is_purchasable
                    and product.price_egp
                    and product.price_egp > 0
                ):
                    item["offers"] = {
                        "@type": "Offer",
                        "url": canonical,
                        "priceCurrency": "EGP",
                        "price": str(product.price_egp),
                        "availability": "https://schema.org/"
                        + ("InStock" if product.in_stock else "OutOfStock"),
                    }
                schema.append(item)
            else:
                status = 404
        elif route.startswith("collections/"):
            collection = Collection.objects.filter(slug=route[12:], is_active=True).first()
            if collection:
                indexable = True
                title = getattr(collection, f"seo_title_{lang}") or collection.name
                description = (
                    getattr(collection, f"seo_description_{lang}")
                    or collection.descriptor
                    or collection.story
                    or collection.name
                )
                photo = collection.hero_image or collection.cover_image
                if photo:
                    image = absolute(photo.url)
            else:
                status = 404
        elif route == "about":
            page = Page.objects.filter(slug="about").first()
            if page:
                title = getattr(page, f"seo_title_{lang}") or title
                description = getattr(page, f"seo_description_{lang}") or description
        elif route not in PAGES and route not in PRIVATE_PATHS:
            status = 404
        elif route in PRIVATE_PATHS:
            title = (
                {
                    "cart": "سلة المشتريات",
                    "orders": "طلباتي",
                    "checkout": "إتمام الشراء",
                    "checkout/result": "نتيجة الطلب",
                }
                if lang == "ar"
                else {
                    "cart": "Shopping cart",
                    "orders": "My orders",
                    "checkout": "Checkout",
                    "checkout/result": "Order result",
                }
            ).get(route, BRAND_TITLE[lang])
            description = title
        if route == "":
            org = {
                "@context": "https://schema.org",
                "@type": "Organization",
                "name": BRAND,
                "url": origin(),
            }
            if site:
                org["sameAs"] = [
                    u for u in [site.facebook_url, site.instagram_url, site.linkedin_url] if u
                ]
                if site.phone:
                    org["telephone"] = site.phone
            schema.extend(
                [
                    org,
                    {
                        "@context": "https://schema.org",
                        "@type": "WebSite",
                        "name": BRAND,
                        "url": origin(),
                        "inLanguage": ["ar", "en"],
                    },
                ]
            )
    if status == 404:
        title = "الصفحة غير موجودة" if lang == "ar" else "Page not found"
        description = title
        indexable = False
    # Filter/search variants should not compete with the clean catalog URL.
    if set(parse_qs(parts.query)) & {
        "q",
        "finish",
        "sort",
        "type",
        "collection",
        "page",
        "personalizable",
    }:
        indexable = False
    if indexable and route:
        schema.append(
            {
                "@context": "https://schema.org",
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": 1,
                        "name": "الرئيسية" if lang == "ar" else "Home",
                        "item": absolute(f"/{lang}"),
                    },
                    {"@type": "ListItem", "position": 2, "name": clean(title), "item": canonical},
                ],
            }
        )
    return {
        "title": clean(title) + " | " + BRAND_TITLE[lang],
        "description": clean(description)[:170],
        "canonical": canonical,
        "lang": lang,
        "image": image,
        "status": status,
        "robots": (
            "index,follow,max-image-preview:large"
            if indexable and settings.SEO_INDEXABLE
            else "noindex,follow"
        ),
        "alternates": (
            {code: absolute(f"/{code}" + (f"/{route}" if route else "")) for code in ("ar", "en")}
            if indexable
            else {}
        ),
        "schema": schema,
    }


@require_safe
def seo_api(request):
    path = request.GET.get("path", "/ar")
    if len(path) > 2048 or not path.startswith("/") or path.startswith("//"):
        return JsonResponse({"error": "Invalid public path"}, status=400)
    return JsonResponse(metadata(path))


@require_safe
def robots(request):
    lines = ["User-agent: *"]
    if settings.SEO_INDEXABLE:
        lines += [
            f"Disallow: /{settings.ADMIN_PATH}/",
            "Disallow: /api/",
            "Disallow: /media/private/",
            "Sitemap: " + absolute("/sitemap.xml"),
        ]
    else:
        lines += ["Disallow: /"]
    return HttpResponse("\n".join(lines) + "\n", content_type="text/plain; charset=utf-8")


@require_safe
def sitemap(request):
    root = Element(
        "urlset",
        {
            "xmlns": "http://www.sitemaps.org/schemas/sitemap/0.9",
            "xmlns:xhtml": "http://www.w3.org/1999/xhtml",
        },
    )
    entries = [(route, None) for route in PAGES]
    entries += [
        (f"collections/{slug}", updated)
        for slug, updated in Collection.objects.filter(is_active=True).values_list(
            "slug", "updated_at"
        )
    ]
    entries += [
        (f"products/{slug}", updated)
        for slug, updated in Product.objects.filter(
            is_active=True, collection__is_active=True
        ).values_list("slug", "updated_at")
    ]
    for route, updated in entries:
        for lang in ("ar", "en"):
            entry = SubElement(root, "url")
            SubElement(entry, "loc").text = absolute(f"/{lang}" + (f"/{route}" if route else ""))
            if updated:
                SubElement(entry, "lastmod").text = updated.isoformat()
            for code in ("ar", "en", "x-default"):
                SubElement(
                    entry,
                    "xhtml:link",
                    {
                        "rel": "alternate",
                        "hreflang": code,
                        "href": absolute(
                            f"/{'ar' if code == 'x-default' else code}"
                            + (f"/{route}" if route else "")
                        ),
                    },
                )
    return HttpResponse(
        tostring(root, encoding="utf-8", xml_declaration=True), content_type="application/xml"
    )


@require_safe
def storefront(request, public_path=""):
    """Serve the Vite build with metadata in the initial HTML for all visitors."""
    index = settings.FRONTEND_DIST / "index.html"
    if not index.is_file():
        return HttpResponse("Build the storefront with: cd frontend && npm run build", status=503)
    data = metadata(
        "/"
        + public_path
        + ("?" + request.META["QUERY_STRING"] if request.META.get("QUERY_STRING") else "")
    )
    html = index.read_text(encoding="utf-8")
    html = re.sub(r"<title>.*?</title>", "", html, flags=re.S)
    html = re.sub(
        r"<html\b[^>]*>",
        f'<html lang="{data["lang"]}" dir="{"rtl" if data["lang"] == "ar" else "ltr"}" data-theme="dark">',
        html,
        count=1,
    )
    schema = (
        json.dumps(data["schema"], ensure_ascii=False)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )
    head = render_to_string("seo/head.html", {**data, "schema_json": schema})
    html = html.replace("</head>", head + "</head>", 1)
    response = HttpResponse(html, status=data["status"])
    response["X-Robots-Tag"] = data["robots"]
    return response
