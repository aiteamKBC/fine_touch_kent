"""
python manage.py seed_quadrad [--force]

Idempotent seed of the client set "طقم مكتب كوادراد" (Quadrad Desk Set, natural
wood + black leather and metal accents), its eleven pieces — each with structured
centimetre measurements and a clean, arrow-free studio photo — and the set
components that link them.

It upserts everything by slug and only fills empty fields, so it never touches the
other collections or anything the admin has already edited. ``--force`` resets the
seeded fields (texts, flags, dimensions, relations, the cover and the price) to the
values here; it never deletes a piece's own images.

Photos come from ``backend/seed/images/Kent-Quadrad/`` (the clean versions, with the
measurement arrows stripped out — the sizes live in the structured fields and the
site writes them as text under each piece).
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

IMAGES_SUBDIR = Path("Kent-Quadrad")

# Set price. Left None until the client confirms it: the set stays unpublished-price
# (show_price off) while this is None. Put the agreed figure here and re-run to publish.
SET_PRICE = None

FINISH = {
    "slug": "quadrad-wood",
    "name_ar": "خشبي + أسود",
    "name_en": "Natural Wood + Black",
    "swatch_hex": "#C49A6C",
}

COLLECTION = {
    "slug": "quadrad",
    "name_ar": "كوادراد",
    "name_en": "Quadrad",
    "descriptor_ar": "طقم مكتب كوادراد من الخشب الطبيعي مع لمسات الجلد الأسود",
    "descriptor_en": "The Quadrad desk set in natural wood with black leather accents",
    "story_ar": (
        "طقم مكتب كوادراد يجمع أدوات المكتب الأساسية في تكوين واحد متناسق من الخشب "
        "الطبيعي مع لمسات من الجلد الأسود والمعدن، بخطوط هادئة تمنح المكتب حضورًا "
        "أنيقًا ومنظمًا."
    ),
    "story_en": (
        "The Quadrad desk set brings the essential desk pieces together in one coordinated "
        "composition of natural wood with black leather and metal accents — quiet lines that "
        "give the desk an elegant, orderly presence."
    ),
    "order": 7,
}

CARE_AR = (
    "يُنظّف بقطعة قماش ناعمة وجافة، ويُحفظ بعيدًا عن أشعة الشمس المباشرة ومصادر الحرارة والرطوبة."
)
CARE_EN = "Wipe with a soft, dry cloth. Keep away from direct sunlight, heat and humidity."

MATERIALS_WOOD = ("خشب طبيعي", "Natural wood")
MATERIALS_WOOD_LEATHER = ("خشب طبيعي مع جلد أسود", "Natural wood with black leather")
MATERIALS_WOOD_PLATE = ("خشب طبيعي مع لوحة معدنية", "Natural wood with a metal plate")

# slug · (ar, en) · product-type slug · (L, W, H) in cm (None = omit) · image file · materials
#   · (short_ar, short_en) · personalizable
PIECES = [
    {
        "slug": "quadrad-desk-pad",
        "name": ("دسك باد كوادراد", "Quadrad Desk Pad"),
        "type": "desk-pads",
        "dims": (59, 40, None),
        "image": "Kent-Quadrad-01-desk-pad.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "سطح كتابة فاخر بحاملين من الخشب الطبيعي يحمي المكتب ويمنحه حضورًا منظمًا.",
            "A fine writing surface with natural wood rails that protects the desk and keeps it tidy.",
        ),
    },
    {
        "slug": "quadrad-nameplate",
        "name": ("حامل لوحة اسم كوادراد", "Quadrad Nameplate Holder"),
        "type": "nameplates",
        "dims": (40, None, 7),
        "image": "Kent-Quadrad-02-nameplate.png",
        "materials": MATERIALS_WOOD_PLATE,
        "short": (
            "حامل لوحة اسم من الخشب الطبيعي يعرّف بصاحب المكتب بحضور رسمي أنيق.",
            "A natural wood nameplate holder that introduces the office holder with formal elegance.",
        ),
        "personalizable": True,
    },
    {
        "slug": "quadrad-double-tray",
        "name": ("صينية أوراق مزدوجة كوادراد", "Quadrad Double Document Tray"),
        "type": "trays-files",
        "dims": (30, Decimal("22.5"), 10),
        "image": "Kent-Quadrad-03-double-tray.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "صينية أوراق بطابقين من الخشب الطبيعي تنظّم المستندات والملفات في متناول اليد.",
            "A two-tier natural wood document tray that organizes papers and files within reach.",
        ),
    },
    {
        "slug": "quadrad-document-tray",
        "name": ("حامل أوراق بمشبك كوادراد", "Quadrad Document Tray with Clip"),
        "type": "trays-files",
        "dims": (25, Decimal("20.5"), 6),
        "image": "Kent-Quadrad-04-document-tray.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "حامل أوراق من الخشب الطبيعي بمشبك معدني يحفظ الملاحظات والأوراق مرتبة في متناول اليد.",
            "A natural wood tray with a metal clip that keeps notes and papers tidy and within reach.",
        ),
    },
    {
        "slug": "quadrad-pen-holder",
        "name": ("حامل أقلام كوادراد", "Quadrad Pen Holder"),
        "type": "pen-holders",
        "dims": (9, 6, 10),
        "image": "Kent-Quadrad-05-pen-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل أقلام من الخشب الطبيعي يحفظ أدوات الكتابة في متناول اليد بترتيب أنيق.",
            "A natural wood pen holder that keeps writing instruments close at hand.",
        ),
    },
    {
        "slug": "quadrad-tissue-box",
        "name": ("علبة مناديل كوادراد", "Quadrad Tissue Box"),
        "type": "boxes",
        "dims": (Decimal("28.5"), Decimal("16.5"), 7),
        "image": "Kent-Quadrad-06-tissue-box.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "علبة مناديل أنيقة بقاعدة من الخشب الطبيعي تضيف لمسة دافئة إلى المكتب.",
            "An elegant tissue box with a natural wood base that adds a warm touch to the desk.",
        ),
    },
    {
        "slug": "quadrad-letter-holder",
        "name": ("حامل خطابات كوادراد", "Quadrad Letter Holder"),
        "type": "accessories",
        "dims": (20, 10, None),
        "image": "Kent-Quadrad-07-letter-holder.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "حامل خطابات من الخشب الطبيعي بقاعدة أنيقة ينظّم المراسلات على المكتب.",
            "A natural wood letter holder with an elegant base that organizes correspondence on the desk.",
        ),
    },
    {
        "slug": "quadrad-memo-holder",
        "name": ("حامل ورق ملاحظات كوادراد", "Quadrad Memo Holder"),
        "type": "accessories",
        "dims": (12, 12, 5),
        "image": "Kent-Quadrad-08-memo-holder.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "حامل ورق ملاحظات من الخشب الطبيعي يحفظ الأوراق في متناول اليد.",
            "A natural wood memo holder that keeps note paper within easy reach.",
        ),
    },
    {
        "slug": "quadrad-coaster-set",
        "name": ("طقم كوستر كوادراد", "Quadrad Coaster Set"),
        "type": "accessories",
        "dims": (Decimal("10.5"), Decimal("10.5"), 5),
        "image": "Kent-Quadrad-09-coaster-set.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "طقم كوستر بقاعدة جلدية مع حامل من الخشب الطبيعي يحفظه مرتبًا.",
            "A coaster set with leather faces and a natural wood holder that keeps it tidy.",
        ),
    },
    {
        "slug": "quadrad-card-box",
        "name": ("علبة كروت كوادراد", "Quadrad Card Box"),
        "type": "boxes",
        "dims": (Decimal("10.5"), 7, 4),
        "image": "Kent-Quadrad-10-card-box.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "علبة كروت بغطاء من الخشب الطبيعي تحفظ الكروت في متناول اليد بترتيب أنيق.",
            "A card box with a natural wood lid that keeps cards tidy and within reach.",
        ),
    },
    {
        "slug": "quadrad-phone-stand",
        "name": ("حامل موبايل كوادراد", "Quadrad Phone Stand"),
        "type": "accessories",
        "dims": (8, Decimal("8.5"), Decimal("8.5")),
        "image": "Kent-Quadrad-11-phone-stand.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل موبايل من الخشب الطبيعي بزاوية مريحة للعرض.",
            "A natural wood phone stand at a comfortable viewing angle.",
        ),
    },
]

SET = {
    "slug": "quadrad-set",
    "name": ("طقم مكتب كوادراد", "Quadrad Desk Set"),
    "subtitle": ("طقم مكتب ١١ قطعة", "11-piece desk set"),
    "piece_count": 11,
    "image": "Kent-Quadrad-00-set-cover.png",
    "materials": MATERIALS_WOOD_LEATHER,
    "short": (
        "تفاصيل تمنح مكتبك طابعه — طقم مكتبي متكامل من الخشب الطبيعي مع لمسات الجلد "
        "الأسود والمعدن الأنيقة.",
        "Details that give your desk its character — a complete desk set in natural wood with "
        "elegant black leather and metal accents.",
    ),
    "description": (
        "طقم مكتبي متكامل يجمع بين دفء الخشب الطبيعي ولمسات الجلد الأسود والمعدن الأنيقة. "
        "يضم قطعًا متناسقة لتنظيم المستندات وأدوات الكتابة والاحتياجات اليومية، ليمنح مساحة "
        "عملك مظهرًا مرتبًا ويجعل كل ما تحتاج إليه قريبًا منك. ويمكن تخصيص لوحة الاسم بالاسم "
        "أو المنصب أو الشعار.",
        "A complete desk set that brings together the warmth of natural wood and elegant black "
        "leather and metal details. Its coordinated pieces organize documents, writing "
        "instruments and daily essentials, giving your workspace a tidy look and keeping "
        "everything you need within reach. The nameplate can be personalized with a name, title "
        "or emblem.",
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
    help = 'Seed the "طقم مكتب كوادراد" (Quadrad) set, its 11 pieces and components.'

    def add_arguments(self, parser):
        parser.add_argument(
            "--images-dir",
            default=str(Path(settings.BASE_DIR) / "seed" / "images" / IMAGES_SUBDIR),
            help="Folder holding the Kent-Quadrad-*.png photos.",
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
                f"Quadrad seeded: {c['created']} created, {c['updated']} updated, "
                f"{c['unchanged']} unchanged, {c['images']} images, "
                f"{c['components']} set components."
            )
        )
        if self.missing:
            self.stdout.write(self.style.WARNING("Missing image files (skipped):"))
            for path in self.missing:
                self.stdout.write(f"  - {path}")
        if SET_PRICE is None:
            self.stdout.write(
                self.style.WARNING(
                    "Set price is not set yet (show-price off). Put the agreed figure in "
                    "SET_PRICE at the top of this command and re-run with --force, or set it "
                    "in the admin (Pieces -> Quadrad Desk Set)."
                )
            )
        else:
            self.stdout.write(
                f"Set price is published ({SET_PRICE:,} EGP, show-price on, purchasable off)."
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
                "order": 91,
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
            "price_egp": _dec(SET_PRICE),
            "order": 1,
        }
        product, status = upsert(Product, SET["slug"], values, self.force)
        if status == "created" or self.force:
            product.is_full_set = True
            product.is_personalizable = True
            product.is_active = True
            product.track_stock = False
            # Publish the price only once it is known; direct checkout stays off so the
            # high-value set goes through a quote. The admin can turn on "purchasable".
            product.show_price = SET_PRICE is not None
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
