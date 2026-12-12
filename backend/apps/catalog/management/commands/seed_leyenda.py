"""
python manage.py seed_leyenda [--force]

Idempotent seed of the client set "طقم مكتب لييندا" (Leyenda Office Set) — a brown
wooden desk set of ten pieces with an oval wooden crown over black bases, each with
structured centimetre measurements and a clean, arrow-free studio photo, plus the
set components that link them.

It upserts everything by slug and only fills empty fields, so it never touches the
other collections or anything the admin has already edited. ``--force`` resets the
seeded fields to the values here; it never deletes images.

Prices are left empty on purpose and ``show_price`` is off on the set and every
piece: the admin sets the price, availability and purchasability later, and can
replace or remove any photo from the admin.

Photos come from ``backend/seed/images/Kent-Leyenda/`` (the clean versions, without
the measurement arrows — the sizes live in the structured fields and the site
writes them as text under each piece). The set cover and every piece sit on a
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

IMAGES_SUBDIR = Path("Kent-Leyenda")

FINISH = {
    "slug": "leyenda-wood",
    "name_ar": "لييندا خشبي",
    "name_en": "Leyenda Wood",
    "swatch_hex": "#A9703C",
    "order": 100,
}

COLLECTION = {
    "slug": "leyenda",
    "name_ar": "لييندا",
    "name_en": "Leyenda",
    "descriptor_ar": "طقم مكتب لييندا الخشبي بتصميم التاج البيضاوي على قواعد سوداء",
    "descriptor_en": "The Leyenda wooden desk set with an oval crown design over black bases",
    "story_ar": (
        "طقم مكتب لييندا يجمع أدوات المكتب الأساسية في تكوين واحد متناسق من الخشب الدافئ "
        "بتصميم التاج البيضاوي المميّز فوق قواعد سوداء أنيقة، فيمنح المكتب حضورًا رسميًا منظمًا."
    ),
    "story_en": (
        "The Leyenda desk set brings the essential desk pieces together in one coordinated "
        "composition of warm wood with its signature oval crown over elegant black bases — "
        "giving the desk a formal, orderly presence."
    ),
    "order": 14,
}

CARE_AR = (
    "يُنظّف بقطعة قماش ناعمة وجافة، ويُحفظ بعيدًا عن أشعة الشمس المباشرة ومصادر الحرارة والرطوبة."
)
CARE_EN = "Wipe with a soft, dry cloth. Keep away from direct sunlight, heat and humidity."

MATERIALS_WOOD = ("خشب", "Wood")
MATERIALS_WOOD_LEATHER = ("خشب مع جلد أسود", "Wood with black leather")
MATERIALS_WOOD_METAL = ("خشب مع معدن ذهبي", "Wood with gold-tone metal")

# Ten pieces, in display order. dims = (length, width, height) in cm; None = omitted.
PIECES = [
    {
        "slug": "leyenda-desk-pad",
        "name": ("دسك باد لييندا", "Leyenda Desk Pad"),
        "type": "desk-pads",
        "dims": (59, Decimal("42.5"), None),
        "image": "Kent-Leyenda-01-desk-pad.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "سطح كتابة فاخر بسطح جلد أسود وإطار خشبي يحمي المكتب ويمنحه حضورًا منظمًا.",
            "A fine writing surface with a black leather top and a wooden frame that protects the "
            "desk and keeps it tidy.",
        ),
    },
    {
        "slug": "leyenda-tissue-box",
        "name": ("علبة مناديل لييندا", "Leyenda Tissue Box"),
        "type": "boxes",
        "dims": (Decimal("27.5"), 17, 8),
        "image": "Kent-Leyenda-02-tissue-box.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "علبة مناديل أنيقة بغطاء خشبي على قاعدة سوداء تضيف لمسة راقية إلى المكتب.",
            "An elegant tissue box with a wooden top on a black base that adds a refined touch to "
            "the desk.",
        ),
    },
    {
        "slug": "leyenda-document-tray",
        "name": ("صينية أوراق لييندا", "Leyenda Document Tray"),
        "type": "trays-files",
        "dims": (30, 26, Decimal("10.5")),
        "image": "Kent-Leyenda-03-document-tray.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "صينية أوراق بطابقين على دعامات خشبية تنظّم الأوراق والملفات على المكتب.",
            "A two-tier document tray on wooden supports that organizes papers and files.",
        ),
    },
    {
        "slug": "leyenda-pen-stand",
        "name": ("قاعدة قلمين لييندا", "Leyenda Pen Stand"),
        "type": "pen-holders",
        "dims": (24, 11, 3),
        "image": "Kent-Leyenda-04-pen-stand.png",
        "materials": MATERIALS_WOOD_METAL,
        "short": (
            "قاعدة خشبية بيضاوية بقلمين ذهبيين تمنح المكتب حضورًا رسميًا أنيقًا.",
            "An oval wooden base with two gold-tone pens that gives the desk a formal, elegant "
            "presence.",
        ),
    },
    {
        "slug": "leyenda-pen-holder",
        "name": ("حامل أقلام لييندا", "Leyenda Pen Holder"),
        "type": "pen-holders",
        "dims": (11, 11, 12),
        "image": "Kent-Leyenda-05-pen-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل أقلام خشبي على قاعدة سوداء يحفظ أدوات الكتابة في متناول اليد.",
            "A wooden pen holder on a black base that keeps writing instruments close at hand.",
        ),
    },
    {
        "slug": "leyenda-phone-stand",
        "name": ("حامل موبايل لييندا", "Leyenda Phone Stand"),
        "type": "accessories",
        "dims": (11, 10, Decimal("12.5")),
        "image": "Kent-Leyenda-06-phone-stand.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل موبايل خشبي على قاعدة سوداء بزاوية مريحة للعرض والشحن.",
            "A wooden phone stand on a black base at a comfortable angle for viewing and charging.",
        ),
    },
    {
        "slug": "leyenda-memo-holder",
        "name": ("حامل مكعب ورق لييندا", "Leyenda Memo Cube Holder"),
        "type": "accessories",
        "dims": (Decimal("16.5"), Decimal("13.5"), 6),
        "image": "Kent-Leyenda-07-memo-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل مكعب ورق خشبي على قاعدة سوداء يحفظ أوراق الملاحظات في متناول اليد.",
            "A wooden memo cube holder on a black base that keeps note paper within easy reach.",
        ),
    },
    {
        "slug": "leyenda-note-holder",
        "name": ("حامل ورق ملاحظات لييندا", "Leyenda Note Holder"),
        "type": "accessories",
        "dims": (Decimal("17.5"), 15, 6),
        "image": "Kent-Leyenda-08-note-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل ورق ملاحظات خشبي مفتوح على قاعدة سوداء يرتّب الأوراق على المكتب.",
            "An open wooden note holder on a black base that keeps note paper neatly arranged.",
        ),
    },
    {
        "slug": "leyenda-letter-holder",
        "name": ("حامل خطابات لييندا", "Leyenda Letter Holder"),
        "type": "accessories",
        "dims": (23, Decimal("9.5"), Decimal("7.5")),
        "image": "Kent-Leyenda-09-letter-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل خطابات خشبي بتصميم بيضاوي على قاعدة سوداء يرتّب المظاريف في أناقة.",
            "An oval wooden letter holder on a black base that keeps mail neatly arranged.",
        ),
    },
    {
        "slug": "leyenda-stamp-box",
        "name": ("علبة ختم لييندا", "Leyenda Stamp Box"),
        "type": "boxes",
        "dims": (Decimal("13.5"), 8, Decimal("5.5")),
        "image": "Kent-Leyenda-10-stamp-box.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "علبة ختم بغطاء خشبي بيضاوي وفتحة أمامية تحفظ الختم في مكانه على المكتب.",
            "A stamp box with an oval wooden lid and a front slot that keeps the stamp in its place.",
        ),
    },
]

SET = {
    "slug": "leyenda-set",
    "name": ("طقم مكتب لييندا", "Leyenda Office Set"),
    "subtitle": ("طقم مكتب ١٠ قطع", "10-piece desk set"),
    "piece_count": 10,
    "image": "Kent-Leyenda-00-set-cover.png",
    "materials": MATERIALS_WOOD_LEATHER,
    "short": (
        "تفاصيل تمنح مكتبك طابعه — طقم مكتبي متكامل من عشر قطع من الخشب الدافئ "
        "بتصميم التاج البيضاوي على قواعد سوداء أنيقة.",
        "Details that give your desk its character — a complete ten-piece desk set in warm wood "
        "with an oval crown design over elegant black bases.",
    ),
    "description": (
        "طقم مكتب لييندا يجمع بين دفء الخشب وتصميم التاج البيضاوي المميّز على قواعد سوداء أنيقة. "
        "يضم عشر قطع متناسقة لتنظيم المستندات وأدوات الكتابة والاحتياجات اليومية، ليمنح مساحة عملك "
        "مظهرًا مرتبًا ويجعل كل ما تحتاج إليه قريبًا منك.",
        "The Leyenda office set brings together the warmth of wood and its signature oval crown "
        "design over elegant black bases. Its ten coordinated pieces organize documents, writing "
        "instruments and daily essentials, giving your workspace a tidy look and keeping "
        "everything you need within reach.",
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
    help = 'Seed the "طقم مكتب لييندا" (Leyenda) set, its 10 pieces and components.'

    def add_arguments(self, parser):
        parser.add_argument(
            "--images-dir",
            default=str(Path(settings.BASE_DIR) / "seed" / "images" / IMAGES_SUBDIR),
            help="Folder holding the Kent-Leyenda-*.png photos.",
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
                f"Leyenda seeded: {c['created']} created, {c['updated']} updated, "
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
