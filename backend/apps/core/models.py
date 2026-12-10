from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.utils.translation import gettext_lazy as _
from solo.models import SingletonModel

from .imaging import add_renditions


class TimeStampedModel(models.Model):
    """Every model gets created_at / updated_at (spec §10)."""

    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        abstract = True


whatsapp_validator = RegexValidator(
    r"^\d{8,15}$", _("International format, digits only, no + (e.g. 201001234567).")
)


class SiteSettings(TimeStampedModel, SingletonModel):
    """All non-secret §1 placeholders, edited in one place. Secrets stay in .env."""

    company_name = models.CharField(_("company legal name"), max_length=200)
    founded_year = models.CharField(
        _("founded year"), max_length=10, blank=True, help_text=_("e.g. 1998")
    )
    phone = models.CharField(_("main phone"), max_length=40, blank=True)
    whatsapp = models.CharField(
        _("WhatsApp number"),
        max_length=20,
        blank=True,
        validators=[whatsapp_validator],
        help_text=_("International format, digits only, no + (e.g. 201001234567)."),
    )
    sales_email = models.EmailField(
        _("sales email"), blank=True, help_text=_("Receives lead and order notifications.")
    )
    public_email = models.EmailField(_("public contact email"), blank=True)
    address = models.TextField(_("address"), blank=True)
    map_embed_url = models.URLField(_("Google Maps embed URL"), max_length=1000, blank=True)
    hours = models.CharField(_("working hours"), max_length=200, blank=True)
    facebook_url = models.URLField(_("Facebook URL"), blank=True)
    instagram_url = models.URLField(_("Instagram URL"), blank=True)
    linkedin_url = models.URLField(_("LinkedIn URL"), blank=True)
    free_shipping_threshold = models.DecimalField(
        _("free-shipping threshold (EGP)"),
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text=_("0 disables free shipping."),
    )
    personalization_fee_egp = models.DecimalField(
        _("name engraving fee (EGP)"),
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0"))],
        help_text=_(
            "Added to a personalizable piece bought online with a name. "
            "Empty = personalization by quote request only."
        ),
    )
    # Customer cancellation (order page): free within the window, then a share of the total is
    # kept from paid online orders. No cancelling once an order has shipped.
    cancel_free_hours = models.PositiveSmallIntegerField(
        _("free cancellation window (hours)"),
        default=48,
        validators=[MaxValueValidator(720)],
        help_text=_("The customer can cancel within these hours of ordering for a full refund."),
    )
    cancel_fee_percent = models.DecimalField(
        _("cancellation fee after the window (%)"),
        max_digits=5,
        decimal_places=2,
        default=Decimal("10"),
        validators=[MinValueValidator(Decimal("0")), MaxValueValidator(Decimal("100"))],
        help_text=_(
            "Kept from a paid online order cancelled after the free window. "
            "Cash on delivery orders are never charged."
        ),
    )
    default_og_image = models.ImageField(
        _("default social share image"),
        upload_to="site/",
        blank=True,
        help_text=_("1200×630. Used when a page has no image of its own."),
    )

    class Meta:
        verbose_name = _("Site settings")
        verbose_name_plural = _("Site settings")

    def __str__(self):
        return str(_("Site settings"))


class HomePage(TimeStampedModel, SingletonModel):
    """What the home page shows (approved home design): heading, set grid, corporate banner.

    The order of the sets is the drag order in Catalog → Sets.
    """

    # Texts left empty show the design's wording.
    title = models.CharField(_("title"), max_length=120, blank=True)
    subtitle = models.CharField(_("subtitle"), max_length=240, blank=True)
    show_filters = models.BooleanField(
        _("show search and filters"),
        default=True,
        help_text=_("Search, collections, finish, sort."),
    )
    sets_per_page = models.PositiveSmallIntegerField(
        _("sets before “Load more”"),
        default=6,
        validators=[MinValueValidator(1), MaxValueValidator(48)],
    )
    show_corporate = models.BooleanField(_("show the corporate banner"), default=True)
    corporate_title = models.CharField(_("banner title"), max_length=120, blank=True)
    corporate_button = models.CharField(_("banner button"), max_length=40, blank=True)
    corporate_image = models.ImageField(
        _("banner photo"),
        upload_to="site/",
        blank=True,
        help_text=_("Optional background. Empty = the olive backdrop of the design."),
    )

    class Meta:
        verbose_name = _("Home page")
        verbose_name_plural = _("Home page")

    def __str__(self):
        return str(_("Home page"))


VIDEO_MAX_MB = 60


def validate_video(file):
    """Only MP4 / WebM videos the browser can play, under VIDEO_MAX_MB."""
    from django.core.exceptions import ValidationError
    from django.core.validators import FileExtensionValidator

    FileExtensionValidator(["mp4", "webm"])(file)
    if file.size > VIDEO_MAX_MB * 1024 * 1024:
        raise ValidationError(_("The video is larger than %(mb)s MB.") % {"mb": VIDEO_MAX_MB})
    position = file.tell() if hasattr(file, "tell") else 0
    file.seek(0)
    head = file.read(12)
    file.seek(position)
    # MP4: "ftyp" box at byte 4. WebM: EBML magic 1A 45 DF A3.
    if head[4:8] != b"ftyp" and head[:4] != b"\x1a\x45\xdf\xa3":
        raise ValidationError(_("This file is not an MP4 or WebM video."))


class HomeSection(TimeStampedModel):
    """Structured home editor; empty copy uses the approved bilingual defaults."""

    KEYS = [
        (key, label)
        for key, label in [
            ("navigation", _("Navigation")),
            ("hero", _("Hero")),
            ("services", _("Services")),
            ("promos", _("Promotions")),
            ("sets", _("Featured sets")),
            ("story", _("About Kent")),
            ("signature", _("Personalization")),
            ("categories", _("Product categories")),
            ("pieces", _("Featured pieces")),
            ("catalogue", _("Catalogue")),
            ("materials", _("Materials")),
            ("contact", _("Contact & FAQ")),
            ("footer", _("Footer")),
        ]
    ]
    key = models.CharField(_("Section"), max_length=24, choices=KEYS, unique=True)
    is_visible = models.BooleanField(_("Visible"), default=True)
    order = models.PositiveIntegerField(_("Order"), default=0)
    title = models.CharField(_("Title"), max_length=200, blank=True)
    subtitle = models.TextField(_("Description"), blank=True)
    eyebrow = models.CharField(_("Small heading"), max_length=120, blank=True)
    image = models.ImageField(_("Image"), upload_to="home/", blank=True)
    video = models.FileField(
        _("Background video"),
        upload_to="home/videos/",
        blank=True,
        validators=[validate_video],
        help_text=_(
            "Hero only. Replaces the photo with a muted looping video (MP4 or WebM). "
            "The image above is shown while the video loads."
        ),
    )
    button_text = models.CharField(_("Button text"), max_length=80, blank=True)
    button_url = models.CharField(_("Button link"), max_length=300, blank=True)
    secondary_text = models.CharField(_("Second button text"), max_length=80, blank=True)
    secondary_url = models.CharField(_("Second button link"), max_length=300, blank=True)
    products = models.ManyToManyField(
        "catalog.Product", blank=True, verbose_name=_("Selected products")
    )

    class Meta:
        ordering = ["order", "id"]
        verbose_name = _("Home section")
        verbose_name_plural = _("Home sections")

    def __str__(self):
        return self.get_key_display()

    def clean(self):
        super().clean()
        validate_home_link(self.button_url)
        validate_home_link(self.secondary_url)


def validate_home_link(value):
    """Only site-relative routes, anchors and HTTPS links; never executable schemes."""
    from django.core.exceptions import ValidationError
    from django.core.validators import URLValidator

    if not value:
        return
    if value.startswith("/") and not value.startswith("//") and "\\" not in value:
        return
    if value.startswith("#"):
        return
    try:
        URLValidator(schemes=["https"])(value)
    except ValidationError:
        raise ValidationError(
            _("Use a site path beginning with /, an anchor #, or an https:// URL.")
        ) from None


class HomeSectionItem(TimeStampedModel):
    section = models.ForeignKey(HomeSection, on_delete=models.CASCADE, related_name="items")
    title = models.CharField(_("Title / question"), max_length=200, blank=True)
    body = models.TextField(_("Description / answer"), blank=True)
    image = models.ImageField(_("Image"), upload_to="home/", blank=True)
    video = models.FileField(
        _("Video"),
        upload_to="home/videos/",
        blank=True,
        validators=[validate_video],
        help_text=_(
            "Hero slides only. MP4 or WebM, up to %(mb)s MB, played muted on a loop. "
            "The image is shown while the video loads."
        )
        % {"mb": VIDEO_MAX_MB},
    )
    url = models.CharField(_("Link"), max_length=300, blank=True)
    group = models.CharField(
        _("Footer column"),
        max_length=16,
        default="main",
        choices=[
            ("main", _("Main links")),
            ("services", _("Services")),
            ("contact", _("Contact")),
            ("legal", _("Legal links")),
        ],
        help_text=_("Used for footer items only."),
    )
    is_visible = models.BooleanField(_("Visible"), default=True)
    order = models.PositiveIntegerField(_("Order"), default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = _("Section item")
        verbose_name_plural = _("Section items")

    def __str__(self):
        return self.title or str(self.section)

    def clean(self):
        super().clean()
        validate_home_link(self.url)


class TrustStat(TimeStampedModel):
    """Home trust section numerals (spec §9.1 · 6). Generic stats, no logos."""

    value = models.CharField(_("value"), max_length=20, help_text=_('e.g. "+500"'))
    label = models.CharField(_("label"), max_length=120)
    order = models.PositiveIntegerField(_("order"), default=0, db_index=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = _("Trust stat")
        verbose_name_plural = _("Trust stats")

    def __str__(self):
        return f"{self.value} {self.label}"


class Page(TimeStampedModel):
    """Admin-editable content pages: About and the legal pages (spec §9.7, §9.10)."""

    class Slug(models.TextChoices):
        ABOUT = "about", _("About Kent")
        PRIVACY = "privacy", _("Privacy Policy")
        SHIPPING_RETURNS = "shipping-returns", _("Shipping & Returns")
        TERMS = "terms", _("Terms")

    slug = models.SlugField(_("slug"), max_length=40, unique=True, choices=Slug.choices)
    title = models.CharField(_("title"), max_length=200)
    body = models.TextField(_("body"), blank=True, help_text=_("Rich text (HTML)."))
    seo_title = models.CharField(_("SEO title"), max_length=70, blank=True)
    seo_description = models.CharField(_("SEO description"), max_length=170, blank=True)

    class Meta:
        ordering = ["slug"]
        verbose_name = _("Page")
        verbose_name_plural = _("Pages")

    def __str__(self):
        return self.title or self.slug


class MediaSlot(TimeStampedModel):
    """Editable lifestyle photography slots (spec §17). Empty image = frontend fallback."""

    class Key(models.TextChoices):
        HERO_MAIN = "HERO_MAIN", "HERO_MAIN — Home hero (2880×1620)"
        HERO_MAIN_MOBILE = "HERO_MAIN_MOBILE", "HERO_MAIN_MOBILE — Home hero, mobile (1080×1600)"
        COLLECTIONS_HERO = "COLLECTIONS_HERO", "COLLECTIONS_HERO — All Collections (2880×1440)"
        CRAFT_WOOD = "CRAFT_WOOD", "CRAFT_WOOD — Home craft (1200×1500)"
        CRAFT_LEATHER = "CRAFT_LEATHER", "CRAFT_LEATHER — Home craft (1200×1500)"
        CRAFT_GOLD = "CRAFT_GOLD", "CRAFT_GOLD — Home craft (1200×1500)"
        PERSONALIZATION_HERO = (
            "PERSONALIZATION_HERO",
            "PERSONALIZATION_HERO — Personalization (2880×1440)",
        )
        CORPORATE_HERO = "CORPORATE_HERO", "CORPORATE_HERO — Corporate (2880×1440)"
        CORPORATE_BOARDROOM = (
            "CORPORATE_BOARDROOM",
            "CORPORATE_BOARDROOM — Home corporate band (1600×1200)",
        )
        ABOUT_WORKSHOP = "ABOUT_WORKSHOP", "ABOUT_WORKSHOP — About (2880×1440)"
        ABOUT_GALLERY_1 = "ABOUT_GALLERY_1", "ABOUT_GALLERY_1 — About (1200×1200)"
        ABOUT_GALLERY_2 = "ABOUT_GALLERY_2", "ABOUT_GALLERY_2 — About (1200×1200)"
        ABOUT_GALLERY_3 = "ABOUT_GALLERY_3", "ABOUT_GALLERY_3 — About (1200×1200)"
        ABOUT_GALLERY_4 = "ABOUT_GALLERY_4", "ABOUT_GALLERY_4 — About (1200×1200)"
        ABOUT_GALLERY_5 = "ABOUT_GALLERY_5", "ABOUT_GALLERY_5 — About (1200×1200)"
        ABOUT_GALLERY_6 = "ABOUT_GALLERY_6", "ABOUT_GALLERY_6 — About (1200×1200)"
        OG_DEFAULT = "OG_DEFAULT", "OG_DEFAULT — Social share fallback (1200×630)"

    key = models.CharField(_("slot"), max_length=40, unique=True, choices=Key.choices)
    image = models.ImageField(_("image"), upload_to="slots/", blank=True)
    alt = models.CharField(_("alt text"), max_length=200, blank=True)

    class Meta:
        ordering = ["key"]
        verbose_name = _("Media slot")
        verbose_name_plural = _("Media slots")

    def __str__(self):
        return self.key


add_renditions(MediaSlot, "image")


class ReferenceCounter(models.Model):
    """Per-prefix, per-year sequence behind references like KQ-2026-000123."""

    prefix = models.CharField(max_length=4)
    year = models.PositiveSmallIntegerField()
    last = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["prefix", "year"], name="unique_reference_counter")
        ]
        verbose_name = _("Reference counter")

    def __str__(self):
        return f"{self.prefix}-{self.year}: {self.last}"


# --------------------------------------------------------------------------- catalogue


def validate_pdf(file):
    """Only real PDF files: right extension and the %PDF- signature at the start."""
    from django.core.exceptions import ValidationError
    from django.core.validators import FileExtensionValidator

    FileExtensionValidator(["pdf"])(file)
    if file.size > Catalogue.PDF_MAX_MB * 1024 * 1024:
        raise ValidationError(_("The PDF is larger than %(mb)s MB.") % {"mb": Catalogue.PDF_MAX_MB})
    position = file.tell() if hasattr(file, "tell") else 0
    file.seek(0)
    head = file.read(5)
    file.seek(position)
    if head != b"%PDF-":
        raise ValidationError(_("This file is not a PDF."))


class Catalogue(TimeStampedModel, SingletonModel):
    """Kent catalogue: the home section (texts, book photo, PDF) and the online catalogue.

    The pages of the online catalogue are CataloguePage rows. Empty texts use the design's
    wording.
    """

    PDF_MAX_MB = 50

    is_visible = models.BooleanField(_("Show the catalogue section on the home page"), default=True)
    eyebrow = models.CharField(
        _("Small heading"), max_length=60, blank=True, help_text=_("Default: كتالوج كنت / KENT CATALOGUE")
    )
    title = models.CharField(
        _("Title"), max_length=120, blank=True, help_text=_("Default: كتالوج أطقم كنت")
    )
    tagline = models.CharField(
        _("Tagline"), max_length=160, blank=True, help_text=_("Default: عالم كنت، بين يديك.")
    )
    description = models.TextField(_("Description"), blank=True)
    browse_label = models.CharField(
        _("Browse button text"), max_length=60, blank=True, help_text=_("Default: تصفّح الكتالوج")
    )
    download_label = models.CharField(
        _("Download button text"), max_length=60, blank=True, help_text=_("Default: تحميل PDF")
    )
    highlights = models.TextField(
        _("Highlights"),
        blank=True,
        help_text=_(
            "One per line, shown under the buttons. Default: الأطقم / التشطيبات / تفاصيل القطع"
        ),
    )
    showcase_image = models.ImageField(
        _("Catalogue book photo (home section)"),
        upload_to="catalogue/",
        blank=True,
        help_text=_("About 1050×740, on a dark background. Empty = the approved book photo."),
    )
    cover_image = models.ImageField(
        _("Cover of the online catalogue"),
        upload_to="catalogue/",
        blank=True,
        help_text=_("Portrait, about 1200×1600. Empty = a cover with the Kent logo and the title."),
    )
    pdf = models.FileField(
        _("Catalogue PDF"),
        upload_to="catalogue/pdf/",
        blank=True,
        validators=[validate_pdf],
        help_text=_("Shown as “Download PDF”. Empty = the download button is hidden."),
    )

    class Meta:
        verbose_name = _("Catalogue")
        verbose_name_plural = _("Catalogue")

    def __str__(self):
        return str(_("Catalogue"))


add_renditions(Catalogue, "showcase_image", ("card", "large"))
add_renditions(Catalogue, "cover_image", ("card", "large"))


class CataloguePage(TimeStampedModel):
    """One spread of the online catalogue: a set's name, its main photo and detail photos."""

    title = models.CharField(_("Set name"), max_length=120)
    subtitle = models.TextField(_("Short description"), blank=True)
    image = models.ImageField(
        _("Main photo"), upload_to="catalogue/pages/", help_text=_("Landscape, about 1600×1100.")
    )
    product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        limit_choices_to={"is_full_set": True},
        verbose_name=_("Linked set"),
        help_text=_("Optional: adds a “Set details” link to its page on the site."),
    )
    is_visible = models.BooleanField(_("Visible"), default=True)
    order = models.PositiveIntegerField(_("Order"), default=0, db_index=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = _("Catalogue page")
        verbose_name_plural = _("Catalogue pages")

    def __str__(self):
        return self.title


add_renditions(CataloguePage, "image", ("card", "large", "zoom"))


class CataloguePhoto(TimeStampedModel):
    """A detail photo on a catalogue page (e.g. a piece of the set) with its caption."""

    page = models.ForeignKey(
        CataloguePage, on_delete=models.CASCADE, related_name="photos", verbose_name=_("page")
    )
    image = models.ImageField(_("Photo"), upload_to="catalogue/pages/")
    caption = models.CharField(_("Caption"), max_length=120, blank=True)
    order = models.PositiveIntegerField(_("Order"), default=0, db_index=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = _("Detail photo")
        verbose_name_plural = _("Detail photos")

    def __str__(self):
        return self.caption or self.image.name.rsplit("/", 1)[-1]


add_renditions(CataloguePhoto, "image", ("thumb", "card"))
