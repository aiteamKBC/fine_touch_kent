"""
python manage.py seed_lilac [--force]

Idempotent seed of the client set "طقم مكتب ليلك - أسود" (Lilac, black) — a glossy
black wooden desk set of twelve pieces with black leather detailing, plus the set
components that link them.

It upserts everything by slug and only fills empty fields, so it never touches the
other collections or anything the admin has already edited. ``--force`` resets the
seeded fields to the values here; it never deletes images.

Measurements: the client's photos for this set came without sizes, so every piece
is seeded with empty dimensions (the site shows "—"). Add the real sizes later from
the admin (Pieces) and they will render as text under each piece.

Prices are left empty on purpose and ``show_price`` is off on the set and every
piece: the admin sets the price, availability and purchasability later, and can
replace or remove any photo from the admin.

Photos come from ``backend/seed/images/Kent-Lilac/`` (clean studio shots on a pure
white background). The listing surfaces tint them to the ivory tile tone via CSS
``mix-blend-mode: multiply``, so no colour is baked into the images.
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

IMAGES_SUBDIR = Path("Kent-Lilac")

FINISH = {
    "slug": "lilac-black",
    "name_ar": "ليلك أسود",
    "name_en": "Lilac Black",
    "swatch_hex": "#121212",
    "order": 100,
}

COLLECTION = {
    "slug": "lilac",
    "name_ar": "ليلك",
    "name_en": "Lilac",
    "descriptor_ar": "طقم مكتب كامل باللون الأسود اللامع مع جلد أسود",
    "descriptor_en": "A complete desk set in glossy black with black leather",
    "story_ar": (
        "طقم مكتب ليلك يجمع أدوات المكتب الأساسية في تكوين واحد متناسق باللون الأسود اللامع "
        "مع تفاصيل جلدية سوداء ولمسات معدنية، بخطوط هادئة تمنح المكتب حضورًا رسميًا ومنظمًا."
    ),
    "story_en": (
        "The Lilac set brings the essential desk pieces together in one coordinated "
        "composition of glossy black with black leather detailing and metal touches — "
        "quiet lines that give the desk a formal, orderly presence."
    ),
    "order": 14,
}

CARE_AR = (
    "يُنظّف بقطعة قماش ناعمة وجافة، ويُحفظ بعيدًا عن أشعة الشمس المباشرة ومصادر الحرارة والرطوبة."
)
CARE_EN = "Wipe with a soft, dry cloth. Keep away from direct sunlight, heat and humidity."

MATERIALS_WOOD = ("خشب أسود", "Black wood")
MATERIALS_WOOD_LEATHER = ("خشب أسود مع جلد أسود", "Black wood with black leather")
MATERIALS_WOOD_METAL = ("خشب أسود ومعدن", "Black wood and metal")
MATERIALS_METAL_WOOD = ("معدن وخشب أسود", "Metal and black wood")

# Twelve pieces, in display order. dims = (length, width, height) in cm; None = omitted.
# The client's photos came without sizes, so every piece is seeded with empty dims.
PIECES = [
    {
        "slug": "lilac-desk-pad",
        "name": ("قاعدة مكتب جلدية ليلك", "Lilac Leather Desk Pad"),
        "type": "desk-pads",
        "dims": (None, None, None),
        "image": "Kent-Lilac-01-desk-pad.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "قاعدة مكتب جلدية سوداء بحافة خشبية وحياكة ظاهرة تحمي سطح المكتب وتمنحه حضورًا منظمًا.",
            "A black leather desk pad with a wooden edge and visible stitching that protects the desk and keeps it tidy.",
        ),
    },
    {
        "slug": "lilac-nameplate",
        "name": ("حامل لوحة اسم ليلك", "Lilac Nameplate Holder"),
        "type": "nameplates",
        "dims": (None, None, None),
        "image": "Kent-Lilac-02-nameplate.png",
        "materials": MATERIALS_WOOD_METAL,
        "short": (
            "حامل لوحة اسم باللون الأسود بحاملين معدنيين يعرّف بصاحب المكتب بحضور رسمي أنيق.",
            "A black nameplate holder with two metal posts that introduces the office holder with formal elegance.",
        ),
        "personalizable": True,
    },
    {
        "slug": "lilac-document-tray",
        "name": ("درج مستندات مزدوج ليلك", "Lilac Document Tray"),
        "type": "trays-files",
        "dims": (None, None, None),
        "image": "Kent-Lilac-03-document-tray.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "درج مستندات من طبقتين باللون الأسود ينظّم الأوراق والملفات في متناول اليد.",
            "A two-tier black document tray that organizes papers and files within reach.",
        ),
    },
    {
        "slug": "lilac-note-holder",
        "name": ("حامل ملاحظات ليلك", "Lilac Note Holder"),
        "type": "accessories",
        "dims": (None, None, None),
        "image": "Kent-Lilac-04-note-holder.png",
        "materials": MATERIALS_WOOD_METAL,
        "short": (
            "حامل ملاحظات باللون الأسود بسطح مائل ومشبكين معدنيين يثبّتان الأوراق في متناول اليد.",
            "A black note holder with a sloped surface and two metal clips that keep notes within reach.",
        ),
    },
    {
        "slug": "lilac-pen-holder",
        "name": ("حامل أقلام ليلك", "Lilac Pen Holder"),
        "type": "pen-holders",
        "dims": (None, None, None),
        "image": "Kent-Lilac-05-pen-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل أقلام مربّع باللون الأسود يحفظ أدوات الكتابة في متناول اليد بترتيب أنيق.",
            "A square black pen holder that keeps writing instruments close at hand.",
        ),
    },
    {
        "slug": "lilac-tissue-box",
        "name": ("علبة مناديل ليلك", "Lilac Tissue Box"),
        "type": "boxes",
        "dims": (None, None, None),
        "image": "Kent-Lilac-06-tissue-box.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "علبة مناديل أنيقة باللون الأسود بغطاء جلدي تضيف لمسة راقية إلى المكتب.",
            "An elegant black tissue box with a leather top that adds a refined touch to the desk.",
        ),
    },
    {
        "slug": "lilac-pen-stand",
        "name": ("حامل قلم ليلك", "Lilac Pen Stand"),
        "type": "pen-holders",
        "dims": (None, None, None),
        "image": "Kent-Lilac-07-pen-stand.png",
        "materials": MATERIALS_WOOD_METAL,
        "short": (
            "حامل قلم باللون الأسود على قاعدة متدرجة بقلم معدني وحامل جانبي أنيق.",
            "A black pen stand on a stepped base with a metal pen and a neat side rest.",
        ),
    },
    {
        "slug": "lilac-phone-stand",
        "name": ("حامل موبايل ليلك", "Lilac Phone Stand"),
        "type": "accessories",
        "dims": (None, None, None),
        "image": "Kent-Lilac-08-phone-stand.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "حامل موبايل باللون الأسود بمسند خلفي وزاوية مريحة للعرض والشحن.",
            "A black phone stand with an upright back at a comfortable angle for viewing and charging.",
        ),
    },
    {
        "slug": "lilac-coaster-set",
        "name": ("طقم كوستر ليلك", "Lilac Coaster Set"),
        "type": "accessories",
        "dims": (None, None, None),
        "image": "Kent-Lilac-09-coaster-set.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "طقم كوستر باللون الأسود في حامل مربّع أنيق يحفظه مرتبًا على المكتب.",
            "A black coaster set in a neat square holder that keeps it tidy on the desk.",
        ),
    },
    {
        "slug": "lilac-card-box",
        "name": ("علبة كروت بغطاء ليلك", "Lilac Card Box"),
        "type": "boxes",
        "dims": (None, None, None),
        "image": "Kent-Lilac-10-card-box.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "علبة كروت مربّعة باللون الأسود بغطاء منفصل ترتّب الكروت والملاحظات في متناول اليد.",
            "A square black card box with a separate lid that organizes cards and notes within reach.",
        ),
    },
    {
        "slug": "lilac-stamp-box",
        "name": ("علبة أختام ليلك", "Lilac Stamp Box"),
        "type": "boxes",
        "dims": (None, None, None),
        "image": "Kent-Lilac-11-stamp-box.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "علبة أختام باللون الأسود بغطاء جلدي تحفظ الأختام مرتبة وفي متناول اليد.",
            "A black stamp box with a leather top that keeps stamps tidy and within reach.",
        ),
    },
    {
        "slug": "lilac-letter-opener",
        "name": ("فتاحة خطابات ليلك", "Lilac Letter Opener"),
        "type": "accessories",
        "dims": (None, None, None),
        "image": "Kent-Lilac-12-letter-opener.png",
        "materials": MATERIALS_METAL_WOOD,
        "short": (
            "فتاحة خطابات بنصل معدني ومقبض أسود تكمل الطقم بلمسة كلاسيكية.",
            "A letter opener with a metal blade and a black handle that completes the set.",
        ),
    },
]

SET = {
    "slug": "lilac-set",
    "name": ("طقم مكتب ليلك", "Lilac Office Set"),
    "subtitle": ("طقم مكتب ١٢ قطعة", "12-piece desk set"),
    "piece_count": 12,
    "image": "Kent-Lilac-00-set-cover.png",
    "materials": MATERIALS_WOOD_LEATHER,
    "short": (
        "طقم مكتب متكامل من اثنتي عشرة قطعة باللون الأسود اللامع مع جلد أسود — "
        "تفاصيل متناسقة تمنح مكتبك طابعًا رسميًا ومنظمًا.",
        "A complete twelve-piece desk set in glossy black with black leather — "
        "coordinated details that give your desk a formal, orderly character.",
    ),
    "description": (
        "طقم مكتب ليلك طقم متكامل يجمع أدوات المكتب الأساسية في تكوين واحد متناسق باللون "
        "الأسود اللامع مع تفاصيل جلدية سوداء ولمسات معدنية أنيقة. يضم اثنتي عشرة قطعة لتنظيم "
        "المستندات وأدوات الكتابة والاحتياجات اليومية، إلى جانب حامل لوحة اسم يمكن تخصيصه "
        "بالاسم أو المنصب أو الشعار، ليمنح مساحة عملك مظهرًا مرتبًا وحضورًا رسميًا.",
        "The Lilac office set is a complete composition that brings the essential desk "
        "pieces together in coordinated glossy black with black leather detailing and "
        "elegant metal accents. Its twelve pieces organize documents, writing instruments "
        "and daily essentials — alongside a nameplate holder that can be personalized with "
        "a name, title or emblem — giving your workspace a tidy look and a formal presence.",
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
    help = 'Seed the "طقم مكتب ليلك" (Lilac, black) set, its 12 pieces and components.'

    def add_arguments(self, parser):
        parser.add_argument(
            "--images-dir",
            default=str(Path(settings.BASE_DIR) / "seed" / "images" / IMAGES_SUBDIR),
            help="Folder holding the Kent-Lilac-*.png photos.",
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
                f"Lilac seeded: {c['created']} created, {c['updated']} updated, "
                f"{c['unchanged']} unchanged, {c['images']} images, "
                f"{c['components']} set components."
            )
        )
        if self.missing:
            self.stdout.write(self.style.WARNING("Missing image files (skipped):"))
            for path in self.missing:
                self.stdout.write(f"  - {path}")
        self.stdout.write(
            "Dimensions are empty on every piece (no sizes were supplied) - add them "
            "from the admin (Pieces) and they will show as text under each piece."
        )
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
