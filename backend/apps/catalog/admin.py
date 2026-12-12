import json

from django import forms
from django.conf import settings
from django.contrib import admin, messages
from django.db.models import Count, Prefetch
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.formats import number_format
from django.utils.html import escapejs, format_html, format_html_join
from django.utils.safestring import mark_safe
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin, TabularInline
from unfold.contrib.filters.admin import DropdownFilter, RelatedDropdownFilter
from unfold.decorators import action, display
from unfold.widgets import UnfoldAdminCheckboxSelectMultipleWidget

from .models import (
    MISSING,
    Collection,
    DeskSet,
    Finish,
    Piece,
    PriceStock,
    Product,
    ProductHotspot,
    ProductImage,
    ProductType,
    SetComponent,
)

COPY_REVIEW = "[COPY REVIEW]"


def thumb(url, size=56):
    return format_html(
        '<img class="kent-thumb" src="{}" alt="" style="width:{}px;height:{}px">',
        url,
        size,
        size,
    )


def wide_thumb(url, width=150, height=86):
    """Product picture as the designs show it in lists: wide, softly rounded."""
    return format_html(
        '<img class="kent-thumb" src="{}" alt="" style="width:{}px;height:{}px">',
        url,
        width,
        height,
    )


def primary_image_url(product):
    images = list(product.images.all())
    image = next((i for i in images if i.is_primary), images[0] if images else None)
    return image.get_url() if image else None


def site_url(product, lang="ar"):
    return f"{settings.SITE_URL.rstrip('/')}/{lang}/products/{product.slug}"


# --------------------------------------------------------------------------- collections


@admin.register(Collection)
class CollectionAdmin(ModelAdmin):
    list_display = [
        "cover",
        "name",
        "slug",
        "piece_count_display",
        "products_count",
        "is_featured",
        "is_active",
    ]
    list_display_links = ["cover", "name"]
    list_editable = ["is_featured", "is_active"]
    ordering_field = "order"
    hide_ordering_field = True
    search_fields = ["name_ar", "name_en", "slug"]
    prepopulated_fields = {"slug": ("name_en",)}
    warn_unsaved_form = True
    fieldsets = [
        (
            _("General"),
            {
                "classes": ["tab"],
                "fields": ["slug", "is_active", "is_featured", "cover_image", "hero_image"],
            },
        ),
        (_("Arabic"), {"classes": ["tab"], "fields": ["name_ar", "descriptor_ar", "story_ar"]}),
        (_("English"), {"classes": ["tab"], "fields": ["name_en", "descriptor_en", "story_en"]}),
        (
            _("SEO"),
            {
                "classes": ["tab"],
                "fields": [
                    "seo_title_ar",
                    "seo_description_ar",
                    "seo_title_en",
                    "seo_description_en",
                ],
            },
        ),
    ]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(n_products=Count("products"))

    @display(description="")
    def cover(self, obj):
        return thumb(obj.cover_image.url) if obj.cover_image else "—"

    @display(description=_("pieces"))
    def piece_count_display(self, obj):
        return obj.piece_count or "—"

    @display(description=_("products"), ordering="n_products")
    def products_count(self, obj):
        return obj.n_products


# --------------------------------------------------------------------------- types & finishes


@admin.register(ProductType)
class ProductTypeAdmin(ModelAdmin):
    list_display = ["name", "slug"]
    ordering_field = "order"
    hide_ordering_field = True
    search_fields = ["name_ar", "name_en", "slug"]
    prepopulated_fields = {"slug": ("name_en",)}
    fields = ["slug", "name_ar", "name_en"]


@admin.register(Finish)
class FinishAdmin(ModelAdmin):
    list_display = ["swatch", "name", "slug", "swatch_hex"]
    list_display_links = ["swatch", "name"]
    ordering_field = "order"
    hide_ordering_field = True
    search_fields = ["name_ar", "name_en", "slug"]
    prepopulated_fields = {"slug": ("name_en",)}
    fields = ["slug", "name_ar", "name_en", "swatch_hex", "swatch_image"]

    @display(description="")
    def swatch(self, obj):
        return format_html(
            '<span style="display:inline-block;width:22px;height:22px;border-radius:999px;'
            'background:{};border:1px solid rgba(0,0,0,.15)"></span>',
            obj.swatch_hex,
        )


# --------------------------------------------------------------------------- products


class ProductImageInline(TabularInline):
    model = ProductImage
    tab = True
    verbose_name_plural = _("Images")
    extra = 0
    ordering_field = "order"
    hide_ordering_field = True
    fields = ["preview", "image", "image_url", "finish", "alt_ar", "alt_en", "is_primary", "order"]
    readonly_fields = ["preview"]

    @display(description=_("preview"))
    def preview(self, obj):
        url = obj.get_url() if obj else None
        return thumb(url, 72) if url else "—"

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "finish":
            kwargs["queryset"] = Finish.objects.all()
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


class SetImageInline(ProductImageInline):
    """Same images, titled for sets: their order is the order customers see them in."""

    verbose_name_plural = _("Finishes & images")


class ProductHotspotInline(TabularInline):
    """Tappable points on the 3D model. Positions come from the preview in the 3D model box."""

    model = ProductHotspot
    tab = True
    verbose_name_plural = _("3D hotspots")
    extra = 0
    ordering_field = "order"
    hide_ordering_field = True
    fields = ["kind", "title_ar", "title_en", "text_ar", "text_en", "position", "normal", "order"]


MODEL_VIEWER_JS = "https://cdn.jsdelivr.net/npm/@google/model-viewer@3.5.0/dist/model-viewer.min.js"

# Click on the preview → the exact point and surface direction, ready for a hotspot row.
MODEL_PREVIEW_SCRIPT = """
<script type="module" src="{src}"></script>
<script>
(() => {{
  const mv = document.getElementById('kent-model-preview');
  const out = document.getElementById('kent-model-point');
  const fill = document.getElementById('kent-model-fill');
  let last = null;
  const v = (p) => [p.x, p.y, p.z].map((n) => Number(n.toFixed(3))).join(' ');
  mv.addEventListener('click', (e) => {{
    const hit = mv.positionAndNormalFromPoint && mv.positionAndNormalFromPoint(e.clientX, e.clientY);
    if (!hit) {{ out.textContent = '{miss}'; fill.hidden = true; return; }}
    last = {{ position: v(hit.position), normal: v(hit.normal) }};
    out.textContent = '{pos}: ' + last.position + '   ·   {nor}: ' + last.normal;
    fill.hidden = false;
  }});
  fill.addEventListener('click', () => {{
    if (!last) return;
    const row = [...document.querySelectorAll('input[name^="hotspots-"][name$="-position"]')]
      .find((i) => !i.value && !i.name.includes('__prefix__'));
    if (!row) {{ out.textContent = '{norow}'; return; }}
    row.value = last.position;
    const normal = document.querySelector('input[name="' + row.name.replace(/position$/, 'normal') + '"]');
    if (normal) normal.value = last.normal;
    row.scrollIntoView({{ block: 'center' }});
    row.focus();
  }});
}})();
</script>
"""


class Model3DAdminMixin:
    """The 3D model box (upload + live preview) and the hotspots tab, shared by sets and pieces."""

    MODEL_FIELDSET = (
        _("3D model"),
        {
            "fields": ["model_3d", "model_material", "model_preview"],
            "description": _(
                "Upload a .glb model to show this product in the 3D viewer on the site, with AR on "
                "phones. Hotspots: add rows in the “3D hotspots” tab, click the model below to get "
                "a point, then press “Put in the first empty hotspot”."
            ),
        },
    )

    def get_readonly_fields(self, request, obj=None):
        return [*super().get_readonly_fields(request, obj), "model_preview"]

    def get_fieldsets(self, request, obj=None):
        fieldsets = list(super().get_fieldsets(request, obj))
        return [*fieldsets[:-2], self.MODEL_FIELDSET, *fieldsets[-2:]]

    @display(description=_("3D preview"))
    def model_preview(self, obj):
        if not obj or not obj.model_3d:
            return _("Upload a model and save to see it here.")
        viewer = format_html(
            '<model-viewer id="kent-model-preview" src="{}" camera-controls shadow-intensity="1" '
            'environment-image="neutral" style="width:100%;max-width:560px;height:360px;'
            'background:#f4ecdd;border-radius:10px;cursor:crosshair"></model-viewer>'
            '<p id="kent-model-point" class="kent-hint" style="margin-top:8px;direction:ltr">{}</p>'
            '<button type="button" id="kent-model-fill" class="kent-btn" hidden '
            'style="margin-top:6px;padding:6px 12px;border:1px solid #cdbfae;border-radius:8px">'
            "{}</button>",
            obj.model_3d.url,
            _("Click the model to read a point."),
            _("Put in the first empty hotspot"),
        )
        # Text goes into JavaScript strings: escapejs, not HTML escaping.
        script = mark_safe(  # noqa: S308 — fixed template, every value passed through escapejs
            MODEL_PREVIEW_SCRIPT.format(
                src=MODEL_VIEWER_JS,
                miss=escapejs(_("That click missed the model.")),
                pos=escapejs(_("position")),
                nor=escapejs(_("direction")),
                norow=escapejs(_("Add an empty row in the “3D hotspots” tab first.")),
            )
        )
        return format_html("{}{}", viewer, script)


class SetComponentInline(TabularInline):
    """The pieces a set is made of (design: set components)."""

    model = SetComponent
    fk_name = "set"
    tab = True
    verbose_name_plural = _("Set components")
    extra = 0
    ordering_field = "order"
    hide_ordering_field = True
    autocomplete_fields = ["piece"]
    fields = ["piece_preview", "piece", "finish", "quantity", "unit_price", "measurements", "order"]
    readonly_fields = ["piece_preview", "unit_price", "measurements"]

    @display(description=_("Photo"))
    def piece_preview(self, obj):
        if not obj or not obj.piece_id:
            return "—"
        url = primary_image_url(obj.piece)
        edit = reverse("admin:catalog_piece_change", args=[obj.piece_id])
        return format_html(
            '<span class="kent-piece-cell">{}<a href="{}">{}</a></span>',
            wide_thumb(url, 72, 44) if url else "",
            edit,
            _("Edit piece"),
        )

    @display(description=_("unit price"))
    def unit_price(self, obj):
        return price_text(obj.piece) if obj and obj.piece_id else "—"

    @display(description=_("measurements"))
    def measurements(self, obj):
        if not obj or not obj.piece_id:
            return "—"
        return obj.piece.measurements_text() or obj.piece.dimensions or "—"


class ProductAdminForm(forms.ModelForm):
    # The admins supply the model and their explicit fieldsets through get_form().

    def clean(self):
        cleaned = super().clean()
        finishes = cleaned.get("finishes")
        default = cleaned.get("default_finish")
        if default is not None and finishes is not None and default not in finishes:
            self.add_error(
                "default_finish", _("The default finish must be one of the product's finishes.")
            )
        return cleaned


class CopyReviewFilter(admin.SimpleListFilter):
    title = _("copy review")
    parameter_name = "copy_review"

    def lookups(self, request, model_admin):
        return [("yes", _("Needs copy review")), ("no", _("Reviewed"))]

    def queryset(self, request, queryset):
        if self.value() == "yes":
            return queryset.filter(internal_notes__contains=COPY_REVIEW)
        if self.value() == "no":
            return queryset.exclude(internal_notes__contains=COPY_REVIEW)
        return queryset


class MissingInfoFilter(admin.SimpleListFilter):
    """Linked from the overview's to-do list."""

    title = _("missing")
    parameter_name = "missing"

    def lookups(self, request, model_admin):
        return [
            ("images", _("Photos")),
            ("measurements", _("Measurements")),
            ("english", _("English translation")),
        ]

    def queryset(self, request, queryset):
        if self.value() in MISSING:
            return queryset.filter(MISSING[self.value()]).distinct()
        return queryset


class PublishStatusFilter(DropdownFilter):
    title = _("publish status")
    parameter_name = "status"

    def lookups(self, request, model_admin):
        return [("published", _("Published")), ("draft", _("Draft"))]

    def queryset(self, request, queryset):
        if self.value() == "published":
            return queryset.filter(is_active=True)
        if self.value() == "draft":
            return queryset.filter(is_active=False)
        return queryset


def price_text(product):
    if product.price_egp is None:
        return _("Price on request")
    amount = f"{number_format(product.price_egp, 0, force_grouping=True)} {_('EGP')}"
    return amount if product.show_price else f"{amount} ({_('hidden')})"


TRANSLATION_FIELDS = [
    "short_description_en",
    "description_ar",
    "description_en",
    "materials_ar",
    "materials_en",
    "dimensions_ar",
    "dimensions_en",
    "care_ar",
    "care_en",
]
SEO_FIELDS = [
    "slug",
    "seo_title_ar",
    "seo_description_ar",
    "seo_title_en",
    "seo_description_en",
]


LOW_STOCK = 3


def stock_badge_html(obj):
    if not obj.track_stock:
        return format_html(
            '<span class="kent-badge kent-badge-muted">{}</span>', _("Made to order")
        )
    if obj.stock_quantity <= 0:
        return format_html('<span class="kent-badge kent-badge-out">{}</span>', _("Out of stock"))
    tone = "low" if obj.stock_quantity <= LOW_STOCK else "new"
    return format_html(
        '<span class="kent-badge kent-badge-{}">{} <span class="kent-mono">{}</span></span>',
        tone,
        _("In stock"),
        obj.stock_quantity,
    )


class StockFilter(admin.SimpleListFilter):
    title = _("stock")
    parameter_name = "stock"

    def lookups(self, request, model_admin):
        return [
            ("in", _("In stock")),
            ("low", _("Needs restocking (%(n)s or fewer)") % {"n": LOW_STOCK}),
            ("out", _("Out of stock")),
            ("untracked", _("Made to order")),
        ]

    def queryset(self, request, queryset):
        tracked = queryset.filter(track_stock=True)
        return {
            "in": tracked.filter(stock_quantity__gt=0),
            "low": tracked.filter(stock_quantity__lte=LOW_STOCK),
            "out": tracked.filter(stock_quantity=0),
            "untracked": queryset.filter(track_stock=False),
        }.get(self.value(), queryset)


class KindFilter(admin.SimpleListFilter):
    title = _("type")
    parameter_name = "kind"

    def lookups(self, request, model_admin):
        return [("sets", _("Sets")), ("pieces", _("Pieces"))]

    def queryset(self, request, queryset):
        if self.value() == "sets":
            return queryset.filter(is_full_set=True)
        if self.value() == "pieces":
            return queryset.filter(is_full_set=False)
        return queryset


class BaseProductAdmin(ModelAdmin):
    """Shared by every product admin: form rules, list columns, “save as draft”, preview."""

    form = ProductAdminForm
    search_fields = ["name_ar", "name_en", "slug", "code"]
    autocomplete_fields = ["related_products"]
    prepopulated_fields = {"slug": ("name_en",)}
    warn_unsaved_form = True
    list_per_page = 50
    actions_submit_line = ["save_as_draft"]
    actions_row = ["toggle_publish", "open_on_site"]

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("collection", "product_type")
            .prefetch_related("images", "components")
        )

    def formfield_for_manytomany(self, db_field, request, **kwargs):
        if db_field.name == "finishes":
            kwargs["widget"] = UnfoldAdminCheckboxSelectMultipleWidget
        return super().formfield_for_manytomany(db_field, request, **kwargs)

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        field = super().formfield_for_dbfield(db_field, request, **kwargs)
        # The translation section is nine text boxes: three lines each keeps it compact
        # (they still grow by dragging the corner when a text is long).
        if field is not None and db_field.name in TRANSLATION_FIELDS:
            field.widget.attrs["rows"] = 3
            if db_field.name.endswith("_en"):
                field.widget.attrs["dir"] = "ltr"
        return field

    def view_on_site(self, obj):
        return site_url(obj)

    # ---- list columns

    @display(description="")
    def primary_image(self, obj):
        url = primary_image_url(obj)
        return wide_thumb(url) if url else "—"

    @display(description=_("name"), ordering="name")
    def name_display(self, obj):
        star = format_html('<span class="kent-star" title="{}">★</span> ', _("featured"))
        return format_html(
            '<strong class="kent-name">{}{}</strong>', star if obj.is_featured else "", obj.name
        )

    @display(description=_("collection"), ordering="collection__order")
    def collection_display(self, obj):
        # Carry the full set identity on the cell so the grouped view can read
        # it (id, Arabic + English names, cover thumb, and an "open the set"
        # link) without a second round-trip. The visible text stays the same.
        c = obj.collection
        cover = c.cover_image.url if c.cover_image else ""
        url = reverse("admin:catalog_collection_change", args=[c.pk])
        return format_html(
            '<span class="kent-row-collection" data-collection-id="{}" '
            'data-collection-name-ar="{}" data-collection-name-en="{}" '
            'data-collection-cover="{}" data-collection-url="{}">{}</span>',
            c.pk,
            c.name_ar or "",
            c.name_en or "",
            cover,
            url,
            c.name_en or c.name,
        )

    @display(description=_("price"), ordering="price_egp")
    def price_display(self, obj):
        return price_text(obj)

    @display(description=_("stock"), ordering="stock_quantity")
    def stock_badge(self, obj):
        return stock_badge_html(obj)

    @display(
        description=_("visibility"),
        ordering="is_active",
        label={_("Published"): "success", _("Draft"): "warning"},
    )
    def status_badge(self, obj):
        return _("Published") if obj.is_active else _("Draft")

    @display(description=_("action"))
    def edit_button(self, obj):
        url = reverse(
            f"admin:{obj._meta.app_label}_{self.model._meta.model_name}_change", args=[obj.pk]
        )
        return format_html(
            '<a class="kent-edit-btn" href="{}"><span class="material-symbols-outlined">edit'
            "</span>{}</a>",
            url,
            _("Edit"),
        )

    @display(description=_("copy"), label={_("Review"): "warning"})
    def review_badge(self, obj):
        return _("Review") if COPY_REVIEW in (obj.internal_notes or "") else ""

    # ---- actions

    @action(description=_("Save as draft"), permissions=["change"])
    def save_as_draft(self, request, obj):
        if obj.is_active:
            obj.is_active = False
            obj.save(update_fields=["is_active", "updated_at"])
        messages.info(request, _("Saved as a draft: it is hidden from the site."))

    @action(description=_("Publish / hide"), permissions=["change"], icon="visibility")
    def toggle_publish(self, request, object_id):
        obj = self.get_object(request, object_id)
        if obj is not None:
            obj.is_active = not obj.is_active
            obj.save(update_fields=["is_active", "updated_at"])
            messages.success(
                request,
                (
                    _("“%(name)s” is now published.") % {"name": obj.name}
                    if obj.is_active
                    else _("“%(name)s” is now a draft.") % {"name": obj.name}
                ),
            )
        return redirect(self._changelist_url())

    @action(description=_("View on site"), icon="open_in_new")
    def open_on_site(self, request, object_id):
        obj = self.get_object(request, object_id)
        return redirect(site_url(obj) if obj else self._changelist_url())

    def _changelist_url(self):
        opts = self.model._meta
        return reverse(f"admin:{opts.app_label}_{opts.model_name}_changelist")


@admin.register(Product)
class ProductAdmin(BaseProductAdmin):
    """Every product in one list. The sidebar opens Sets and Pieces; this list stays for links,
    search and autocomplete."""

    inlines = [ProductImageInline]
    list_display = [
        "primary_image",
        "name",
        "collection",
        "product_type",
        "price_egp",
        "show_price",
        "is_purchasable",
        "is_active",
        "is_featured",
        "review_badge",
    ]
    list_display_links = ["primary_image", "name"]
    list_editable = ["show_price", "is_purchasable", "is_active"]  # spec §10.1
    list_filter = [
        "collection",
        "product_type",
        "finishes",
        "is_active",
        "is_featured",
        "show_price",
        "is_purchasable",
        "is_personalizable",
        "is_full_set",
        CopyReviewFilter,
    ]
    actions_row = []
    fieldsets = [
        (
            _("General"),
            {
                "classes": ["tab"],
                "fields": [
                    "slug",
                    ("collection", "product_type"),
                    "finishes",
                    "default_finish",
                    ("is_full_set", "piece_count"),
                    "related_products",
                    ("is_active", "is_featured", "order"),
                    "internal_notes",
                ],
            },
        ),
        (
            _("Arabic"),
            {
                "classes": ["tab"],
                "fields": [
                    "name_ar",
                    "subtitle_ar",
                    "short_description_ar",
                    "description_ar",
                    "materials_ar",
                    "dimensions_ar",
                    "care_ar",
                ],
            },
        ),
        (
            _("English"),
            {
                "classes": ["tab"],
                "fields": [
                    "name_en",
                    "subtitle_en",
                    "short_description_en",
                    "description_en",
                    "materials_en",
                    "dimensions_en",
                    "care_en",
                ],
            },
        ),
        (
            _("Pricing & Toggles"),
            {
                "classes": ["tab"],
                "fields": ["price_egp", "show_price", "is_purchasable", "is_personalizable"],
            },
        ),
        (
            _("SEO"),
            {
                "classes": ["tab"],
                "fields": [
                    "seo_title_ar",
                    "seo_description_ar",
                    "seo_title_en",
                    "seo_description_en",
                ],
            },
        ),
    ]

    def get_model_perms(self, request):
        # Kept registered (autocomplete, old links) but out of the app index.
        return {}


LIST_FILTERS = [
    ("collection", RelatedDropdownFilter),
    ("finishes", RelatedDropdownFilter),
    PublishStatusFilter,
]
LIST_FILTER_OPTIONS = {
    "collection": {"horizontal": True},
    "finishes": {"horizontal": True},
    "status": {"horizontal": True},
}


@admin.register(DeskSet)
class DeskSetAdmin(Model3DAdminMixin, BaseProductAdmin):
    """Sets management (design 21): drag rows to order the sets on the site."""

    kent_head_title = _("Sets with pieces")
    kent_head_subtitle = _("All desk sets and their component pieces.")
    kent_head_count_label = _("set(s)")
    kent_head_add_url = "admin:catalog_deskset_add"
    kent_head_add_label = _("Add a set")

    inlines = [SetComponentInline, SetImageInline, ProductHotspotInline]
    list_display = [
        "primary_image",
        "name_display",
        "collection_display",
        "pieces_display",
        "price_display",
        "stock_badge",
        "status_badge",
        "edit_button",
        "components_embed",
    ]
    list_display_links = ["primary_image"]
    list_filter = LIST_FILTERS
    list_filter_options = LIST_FILTER_OPTIONS
    list_filter_sheet = False
    ordering_field = "order"
    hide_ordering_field = True
    readonly_fields = ["set_summary"]
    fieldsets = [
        (
            _("Basic data"),
            {
                "fields": [
                    ("name_ar", "name_en"),
                    ("collection", "code"),
                    ("subtitle_ar", "subtitle_en"),
                    ("card_title", "card_image"),
                    "short_description_ar",
                ]
            },
        ),
        (_("Set summary"), {"fields": ["set_summary"]}),
        (
            _("Price & visibility"),
            {
                "fields": [
                    "price_egp",
                    ("show_price", "is_purchasable"),
                    ("track_stock", "stock_quantity"),
                    ("is_active", "is_featured", "is_personalizable"),
                    "piece_count",
                ]
            },
        ),
        (_("Finishes"), {"fields": ["finishes", "default_finish"]}),
        (_("Translation"), {"classes": ["collapse"], "fields": TRANSLATION_FIELDS}),
        (
            _("Search engines"),
            {
                "classes": ["collapse"],
                "fields": [*SEO_FIELDS, "related_products", "internal_notes"],
            },
        ),
    ]

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .filter(is_full_set=True)
            # Clear the base admin's plain "images"/"components" prefetch first, so
            # the custom Prefetch below is the only "components" lookup — otherwise
            # Django raises "'components' lookup was already seen with a different
            # queryset."
            .prefetch_related(None)
            .prefetch_related(
                "images",
                Prefetch(
                    "components",
                    queryset=SetComponent.objects.select_related(
                        "piece", "piece__product_type"
                    )
                    .prefetch_related("piece__images")
                    .order_by("order", "id"),
                ),
            )
        )

    def get_changeform_initial_data(self, request):
        initial = super().get_changeform_initial_data(request)
        initial.setdefault("product_type", ProductType.objects.filter(slug="full-sets").first())
        return initial

    def get_fieldsets(self, request, obj=None):
        fieldsets = super().get_fieldsets(request, obj)
        if obj is None:
            # A new set needs its type; existing ones keep theirs.
            first = fieldsets[0]
            fields = [*first[1]["fields"], "product_type"]
            fieldsets = [(first[0], {**first[1], "fields": fields}), *fieldsets[1:]]
        return fieldsets

    def save_model(self, request, obj, form, change):
        obj.is_full_set = True
        if not obj.product_type_id:
            obj.product_type = ProductType.objects.filter(slug="full-sets").first()
        super().save_model(request, obj, form, change)

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        # The design counts a set's pieces from its components' quantities.
        obj = form.instance
        total = sum(c.quantity for c in obj.components.all())
        if total and obj.piece_count != total:
            obj.piece_count = total
            obj.save(update_fields=["piece_count", "updated_at"])

    @display(description=_("pieces"))
    def pieces_display(self, obj):
        return obj.piece_count or obj.component_piece_total or "—"

    @display(description=_("Set summary"))
    def set_summary(self, obj):
        if not obj or not obj.pk:
            return _("Save the set to see its summary.")
        url = primary_image_url(obj)
        rows = [
            (_("Total pieces"), obj.component_piece_total or obj.piece_count or "—"),
            (_("Collection"), obj.collection.name_en or obj.collection.name),
            (_("Finish"), obj.default_finish.name if obj.default_finish else "—"),
            (_("Set price"), price_text(obj)),
            (_("stock"), stock_badge_html(obj)),
        ]
        return format_html(
            '<div class="kent-summary">{}<dl>{}</dl></div>',
            wide_thumb(url, 280, 160) if url else "",
            format_html_join("", "<div><dt>{}</dt><dd>{}</dd></div>", rows),
        )

    @display(description="")
    def components_embed(self, obj):
        """Hidden: embed set + component pieces as JSON for the JS card view."""
        img = primary_image_url(obj) or ""
        edit_url = reverse("admin:catalog_deskset_change", args=[obj.pk])
        total = sum(c.quantity for c in obj.components.all())
        data = {
            "id": obj.pk,
            "nameAr": obj.name_ar or str(obj.name),
            "nameEn": obj.name_en or "",
            "img": img,
            "count": total or obj.piece_count or 0,
            "price": str(price_text(obj)),
            "trackStock": obj.track_stock,
            "stock": obj.stock_quantity,
            "active": obj.is_active,
            "editUrl": edit_url,
            "collection": str(obj.collection.name) if obj.collection else "",
            "pieces": [
                {
                    "name": str(c.piece.name),
                    "img": primary_image_url(c.piece) or "",
                    "type": str(c.piece.product_type.name) if c.piece.product_type else "",
                    "price": str(price_text(c.piece)),
                    "qty": c.quantity,
                    "trackStock": c.piece.track_stock,
                    "stock": c.piece.stock_quantity,
                    "active": c.piece.is_active,
                    "edit": reverse("admin:catalog_piece_change", args=[c.piece_id]),
                }
                for c in obj.components.all()
            ],
        }
        return format_html(
            '<span class="kent-set-pieces-data" style="display:none" data-set="{}"></span>',
            json.dumps(data, ensure_ascii=False),
        )


@admin.register(Piece)
class PieceAdmin(Model3DAdminMixin, BaseProductAdmin):
    """Single pieces (design 22)."""

    kent_head_title = _("Pieces")
    kent_head_subtitle = _("Every collection and its pieces in one place.")
    kent_head_count_label = _("piece(s)")
    kent_head_add_url = "admin:catalog_piece_add"
    kent_head_add_label = _("Add a piece")
    list_before_template = "admin/kent/page_head.html"
    ordering = ["collection__order", "collection__id", "order", "id"]

    inlines = [ProductImageInline, ProductHotspotInline]
    list_display = [
        "primary_image",
        "name_display",
        "collection_display",
        "product_type",
        "code",
        "price_display",
        "stock_badge",
        "status_badge",
        "edit_button",
    ]
    list_display_links = ["primary_image"]
    list_filter = [
        *LIST_FILTERS,
        ("product_type", RelatedDropdownFilter),
        StockFilter,
        CopyReviewFilter,
        MissingInfoFilter,
    ]
    list_filter_options = {**LIST_FILTER_OPTIONS, "product_type": {"horizontal": True}}
    list_filter_sheet = False
    readonly_fields = ["used_in_sets_display"]
    fieldsets = [
        (
            _("Basic data"),
            {
                "fields": [
                    ("name_ar", "name_en"),
                    ("product_type", "code"),
                    "collection",
                    "short_description_ar",
                ]
            },
        ),
        (
            _("Measurements"),
            {
                "fields": [("shape", "length_cm", "width_cm"), ("diameter_cm", "height_cm")],
                "description": _("Measurements of the piece itself."),
            },
        ),
        (
            _("Price & controls"),
            {
                "fields": [
                    "price_egp",
                    ("show_price", "is_purchasable", "is_personalizable"),
                    ("track_stock", "stock_quantity"),
                ]
            },
        ),
        (_("Used in sets"), {"fields": ["used_in_sets_display"]}),
        (_("Finish"), {"fields": ["finishes", "default_finish"]}),
        (
            _("Visibility"),
            {"fields": [("is_active", "is_featured"), "related_products", "internal_notes"]},
        ),
        (_("Translation"), {"classes": ["collapse"], "fields": TRANSLATION_FIELDS}),
        (_("Search engines"), {"classes": ["collapse"], "fields": SEO_FIELDS}),
    ]

    def get_queryset(self, request):
        return super().get_queryset(request).filter(is_full_set=False)

    def save_model(self, request, obj, form, change):
        obj.is_full_set = False
        super().save_model(request, obj, form, change)

    @display(description=_("Used in sets"))
    def used_in_sets_display(self, obj):
        if not obj or not obj.pk:
            return "—"
        sets = (
            Product.objects.filter(components__piece=obj)
            .distinct()
            .prefetch_related("images")
            .order_by("order")
        )
        if not sets:
            return _("Not part of any set yet.")
        rows = []
        for s in sets:
            url = primary_image_url(s)
            rows.append(
                (
                    wide_thumb(url, 72, 44) if url else "",
                    s.name,
                    reverse("admin:catalog_deskset_change", args=[s.pk]),
                )
            )
        return format_html(
            '<ul class="kent-used-in">{}</ul><p class="kent-hint">{}</p>',
            format_html_join(
                "", '<li>{}<a href="{}">{}</a></li>', ((r[0], r[2], r[1]) for r in rows)
            ),
            _("Changes to this piece apply to the sets that use it."),
        )


@admin.register(PriceStock)
class PriceStockAdmin(BaseProductAdmin):
    """Prices & stock: every set and piece in one table, edited in place."""

    list_display = [
        "primary_image",
        "name_display",
        "kind_display",
        "collection_display",
        "price_egp",
        "show_price",
        "is_purchasable",
        "track_stock",
        "stock_quantity",
        "stock_badge",
        "edit_button",
    ]
    list_editable = ["price_egp", "show_price", "is_purchasable", "track_stock", "stock_quantity"]
    list_display_links = None
    list_filter = [KindFilter, StockFilter, ("collection", RelatedDropdownFilter)]
    list_filter_options = {"collection": {"horizontal": True}}
    list_filter_sheet = False
    actions_row = []
    actions_submit_line = []
    ordering = ["-is_full_set", "order", "id"]
    list_per_page = 100

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def change_view(self, request, object_id, form_url="", extra_context=None):
        # The full form lives in Sets / Pieces.
        obj = self.get_object(request, object_id)
        if obj is None:
            return redirect(self._changelist_url())
        return redirect(_product_change_url(obj))

    @display(description=_("type"), ordering="is_full_set")
    def kind_display(self, obj):
        return _("Set") if obj.is_full_set else _("Piece")

    @display(description=_("action"))
    def edit_button(self, obj):
        return format_html(
            '<a class="kent-edit-btn" href="{}"><span class="material-symbols-outlined">edit'
            "</span>{}</a>",
            _product_change_url(obj),
            _("Edit"),
        )


def _product_change_url(obj):
    name = "deskset" if obj.is_full_set else "piece"
    return reverse(f"admin:catalog_{name}_change", args=[obj.pk])
