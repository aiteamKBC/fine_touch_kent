"""
python manage.py seed_refinado [--force]

Idempotent seed of the seventh real client set: "طقم مكتب ريفينادو" (Refinado) —
a matte-black wooden desk set of twelve pieces, each with structured centimetre
measurements and a clean, arrow-free studio photo, plus the set components that
link them.

It upserts everything by slug and only fills empty fields, so it never touches the
other collections (brown-walnut / linora / trust / silver / trust-black / trust-brown)
or anything the admin has already edited. ``--force`` resets the seeded fields to
the values here; it never deletes images.

Prices are left empty on purpose and ``show_price`` is off on the set and every
piece: the admin sets the price, availability and purchasability later, and can
replace or remove any photo from the admin.

Photos come from ``backend/seed/images/Kent-Refinado/`` (the clean versions,
without the measurement arrows — the sizes live in the structured fields and the
site writes them as text under each piece). The set cover and every piece sit on a
pure-white background; the listing surfaces tint them to the ivory tile tone via
CSS ``mix-blend-mode: multiply``, so no colour is baked into the images.
"""

from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.catalog.models import (
    Collection,
    Finish,
    Product,
    ProductImage,
    ProductType,
    SetComponent,
)

IMAGES_SUBDIR = Path("Kent-Refinado")

FINISH = {
    "slug": "refinado-black",
    "name_ar": "ريفينادو أسود",
    "name_en": "Refinado Black",
    "swatch_hex": "#1C1C1C",
    "order": 96,
}

COLLECTION = {
    "slug": "refinado",
    "name_ar": "ريفينادو",
    "name_en": "Refinado",
    "descriptor_ar": "طقم مكتب كامل باللون الأسود المطفي مع قاعدة جلدية سوداء",
    "descriptor_en": "A complete desk set in matte black with a black leather base",
    "story_ar": (
        "طقم مكتب ريفينادو يجمع أدوات المكتب الأساسية في تكوين واحد متناسق باللون الأسود "
        "المطفي مع تفاصيل معدنية وقاعدة جلدية، بخطوط هادئة ولمسة راقية تمنح المكتب حضورًا "
        "رسميًا ومنظمًا."
    ),
    "story_en": (
        "The Refinado set brings the essential desk pieces together in one coordinated "
        "composition of matte black with metal detailing and a leather base — quiet lines "
        "and a refined touch that give the desk a formal, orderly presence."
    ),
    "order": 10,
}

CARE_AR = (
    "يُنظّف بقطعة قماش ناعمة وجافة، ويُحفظ بعيدًا عن أشعة الشمس المباشرة ومصادر الحرارة والرطوبة."
)
CARE_EN = "Wipe with a soft, dry cloth. Keep away from direct sunlight, heat and humidity."

MATERIALS_WOOD = ("خشب أسود بلمسة مطفية", "Black wood with a matte finish")
MATERIALS_WOOD_LEATHER = ("خشب أسود مع جلد أسود", "Black wood with black leather")
MATERIALS_WOOD_METAL = ("خشب أسود ومعدن", "Black wood and metal")
MATERIALS_METAL_WOOD = ("معدن وخشب أسود", "Metal and black wood")

# Twelve pieces, in display order. dims = (length, width, height) in cm; None = omitted.
PIECES = [
    {
        "slug": "refinado-desk-pad",
        "name": ("قاعدة مكتب جلدية ريفينادو", "Refinado Leather Desk Pad"),
        "type": "desk-pads",
        "dims": (55, 39, None),
        "image": "Kent-Refinado-01-desk-pad.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "قاعدة مكتب جلدية واسعة بحافة سوداء تحمي سطح المكتب وتمنحه حضورًا منظمًا.",
            "A wide leather desk pad with a black edge that protects the desk and keeps it tidy.",
        ),
    },
    {
        "slug": "refinado-nameplate",
        "name": ("حامل لوحة اسم ريفينادو", "Refinado Nameplate Holder"),
        "type": "nameplates",
        "dims": (40, None, 11),
        "image": "Kent-Refinado-02-nameplate.png",
        "materials": MATERIALS_WOOD_METAL,
        "short": (
            "حامل لوحة اسم باللون الأسود بقلمين معدنيين يعرّف بصاحب المكتب بحضور رسمي أنيق.",
            "A black nameplate holder with two metal pens that introduces the office holder with formal elegance.",
        ),
        "personalizable": True,
    },
    {
        "slug": "refinado-document-tray",
        "name": ("درج مستندات مزدوج ريفينادو", "Refinado Document Tray"),
        "type": "trays-files",
        "dims": (31, 27, Decimal("9.5")),
        "image": "Kent-Refinado-03-document-tray.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "درج مستندات من طبقتين باللون الأسود ينظّم الأوراق والملفات في متناول اليد.",
            "A two-tier black document tray that organizes papers and files within reach.",
        ),
    },
    {
        "slug": "refinado-desk-organizer",
        "name": ("منظّم مكتب بمشابك ريفينادو", "Refinado Desk Organizer"),
        "type": "trays-files",
        "dims": (Decimal("27.5"), 20, Decimal("3.5")),
        "image": "Kent-Refinado-04-desk-organizer.png",
        "materials": MATERIALS_WOOD_METAL,
        "short": (
            "منظّم مكتب باللون الأسود بحاملين معدنيين يجمع الأوراق والملاحظات مرتبة في متناول اليد.",
            "A black desk organizer with two metal clips that keeps papers and notes tidy and within reach.",
        ),
    },
    {
        "slug": "refinado-card-holder",
        "name": ("حامل كروت ريفينادو", "Refinado Card Holder"),
        "type": "accessories",
        "dims": (23, Decimal("12.5"), Decimal("7.5")),
        "image": "Kent-Refinado-05-pen-tray.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل كروت باللون الأسود على قاعدة بيضاوية بفواصل منحنية يرتّب الكروت والمظاريف.",
            "A black card holder on an oval base with curved dividers that organizes cards and envelopes.",
        ),
    },
    {
        "slug": "refinado-pen-stand",
        "name": ("حامل قلم بقاعدة بيضاوية ريفينادو", "Refinado Pen Stand"),
        "type": "pen-holders",
        "dims": (23, 12, 8),
        "image": "Kent-Refinado-06-pen-stand.png",
        "materials": MATERIALS_WOOD_METAL,
        "short": (
            "حامل قلم باللون الأسود على قاعدة بيضاوية بقلم معدني وحامل جانبي أنيق.",
            "A black pen stand on an oval base with a metal pen and a neat side holder.",
        ),
    },
    {
        "slug": "refinado-pen-holder",
        "name": ("حامل أقلام ريفينادو", "Refinado Pen Holder"),
        "type": "pen-holders",
        "dims": (Decimal("9.5"), Decimal("8.5"), 11),
        "image": "Kent-Refinado-07-pen-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل أقلام باللون الأسود يحفظ أدوات الكتابة في متناول اليد بترتيب أنيق.",
            "A black pen holder that keeps writing instruments close at hand.",
        ),
    },
    {
        "slug": "refinado-tissue-box",
        "name": ("علبة مناديل ريفينادو", "Refinado Tissue Box"),
        "type": "boxes",
        "dims": (26, 14, 7),
        "image": "Kent-Refinado-08-tissue-box.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "علبة مناديل أنيقة باللون الأسود المطفي تضيف لمسة راقية إلى المكتب.",
            "An elegant matte-black tissue box that adds a refined touch to the desk.",
        ),
    },
    {
        "slug": "refinado-phone-stand",
        "name": ("حامل موبايل ريفينادو", "Refinado Phone Stand"),
        "type": "accessories",
        "dims": (12, 12, 9),
        "image": "Kent-Refinado-09-phone-stand.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل موبايل باللون الأسود بزاوية مريحة للعرض والشحن.",
            "A black phone stand at a comfortable angle for viewing and charging.",
        ),
    },
    {
        "slug": "refinado-coaster-set",
        "name": ("طقم كوستر بحامل ريفينادو", "Refinado Coaster Set"),
        "type": "accessories",
        "dims": (11, Decimal("6.5"), 10),
        "image": "Kent-Refinado-10-coaster-set.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "طقم كوستر باللون الأسود مع حامل رأسي أنيق يحفظه مرتبًا.",
            "A black coaster set with an elegant upright holder that keeps it tidy.",
        ),
    },
    {
        "slug": "refinado-memo-holder",
        "name": ("حامل ورق ملاحظات ريفينادو", "Refinado Memo Holder"),
        "type": "accessories",
        "dims": (13, 13, 4),
        "image": "Kent-Refinado-11-memo-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل ورق ملاحظات باللون الأسود يحفظ الأوراق في متناول اليد.",
            "A black memo holder that keeps note paper within easy reach.",
        ),
    },
    {
        "slug": "refinado-letter-opener",
        "name": ("فتاحة خطابات ريفينادو", "Refinado Letter Opener"),
        "type": "accessories",
        "dims": (Decimal("12.5"), Decimal("3.5"), None),
        "image": "Kent-Refinado-12-letter-opener.png",
        "materials": MATERIALS_METAL_WOOD,
        "short": (
            "فتاحة خطابات بنصل معدني ومقبض أسود تكمل الطقم بلمسة كلاسيكية.",
            "A letter opener with a metal blade and a black handle that completes the set.",
        ),
    },
]

SET = {
    "slug": "refinado-set",
    "name": ("طقم مكتب ريفينادو", "Refinado Office Set"),
    "subtitle": ("طقم مكتب ١٢ قطعة", "12-piece desk set"),
    "piece_count": 12,
    "image": "Kent-Refinado-00-set-cover.png",
    "materials": MATERIALS_WOOD_LEATHER,
    "short": (
        "طقم مكتب متكامل من اثنتي عشرة قطعة باللون الأسود المطفي مع قاعدة جلدية سوداء — "
        "تفاصيل متناسقة تمنح مكتبك طابعًا رسميًا ومنظمًا.",
        "A complete twelve-piece desk set in matte black with a black leather base — "
        "coordinated details that give your desk a formal, orderly character.",
    ),
    "description": (
        "طقم مكتب ريفينادو طقم متكامل يجمع أدوات المكتب الأساسية في تكوين واحد متناسق باللون "
        "الأسود المطفي مع قاعدة جلدية سوداء وتفاصيل معدنية أنيقة. يضم اثنتي عشرة قطعة لتنظيم "
        "المستندات وأدوات الكتابة والاحتياجات اليومية، إلى جانب حامل لوحة اسم يمكن تخصيصه "
        "بالاسم أو المنصب أو الشعار، ليمنح مساحة عملك مظهرًا مرتبًا وحضورًا رسميًا.",
        "The Refinado office set is a complete composition that brings the essential desk "
        "pieces together in coordinated matte black with a black leather base and elegant "
        "metal accents. Its twelve pieces organize documents, writing instruments and daily "
        "essentials — alongside a nameplate holder that can be personalized with a name, "
        "title or emblem — giving your workspace a tidy look and a formal presence.",
    ),
}


def _dec(value):
    if value is None:
        return None
    return value if isinstance(value, Decimal) else Decimal(str(value))


def upsert(model, slug, values, force):
    """Create by slug, or fill empty fields (all fields with --force). Returns (obj, status)."""
    obj = model.objects.filter(slug=slug).first()
    if obj is None:
        obj = model(slug=slug, **values)
        obj.save()
        return obj, "created"
    changed = []
    for field, value in values.items():
        current = getattr(obj, field)
        if (force or current in (None, "")) and current != value:
            setattr(obj, field, value)
            changed.append(field)
    if changed:
        obj.save(update_fields=[*changed, "updated_at"])
        return obj, "updated"
    return obj, "unchanged"


class Command(BaseCommand):
    help = 'Seed the "طقم مكتب ريفينادو" (Refinado) set, its 12 pieces and components.'

    def add_arguments(self, parser):
        parser.add_argument(
            "--images-dir",
            default=str(Path(settings.BASE_DIR) / "seed" / "images" / IMAGES_SUBDIR),
            help="Folder holding the Kent-Refinado-*.png photos.",
        )
        parser.add_argument(
            "--force",
            action="store_true",
            help="Overwrite seeded fields even if they were edited in the admin.",
        )

    def handle(self, *args, images_dir, force, **options):
        self.images_dir = Path(images_dir)
        if not self.images_dir.is_dir():
            raise CommandError(f"Images folder not found: {self.images_dir}")
        self.force = force
        self.counts = {"created": 0, "updated": 0, "unchanged": 0, "images": 0, "components": 0}
        self.missing: list[str] = []

        with transaction.atomic():
            finish = self.seed_finish()
            collection = self.seed_collection()
            types = self.types_by_slug()
            pieces = self.seed_pieces(types, collection, finish)
            self.seed_set(types, collection, finish, pieces)

        c = self.counts
        self.stdout.write(
            self.style.SUCCESS(
                f"Refinado seeded: {c['created']} created, {c['updated']} updated, "
                f"{c['unchanged']} unchanged, {c['images']} images, "
                f"{c['components']} set components."
            )
        )
        if self.missing:
            self.stdout.write(self.style.WARNING("Missing image files (skipped):"))
            for path in self.missing:
                self.stdout.write(f"  - {path}")
        self.stdout.write(
            "Price is empty and hidden on the set and every piece - set the price, "
            "availability and purchasable flag from the admin (Sets / Pieces / Prices)."
        )

    # ------------------------------------------------------------------ helpers

    def _track(self, status):
        self.counts[status] += 1

    def _source(self, filename):
        path = self.images_dir / filename
        if not path.is_file():
            self.missing.append(filename)
            return None
        return path

    def types_by_slug(self):
        wanted = {p["type"] for p in PIECES} | {"full-sets"}
        out = {t.slug: t for t in ProductType.objects.filter(slug__in=wanted)}
        missing = wanted - set(out)
        if missing:
            raise CommandError(
                "Missing product types (run seed_catalog first): " + ", ".join(sorted(missing))
            )
        return out

    # ------------------------------------------------------------------ steps

    def seed_finish(self):
        obj, status = upsert(
            Finish,
            FINISH["slug"],
            {
                "name_ar": FINISH["name_ar"],
                "name_en": FINISH["name_en"],
                "swatch_hex": FINISH["swatch_hex"],
                "order": FINISH["order"],
            },
            self.force,
        )
        self._track(status)
        return obj

    def seed_collection(self):
        values = {k: v for k, v in COLLECTION.items() if k != "slug"}
        obj, status = upsert(Collection, COLLECTION["slug"], values, self.force)
        if status == "created" or self.force:
            obj.is_active = True
            obj.is_featured = False
            obj.save(update_fields=["is_active", "is_featured", "updated_at"])
        self._track(status)
        return obj

    def _copy(self, spec):
        short_ar, short_en = spec["short"]
        mat_ar, mat_en = spec["materials"]
        return {
            "short_description_ar": short_ar,
            "short_description_en": short_en,
            "materials_ar": mat_ar,
            "materials_en": mat_en,
            "care_ar": CARE_AR,
            "care_en": CARE_EN,
        }

    def seed_pieces(self, types, collection, finish):
        pieces = {}
        for order, spec in enumerate(PIECES, start=1):
            name_ar, name_en = spec["name"]
            length, width, height = spec["dims"]
            values = {
                "name_ar": name_ar,
                "name_en": name_en,
                **self._copy(spec),
                "collection": collection,
                "product_type": types[spec["type"]],
                "default_finish": finish,
                "length_cm": _dec(length),
                "width_cm": _dec(width),
                "height_cm": _dec(height),
                "order": order,
            }
            product, status = upsert(Product, spec["slug"], values, self.force)
            if status == "created" or self.force:
                product.is_full_set = False
                product.is_personalizable = spec.get("personalizable", False)
                product.is_active = True
                product.track_stock = False
                product.show_price = False
                product.is_purchasable = False
                product.save()
            self._track(status)

            if self.force or not product.finishes.exists():
                product.finishes.set([finish])

            self.attach_image(product, spec["image"], name_ar, name_en, finish)
            pieces[spec["slug"]] = product
        return pieces

    def seed_set(self, types, collection, finish, pieces):
        name_ar, name_en = SET["name"]
        sub_ar, sub_en = SET["subtitle"]
        short_ar, short_en = SET["short"]
        desc_ar, desc_en = SET["description"]
        mat_ar, mat_en = SET["materials"]
        values = {
            "name_ar": name_ar,
            "name_en": name_en,
            "subtitle_ar": sub_ar,
            "subtitle_en": sub_en,
            "short_description_ar": short_ar,
            "short_description_en": short_en,
            "description_ar": desc_ar,
            "description_en": desc_en,
            "materials_ar": mat_ar,
            "materials_en": mat_en,
            "care_ar": CARE_AR,
            "care_en": CARE_EN,
            "collection": collection,
            "product_type": types["full-sets"],
            "default_finish": finish,
            "piece_count": SET["piece_count"],
            "order": 1,
        }
        product, status = upsert(Product, SET["slug"], values, self.force)
        if status == "created" or self.force:
            product.is_full_set = True
            product.is_personalizable = True
            product.is_active = True
            product.track_stock = False
            # Price empty + hidden: the admin sets price, availability and purchasability.
            product.show_price = False
            product.is_purchasable = False
            product.save()
        self._track(status)

        if self.force or not product.finishes.exists():
            product.finishes.set([finish])

        # Card photo: the home grid and the set hero lead with this — the full-set group photo.
        if self.force or not product.card_image:
            source = self._source(SET["image"])
            if source is not None:
                with source.open("rb") as fh:
                    product.card_image.save(source.name, File(fh), save=False)
                product.save(update_fields=["card_image", "updated_at"])
                self.counts["images"] += 1

        # Link the pieces as the set's components (one of each), in the pieces' order.
        for order, spec in enumerate(PIECES, start=1):
            piece = pieces[spec["slug"]]
            component = SetComponent.objects.filter(set=product, piece=piece).first()
            if component is None:
                SetComponent.objects.create(
                    set=product, piece=piece, finish=finish, quantity=1, order=order
                )
                self.counts["components"] += 1
            elif self.force:
                component.finish = finish
                component.quantity = 1
                component.order = order
                component.save()

    def attach_image(self, product, filename, name_ar, name_en, finish):
        stem = Path(filename).stem
        existing = [Path(img.image.name).stem for img in product.images.all()]
        if any(e == stem or e.startswith(f"{stem}_") for e in existing):
            return
        source = self._source(filename)
        if source is None:
            return
        image = ProductImage(
            product=product,
            finish=finish,
            order=1,
            is_primary=True,
            alt_ar=f"{name_ar} — {finish.name_ar}",
            alt_en=f"{name_en} — {finish.name_en}",
        )
        with source.open("rb") as fh:
            image.image.save(source.name, File(fh), save=False)
        image.save()
        self.counts["images"] += 1
