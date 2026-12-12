from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models
from django.db.models import Max, Q
from django.utils.translation import gettext_lazy as _

from apps.core.imaging import add_renditions
from apps.core.models import TimeStampedModel

hex_color = RegexValidator(r"^#[0-9A-Fa-f]{6}$", _("Use a 6-digit hex colour, e.g. #8A5A36."))


def product_image_path(instance, filename):
    return f"products/{instance.product.slug}/{filename}"


def collection_image_path(instance, filename):
    return f"collections/{instance.slug}/{filename}"


def product_model_path(instance, filename):
    return f"products/{instance.slug}/3d/{filename}"


MODEL_MAX_MB = 30


def validate_glb(file):
    """Only binary glTF (.glb): right extension, "glTF" magic, version 2, under MODEL_MAX_MB."""
    from django.core.validators import FileExtensionValidator

    FileExtensionValidator(["glb"])(file)
    if file.size > MODEL_MAX_MB * 1024 * 1024:
        raise ValidationError(_("The 3D model is larger than %(mb)s MB.") % {"mb": MODEL_MAX_MB})
    position = file.tell() if hasattr(file, "tell") else 0
    file.seek(0)
    head = file.read(8)
    file.seek(position)
    if head[:4] != b"glTF" or int.from_bytes(head[4:8], "little") != 2:
        raise ValidationError(_("This file is not a glTF 2.0 binary model (.glb)."))


vec3 = RegexValidator(
    r"^-?\d+(\.\d+)?(m|cm|mm)? -?\d+(\.\d+)?(m|cm|mm)? -?\d+(\.\d+)?(m|cm|mm)?$",
    _("Three numbers separated by spaces, e.g. 0 0.42 0.23 (copy it from the 3D preview)."),
)


class ActiveQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True)


class Collection(TimeStampedModel):
    slug = models.SlugField(_("slug"), max_length=80, unique=True)
    name = models.CharField(_("name"), max_length=120)
    descriptor = models.CharField(_("descriptor"), max_length=200, blank=True)
    story = models.TextField(_("story"), blank=True)
    hero_image = models.ImageField(_("hero image"), upload_to=collection_image_path, blank=True)
    cover_image = models.ImageField(_("cover image"), upload_to=collection_image_path, blank=True)
    order = models.PositiveIntegerField(_("order"), default=0, db_index=True)
    is_featured = models.BooleanField(
        _("featured"), default=False, help_text=_("Lead card on Home (e.g. Leyenda).")
    )
    is_active = models.BooleanField(_("active"), default=True)
    seo_title = models.CharField(_("SEO title"), max_length=70, blank=True)
    seo_description = models.CharField(_("SEO description"), max_length=170, blank=True)

    objects = ActiveQuerySet.as_manager()

    class Meta:
        ordering = ["order", "id"]
        verbose_name = _("Collection")
        verbose_name_plural = _("Collections")

    def __str__(self):
        return self.name

    @property
    def piece_count(self) -> int | None:
        """Pieces in the collection's largest active full set ("14 pieces")."""
        return self.products.active().aggregate(n=Max("piece_count"))["n"]


add_renditions(Collection, "hero_image", ("card", "large", "zoom"))
add_renditions(Collection, "cover_image", ("thumb", "card", "large"))


class ProductType(TimeStampedModel):
    """Product types are the filter tabs (spec §16.1)."""

    slug = models.SlugField(_("slug"), max_length=60, unique=True)
    name = models.CharField(_("name"), max_length=80)
    order = models.PositiveIntegerField(_("order"), default=0, db_index=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = _("Product type")
        verbose_name_plural = _("Product types")

    def __str__(self):
        return self.name


class Finish(TimeStampedModel):
    """Wood/leather finish (spec Q20). Each product image can belong to one finish."""

    slug = models.SlugField(_("slug"), max_length=60, unique=True)
    name = models.CharField(_("name"), max_length=120)
    swatch_hex = models.CharField(_("swatch colour"), max_length=7, validators=[hex_color])
    swatch_image = models.ImageField(
        _("swatch image"), upload_to="finishes/", blank=True, help_text=_("Optional texture.")
    )
    order = models.PositiveIntegerField(_("order"), default=0, db_index=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = _("Finish")
        verbose_name_plural = _("Finishes")

    def __str__(self):
        return self.name


add_renditions(Finish, "swatch_image", ("thumb",))


class Shape(models.TextChoices):
    RECTANGLE = "rectangle", _("Rectangular")
    SQUARE = "square", _("Square")
    ROUND = "round", _("Round")
    OVAL = "oval", _("Oval")


def _cm_field(label):
    return models.DecimalField(
        label,
        max_digits=6,
        decimal_places=1,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
    )


class Product(TimeStampedModel):
    slug = models.SlugField(_("slug"), max_length=120, unique=True)
    code = models.CharField(
        _("product code"), max_length=40, blank=True, db_index=True, help_text=_("Internal SKU.")
    )
    name = models.CharField(_("name"), max_length=160)
    subtitle = models.CharField(
        _("card subtitle"),
        max_length=120,
        blank=True,
        help_text=_("Short line under the collection name on set cards, e.g. “14-piece set”."),
    )
    card_title = models.CharField(
        _("card title (Latin)"),
        max_length=60,
        blank=True,
        help_text=_("Title on set cards, e.g. “Leyenda 14”. Empty = the collection's Latin name."),
    )
    card_image = models.ImageField(
        _("card photo"),
        upload_to="products/cards/",
        blank=True,
        help_text=_("Styled photo for set cards (about 3:2). Empty = the product's main photo."),
    )
    short_description = models.TextField(_("short description"), blank=True)
    description = models.TextField(_("description"), blank=True)
    collection = models.ForeignKey(
        Collection, on_delete=models.PROTECT, related_name="products", verbose_name=_("collection")
    )
    product_type = models.ForeignKey(
        ProductType,
        on_delete=models.PROTECT,
        related_name="products",
        verbose_name=_("product type"),
    )
    materials = models.TextField(_("materials"), blank=True)
    dimensions = models.TextField(
        _("dimensions"),
        blank=True,
        help_text=_("Free text. Leave empty to build it from the measurements below."),
    )
    # Measurements of the piece itself, in centimetres.
    shape = models.CharField(_("shape"), max_length=12, choices=Shape.choices, blank=True)
    length_cm = _cm_field(_("length (cm)"))
    width_cm = _cm_field(_("width (cm)"))
    height_cm = _cm_field(_("height (cm)"))
    diameter_cm = _cm_field(_("diameter (cm)"))
    care = models.TextField(_("care"), blank=True)
    finishes = models.ManyToManyField(
        Finish, related_name="products", blank=True, verbose_name=_("finishes")
    )
    default_finish = models.ForeignKey(
        Finish,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("default finish"),
    )

    # Pricing & toggles (spec Q21)
    price_egp = models.DecimalField(
        _("price (EGP)"), max_digits=10, decimal_places=2, null=True, blank=True
    )
    show_price = models.BooleanField(_("show price"), default=False)
    is_purchasable = models.BooleanField(
        _("purchasable"),
        default=False,
        help_text=_("Direct purchase in Egypt. Requires “show price” and a price."),
    )
    is_personalizable = models.BooleanField(_("personalizable"), default=False)
    # Stock: off = made to order, always available. On = sales take from the quantity and the
    # site stops selling at 0 (cancelled orders give it back).
    track_stock = models.BooleanField(
        _("track stock"),
        default=False,
        help_text=_("Off = made to order: always available."),
    )
    stock_quantity = models.PositiveIntegerField(_("in stock"), default=0)
    is_full_set = models.BooleanField(_("full set"), default=False)
    piece_count = models.PositiveSmallIntegerField(_("piece count"), null=True, blank=True)
    related_products = models.ManyToManyField(
        "self",
        symmetrical=False,
        blank=True,
        verbose_name=_("related products"),
        help_text=_("“Completes the set”. Empty = other pieces of the same collection."),
    )

    order = models.PositiveIntegerField(_("order"), default=0, db_index=True)
    is_active = models.BooleanField(_("active"), default=True)
    # Spec §11 `?featured=` and §16 "Mark … as featured (Home grid, All tab)".
    is_featured = models.BooleanField(_("featured"), default=False)
    seo_title = models.CharField(_("SEO title"), max_length=70, blank=True)
    seo_description = models.CharField(_("SEO description"), max_length=170, blank=True)
    # Never exposed by the API. Holds "[COPY REVIEW]" and pricing TODOs from the seed.
    internal_notes = models.TextField(_("internal notes"), blank=True)
    # 3D showroom: an optional model shown in the interactive viewer instead of the photos.
    model_3d = models.FileField(
        _("3D model (.glb)"),
        upload_to=product_model_path,
        blank=True,
        max_length=255,
        validators=[validate_glb],
        help_text=_(
            "Binary glTF, up to %(mb)s MB, modelled in metres. Empty = the photo gallery is shown."
        )
        % {"mb": MODEL_MAX_MB},
    )
    model_material = models.CharField(
        _("material that takes the finish"),
        max_length=60,
        blank=True,
        default="wood",
        help_text=_(
            "Name of the material in the model that is recoloured with the chosen finish's "
            "swatch colour. Empty = the model keeps its own colours."
        ),
    )

    objects = ActiveQuerySet.as_manager()

    class Meta:
        ordering = ["order", "id"]
        verbose_name = _("Product")
        verbose_name_plural = _("Products")
        constraints = [
            models.CheckConstraint(
                condition=Q(is_purchasable=False)
                | (Q(show_price=True) & Q(price_egp__isnull=False)),
                name="purchasable_requires_visible_price",
            ),
        ]

    def __str__(self):
        return self.name

    def clean(self):
        super().clean()
        if self.is_purchasable and not (self.show_price and self.price_egp is not None):
            raise ValidationError(
                {
                    "is_purchasable": _(
                        "A purchasable product needs “show price” turned on and a price set."
                    )
                }
            )
        if self.price_egp is not None and self.price_egp <= 0:
            raise ValidationError({"price_egp": _("Price must be greater than zero.")})

    @property
    def in_stock(self) -> bool:
        return not self.track_stock or self.stock_quantity > 0

    @property
    def public_price(self):
        """The price the public may see: only when show_price is on (spec §9.4)."""
        return self.price_egp if self.show_price else None

    def measurements_text(self):
        """“Ø 8 × H 10 cm” style text from the structured measurements; empty when none."""

        def cm(value):
            return f"{value.normalize():f}" if value is not None else None

        if self.shape == Shape.ROUND and self.diameter_cm is not None:
            parts = [f"Ø {cm(self.diameter_cm)}"]
        else:
            parts = [cm(v) for v in (self.length_cm, self.width_cm) if v is not None]
        if self.height_cm is not None:
            parts.append(cm(self.height_cm))
        return f"{' × '.join(parts)} {_('cm')}" if parts else ""

    @property
    def component_piece_total(self):
        """Pieces in a set, counted from its components' quantities (None without components)."""
        total = sum(c.quantity for c in self.components.all())
        return total or None


def _empty(field):
    # modeltranslation stores an unfilled translation as NULL, older rows may hold "".
    return Q(**{field: ""}) | Q(**{f"{field}__isnull": True})


# What a product still lacks, for the admin's to-do list and its matching filter.
MISSING = {
    "images": Q(images__isnull=True),
    "measurements": _empty("dimensions_ar")
    & _empty("dimensions_en")
    & Q(length_cm__isnull=True, width_cm__isnull=True, diameter_cm__isnull=True)
    & Q(height_cm__isnull=True),
    "english": _empty("name_en") | _empty("short_description_en"),
}


class DeskSet(Product):
    """Admin view of the complete desk sets (products with “full set” on)."""

    class Meta:
        proxy = True
        verbose_name = _("Set")
        verbose_name_plural = _("Sets")


class PriceStock(Product):
    """Admin view of every product's price, sale switches and stock in one editable table."""

    class Meta:
        proxy = True
        verbose_name = _("Price & stock")
        verbose_name_plural = _("Prices & stock")


class Piece(Product):
    """Admin view of the single pieces (products with “full set” off)."""

    class Meta:
        proxy = True
        verbose_name = _("Piece")
        verbose_name_plural = _("Pieces")


class SetComponent(models.Model):
    """One line of a set: which piece, in which finish, how many (design: set components)."""

    set = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="components", verbose_name=_("set")
    )
    piece = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="used_in_sets",
        limit_choices_to={"is_full_set": False},
        verbose_name=_("piece"),
    )
    finish = models.ForeignKey(
        Finish,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("finish"),
    )
    quantity = models.PositiveSmallIntegerField(
        _("quantity in set"), default=1, validators=[MinValueValidator(1)]
    )
    order = models.PositiveIntegerField(_("order"), default=0, db_index=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = _("Set component")
        verbose_name_plural = _("Set components")

    def __str__(self):
        return f"{self.piece} × {self.quantity}"

    def clean(self):
        super().clean()
        if self.piece_id and self.piece_id == self.set_id:
            raise ValidationError({"piece": _("A set cannot contain itself.")})
        if self.piece_id and self.piece.is_full_set:
            raise ValidationError({"piece": _("Choose a single piece, not a set.")})


class ProductImage(TimeStampedModel):
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="images", verbose_name=_("product")
    )
    finish = models.ForeignKey(
        Finish,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="images",
        verbose_name=_("finish"),
        help_text=_("Empty = applies to all finishes."),
    )
    image = models.ImageField(_("image"), upload_to=product_image_path, max_length=255, blank=True)
    image_url = models.URLField(
        _("image URL"), max_length=500, blank=True,
        help_text=_("External image link — used only when no file is uploaded."),
    )
    alt = models.CharField(_("alt text"), max_length=200, blank=True)
    order = models.PositiveIntegerField(_("order"), default=0, db_index=True)
    is_primary = models.BooleanField(_("primary"), default=False)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = _("Product image")
        verbose_name_plural = _("Product images")

    def clean(self):
        super().clean()
        if not self.image and not self.image_url:
            raise ValidationError(_("Provide either an uploaded image or an external URL."))

    def get_url(self):
        if self.image:
            return self.image.url
        return self.image_url or None

    def __str__(self):
        name = self.image.name.rsplit("/", 1)[-1] if self.image else self.image_url or "—"
        return f"{self.product} · {name}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.is_primary:
            ProductImage.objects.filter(product_id=self.product_id, is_primary=True).exclude(
                pk=self.pk
            ).update(is_primary=False)


class ProductHotspot(TimeStampedModel):
    """A tappable point on a product's 3D model that opens a short detail card."""

    class Kind(models.TextChoices):
        FINISH = "finish", _("Finish (follows the chosen finish)")
        DIMENSIONS = "dimensions", _("Dimensions (from the product)")
        NOTE = "note", _("Note (your own text)")

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="hotspots", verbose_name=_("product")
    )
    kind = models.CharField(_("shows"), max_length=12, choices=Kind.choices, default=Kind.NOTE)
    title = models.CharField(_("title"), max_length=80)
    text = models.CharField(
        _("text"), max_length=240, blank=True, help_text=_("Used by “Note” hotspots.")
    )
    position = models.CharField(
        _("position"),
        max_length=80,
        validators=[vec3],
        help_text=_("Click the model in the 3D preview and copy the position shown there."),
    )
    normal = models.CharField(
        _("surface direction"),
        max_length=80,
        blank=True,
        validators=[vec3],
        help_text=_("Optional, also from the preview. Lets the hotspot fade when it faces away."),
    )
    order = models.PositiveIntegerField(_("order"), default=0, db_index=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = _("3D hotspot")
        verbose_name_plural = _("3D hotspots")

    def __str__(self):
        return self.title

    def clean(self):
        super().clean()
        if self.kind == self.Kind.NOTE and not self.text:
            raise ValidationError({"text": _("A note hotspot needs its text.")})


add_renditions(ProductImage, "image")
add_renditions(Product, "card_image", ("card", "large"))
