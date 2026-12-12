"""
python manage.py seed_silver_classic [--force]

Idempotent seed of the client set "طقم مكتب سيلفر" (Silver Office Set, brushed
silver aluminium + black leather / black base), its twelve pieces — each with
structured centimetre measurements and a clean, arrow-free studio photo — and the
set components that link them.

This is a BRAND-NEW set, kept fully separate from the older "طقم مكتب فضي"
(``silver-set``): it creates its own ``silver-classic`` finish, ``silver-classic``
collection, twelve ``silver-classic-*`` pieces, the ``silver-classic-set`` product
and its components. Nothing about the existing silver set (or any other set) is
touched. It upserts everything by slug and only fills empty fields, so re-running
it never overwrites anything the admin has edited. ``--force`` resets the seeded
fields (texts, flags, dimensions, relations and the cover) to the values here. It
never deletes a piece's own images.

The price is left empty and hidden on both the set and every piece: the admin sets
the price in the admin and flips "show price" on when ready (same as the other
admin-managed sets).

Photos come from ``backend/seed/images/Kent-Silver-Classic/`` (the clean versions,
with the measurement arrows stripped out — the sizes live in the structured fields
and the site writes them as text under each piece).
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

IMAGES_SUBDIR = Path("Kent-Silver-Classic")

FINISH = {
    "slug": "silver-classic",
    "name_ar": "سيلفر + أسود",
    "name_en": "Silver + Black",
    "swatch_hex": "#BFC3C8",
    "order": 98,
}

COLLECTION = {
    "slug": "silver-classic",
    "name_ar": "سيلفر",
    "name_en": "Silver",
    "descriptor_ar": "طقم مكتب سيلفر من الألومنيوم المصقول مع لمسات الجلد الأسود",
    "descriptor_en": "The Silver desk set in brushed aluminium with black leather accents",
    "story_ar": (
        "طقم مكتب سيلفر يجمع أدوات المكتب الأساسية في تكوين واحد متناسق من الألومنيوم الفضي "
        "المصقول مع لمسات من الجلد الأسود، بخطوط عصرية تمنح المكتب حضورًا أنيقًا ومنظمًا."
    ),
    "story_en": (
        "The Silver desk set brings the essential desk pieces together in one coordinated "
        "composition of brushed silver aluminium with black leather accents — modern lines that "
        "give the desk an elegant, orderly presence."
    ),
    "order": 12,
}

CARE_AR = (
    "يُنظّف بقطعة قماش ناعمة وجافة، ويُحفظ بعيدًا عن أشعة الشمس المباشرة ومصادر الحرارة والرطوبة."
)
CARE_EN = "Wipe with a soft, dry cloth. Keep away from direct sunlight, heat and humidity."

MATERIALS_METAL = ("ألومنيوم فضي", "Brushed silver aluminium")
MATERIALS_METAL_LEATHER = (
    "ألومنيوم فضي مع جلد أسود",
    "Brushed silver aluminium with black leather",
)
MATERIALS_METAL_BLACK = (
    "ألومنيوم فضي مع قاعدة سوداء",
    "Brushed silver aluminium with a black base",
)
MATERIALS_METAL_PLATE = (
    "ألومنيوم فضي مع لوحة معدنية",
    "Brushed silver aluminium with a metal plate",
)

# slug · (ar, en) · product-type slug · (L, W, H) in cm (None = omit) · image file · materials
#   · (short_ar, short_en) · personalizable
PIECES = [
    {
        "slug": "silver-classic-desk-pad",
        "name": ("دسك باد سيلفر", "Silver Desk Pad"),
        "type": "desk-pads",
        "dims": (59, 40, None),
        "image": "Kent-SilverClassic-01-desk-pad.png",
        "materials": MATERIALS_METAL_LEATHER,
        "short": (
            "سطح كتابة فاخر بسطح جلد أسود وحافتين فضيتين يحمي المكتب ويمنحه حضورًا منظمًا.",
            "A fine writing surface with a black leather top and silver end rails that protects the "
            "desk and keeps it tidy.",
        ),
    },
    {
        "slug": "silver-classic-nameplate",
        "name": ("حامل لوحة اسم سيلفر", "Silver Nameplate Holder"),
        "type": "nameplates",
        "dims": (40, None, 7),
        "image": "Kent-SilverClassic-02-nameplate.png",
        "materials": MATERIALS_METAL_PLATE,
        "short": (
            "حامل لوحة اسم سيلفر مع لوحة معدنية يعرّف بصاحب المكتب بحضور رسمي أنيق.",
            "A silver nameplate holder with a metal plate that introduces the office holder with "
            "formal elegance.",
        ),
        "personalizable": True,
    },
    {
        "slug": "silver-classic-document-tray",
        "name": ("صينية أوراق سيلفر", "Silver Document Tray"),
        "type": "trays-files",
        "dims": (30, 22.5, 10),
        "image": "Kent-SilverClassic-03-document-tray.png",
        "materials": MATERIALS_METAL_BLACK,
        "short": (
            "صينية أوراق بطابقين بقاعدة سوداء ودعامات فضية تنظّم الأوراق والملفات على المكتب.",
            "A two-tier document tray with a black base and silver supports that organizes papers "
            "and files.",
        ),
    },
    {
        "slug": "silver-classic-pen-holder",
        "name": ("حامل أقلام سيلفر", "Silver Pen Holder"),
        "type": "pen-holders",
        "dims": (9, 6, 10),
        "image": "Kent-SilverClassic-04-pen-holder.png",
        "materials": MATERIALS_METAL_BLACK,
        "short": (
            "حامل أقلام سيلفر يحفظ أدوات الكتابة في متناول اليد.",
            "A silver pen holder that keeps writing instruments close at hand.",
        ),
    },
    {
        "slug": "silver-classic-tissue-box",
        "name": ("علبة مناديل سيلفر", "Silver Tissue Box"),
        "type": "boxes",
        "dims": (28.5, 16.5, 7),
        "image": "Kent-SilverClassic-05-tissue-box.png",
        "materials": MATERIALS_METAL_LEATHER,
        "short": (
            "علبة مناديل أنيقة بقاعدة فضية وغطاء جلد أسود تضيف لمسة راقية إلى المكتب.",
            "An elegant tissue box with a silver base and a black leather lid that adds a refined "
            "touch to the desk.",
        ),
    },
    {
        "slug": "silver-classic-phone-stand",
        "name": ("حامل موبايل سيلفر", "Silver Phone Stand"),
        "type": "accessories",
        "dims": (8.5, 8, 8.5),
        "image": "Kent-SilverClassic-06-phone-stand.png",
        "materials": MATERIALS_METAL_BLACK,
        "short": (
            "حامل موبايل سيلفر على قاعدة سوداء بزاوية مريحة للعرض.",
            "A silver phone stand on a black base at a comfortable viewing angle.",
        ),
    },
    {
        "slug": "silver-classic-letter-holder",
        "name": ("حامل خطابات سيلفر", "Silver Letter Holder"),
        "type": "accessories",
        "dims": (20, 10, None),
        "image": "Kent-SilverClassic-07-letter-holder.png",
        "materials": MATERIALS_METAL_BLACK,
        "short": (
            "حامل خطابات سيلفر على قاعدة سوداء يرتّب المظاريف في أناقة.",
            "A silver letter holder on a black base that keeps mail neatly arranged.",
        ),
    },
    {
        "slug": "silver-classic-memo-holder",
        "name": ("حامل ورق ملاحظات سيلفر", "Silver Memo Holder"),
        "type": "accessories",
        "dims": (12, 12, 5),
        "image": "Kent-SilverClassic-08-memo-holder.png",
        "materials": MATERIALS_METAL_LEATHER,
        "short": (
            "حامل ورق ملاحظات سيلفر ببطانة جلد أسود يحفظ أوراق التدوين في متناول اليد.",
            "A silver memo holder with a black leather lining that keeps note paper within reach.",
        ),
    },
    {
        "slug": "silver-classic-note-holder",
        "name": ("حامل نوتة مكتبية سيلفر", "Silver Desk Note Holder"),
        "type": "accessories",
        "dims": (25, 20.5, 6),
        "image": "Kent-SilverClassic-09-note-holder.png",
        "materials": MATERIALS_METAL_BLACK,
        "short": (
            "حامل نوتة مكتبية سيلفر بمشبك معدني لتثبيت أوراق التدوين اليومية.",
            "A silver desk note holder with a metal clip to hold the day's note paper.",
        ),
    },
    {
        "slug": "silver-classic-coaster-set",
        "name": ("طقم كوستر سيلفر", "Silver Coaster Set"),
        "type": "accessories",
        "dims": (10, 10, 5),
        "image": "Kent-SilverClassic-10-coaster-set.png",
        "materials": MATERIALS_METAL_LEATHER,
        "short": (
            "طقم كوستر من الجلد الأسود مع حامل سيلفر يحفظه مرتبًا.",
            "A black leather coaster set with a silver holder that keeps it tidy.",
        ),
    },
    {
        "slug": "silver-classic-card-box",
        "name": ("علبة كروت سيلفر", "Silver Card Box"),
        "type": "boxes",
        "dims": (10.5, 7, 5.5),
        "image": "Kent-SilverClassic-11-card-box.png",
        "materials": MATERIALS_METAL_BLACK,
        "short": (
            "علبة كروت بقاعدة سوداء وغطاء فضي وفتحة أمامية لسحب بطاقات العمل بسهولة.",
            "A card box with a black base, a silver lid and a front slot to dispense business "
            "cards with ease.",
        ),
    },
    {
        "slug": "silver-classic-letter-opener",
        "name": ("فتّاحة خطابات سيلفر", "Silver Letter Opener"),
        "type": "accessories",
        "dims": (None, None, None),
        "image": "Kent-SilverClassic-12-letter-opener.png",
        "materials": MATERIALS_METAL,
        "short": (
            "فتّاحة خطابات بمقبض فضي ونصل معدني لامع لفتح المظاريف في أناقة.",
            "A letter opener with a silver handle and a polished metal blade for opening mail with "
            "elegance.",
        ),
    },
]

SET = {
    "slug": "silver-classic-set",
    "name": ("طقم مكتب سيلفر", "Silver Office Set"),
    "subtitle": ("طقم مكتب ١٢ قطعة", "12-piece desk set"),
    "piece_count": 12,
    "image": "Kent-SilverClassic-00-set-cover.png",
    "materials": MATERIALS_METAL_LEATHER,
    "short": (
        "تفاصيل تمنح مكتبك طابعه — طقم مكتبي متكامل من الألومنيوم الفضي المصقول ولمسات الجلد "
        "الأسود الأنيقة.",
        "Details that give your desk its character — a complete desk set in brushed silver "
        "aluminium with elegant black leather accents.",
    ),
    "description": (
        "طقم مكتب سيلفر يجمع بين بريق الألومنيوم المصقول ولمسات الجلد الأسود الأنيقة. يضم اثنتي "
        "عشرة قطعة متناسقة لتنظيم المستندات وأدوات الكتابة والاحتياجات اليومية، ليمنح مساحة عملك "
        "مظهرًا مرتبًا ويجعل كل ما تحتاج إليه قريبًا منك. ويمكن تخصيص لوحة الاسم بالاسم أو المنصب "
        "أو الشعار."
    ),
}
SET_DESC_EN = (
    "The Silver office set brings together the shine of brushed aluminium and elegant black "
    "leather details. Its twelve coordinated pieces organize documents, writing instruments and "
    "daily essentials, giving your workspace a tidy look and keeping everything you need within "
    "reach. The nameplate can be personalized with a name, title or emblem."
)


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
    help = 'Seed the "طقم مكتب سيلفر" (Silver Classic) set, its 12 pieces and components.'

    def add_arguments(self, parser):
        parser.add_argument(
            "--images-dir",
            default=str(Path(settings.BASE_DIR) / "seed" / "images" / IMAGES_SUBDIR),
            help="Folder holding the Kent-SilverClassic-*.png photos.",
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
                f"Silver Classic seeded: {c['created']} created, {c['updated']} updated, "
                f"{c['unchanged']} unchanged, {c['images']} images, "
                f"{c['components']} set components."
            )
        )
        if self.missing:
            self.stdout.write(self.style.WARNING("Missing image files (skipped):"))
            for path in self.missing:
                self.stdout.write(f"  - {path}")
        self.stdout.write(
            "Price is left empty and hidden on the set and every piece. Set the price in "
            "Admin -> Sets (and Admin -> Pieces) and turn show-price on when ready."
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
            obj.save(update_fields=["is_active", "updated_at"])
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
        desc_ar = SET["description"]
        mat_ar, mat_en = SET["materials"]
        values = {
            "name_ar": name_ar,
            "name_en": name_en,
            "subtitle_ar": sub_ar,
            "subtitle_en": sub_en,
            "short_description_ar": short_ar,
            "short_description_en": short_en,
            "description_ar": desc_ar,
            "description_en": SET_DESC_EN,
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
            # Price controlled by the admin: leave it empty and hidden until they set it.
            product.show_price = False
            product.is_purchasable = False
            product.save()
        self._track(status)

        if self.force or not product.finishes.exists():
            product.finishes.set([finish])

        # Card photo: the home grid and the set hero lead with this — the full-set image.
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
