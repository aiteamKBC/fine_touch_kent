"""
python manage.py seed_lilac_brown [--force]

Idempotent seed of the client set "طقم مكتب ليلك - بني" (Lilac Brown Office
Set) - a warm brown wooden desk set of twelve pieces with black leather and
black bases, each with structured centimetre measurements and a clean,
arrow-free studio photo, plus the set components that link them. The twelve
pieces match the composition of the existing (black) lilac-set, so the two sets
can be compared side-by-side in the admin.

The set is available BOTH with and without a desk clock - the pen-stand piece
(piece 7, 21 x 10 x 11 cm) has a wood face that can optionally hold a round
clock insert. That choice is recorded in the set's description and in the
pen-stand piece's short description, so the admin can offer either version.

This command upserts everything by slug and only fills empty fields, so it
never touches the other collections (including the existing black "lilac"
collection) or anything the admin has already edited. ``--force`` resets the
seeded fields to the values here; it never deletes images.

Prices are left empty on purpose and ``show_price`` is off on the set and every
piece: the admin sets the price, availability and purchasability later, and
can replace or remove any photo from the admin.

Photos come from ``backend/seed/images/Kent-Lilac-Brown/`` (the clean versions,
without the measurement arrows - the sizes live in the structured fields and
the site writes them as text under each piece). The set cover and every piece
sit on a pure-white background; the listing surfaces tint them to the ivory
tile tone via CSS ``mix-blend-mode: multiply``, so no colour is baked into the
images.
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

IMAGES_SUBDIR = Path("Kent-Lilac-Brown")

FINISH = {
    "slug": "lilac-brown",
    "name_ar": "ليلك بني",
    "name_en": "Lilac Brown",
    "swatch_hex": "#6E2D1F",
    "order": 101,
}

COLLECTION = {
    "slug": "lilac-brown",
    "name_ar": "ليلك بني",
    "name_en": "Lilac Brown",
    "descriptor_ar": "طقم مكتب ليلك باللون البني مع لمسات الجلد الأسود",
    "descriptor_en": "The Lilac desk set in brown wood with black leather accents",
    "story_ar": (
        "طقم مكتب ليلك باللون البني يجمع أدوات المكتب الأساسية في تكوين واحد متناسق "
        "من الخشب البني الدافئ مع لمسات من الجلد الأسود، بخطوط هادئة تمنح المكتب حضوراً "
        "رسمياً ومنظماً."
    ),
    "story_en": (
        "The Lilac desk set in brown brings the essential desk pieces together in one "
        "coordinated composition of warm brown wood with black leather accents - quiet "
        "lines that give the desk a formal, orderly presence."
    ),
    "order": 15,
}

CARE_AR = (
    "يُنظّف بقطعة قماش ناعمة وجافة، ويُحفظ بعيداً عن أشعة الشمس المباشرة ومصادر الحرارة والرطوبة."
)
CARE_EN = "Wipe with a soft, dry cloth. Keep away from direct sunlight, heat and humidity."

MATERIALS_WOOD = ("خشب بني", "Brown wood")
MATERIALS_WOOD_LEATHER = ("خشب بني مع جلد أسود", "Brown wood with black leather")
MATERIALS_WOOD_PLATE = ("خشب بني مع لوحة معدنية", "Brown wood with a metal plate")
MATERIALS_WOOD_METAL = ("خشب بني ومعدن", "Brown wood and metal")
MATERIALS_WOOD_STEEL = ("خشب بني ونصل معدني", "Brown wood with a steel blade")

# Twelve pieces, in display order (matches the existing black lilac-set).
# dims = (length, width, height) in cm; None = omitted.
PIECES = [
    {
        "slug": "lilac-brown-desk-pad",
        "name": ("دسك باد ليلك بني", "Lilac Brown Desk Pad"),
        "type": "desk-pads",
        "dims": (59, 41, None),
        "image": "Kent-LilacBrown-01-desk-pad.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "سطح كتابة فاخر بسطح جلد أسود وحافة علوية بنية تحمي المكتب وتمنحه حضوراً منظماً.",
            "A fine writing surface with a black leather top and a brown wood bar that protects "
            "the desk and keeps it tidy.",
        ),
    },
    {
        "slug": "lilac-brown-nameplate",
        "name": ("حامل لوحة اسم ليلك بني", "Lilac Brown Nameplate Holder"),
        "type": "nameplates",
        "dims": (45, Decimal("13.5"), 15),
        "image": "Kent-LilacBrown-02-nameplate.png",
        "materials": MATERIALS_WOOD_PLATE,
        "short": (
            "حامل لوحة اسم باللون البني بقاعدة خشبية وحاملين معدنيين يعرّف بصاحب المكتب بحضور رسمي أنيق.",
            "A brown nameplate holder with a wood base and two metal posts that introduces the "
            "office holder with formal elegance.",
        ),
        "personalizable": True,
    },
    {
        "slug": "lilac-brown-document-tray",
        "name": ("صينية أوراق ليلك بني", "Lilac Brown Document Tray"),
        "type": "trays-files",
        "dims": (32, 26, 13),
        "image": "Kent-LilacBrown-03-document-tray.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "صينية أوراق بطابقين من الخشب البني مع سطح جلد أسود تنظّم الأوراق والملفات على المكتب.",
            "A two-tier brown document tray with black leather tops that organizes papers and "
            "files on the desk.",
        ),
    },
    {
        "slug": "lilac-brown-note-holder",
        "name": ("حامل نوتة مكتبية ليلك بني", "Lilac Brown Desk Note Holder"),
        "type": "accessories",
        "dims": (24, 27, 7),
        "image": "Kent-LilacBrown-04-note-holder.png",
        "materials": MATERIALS_WOOD_METAL,
        "short": (
            "حامل نوتة مكتبية باللون البني مع حلقة نحاسية تثبّت أوراق التدوين اليومية.",
            "A brown desk note holder with a brass loop that keeps the day's note paper in place.",
        ),
    },
    {
        "slug": "lilac-brown-pen-holder",
        "name": ("حامل أقلام ليلك بني", "Lilac Brown Pen Holder"),
        "type": "pen-holders",
        "dims": (9, 9, 12),
        "image": "Kent-LilacBrown-05-pen-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل أقلام مربع باللون البني يحفظ أدوات الكتابة في متناول اليد.",
            "A square brown pen holder that keeps writing instruments close at hand.",
        ),
    },
    {
        "slug": "lilac-brown-tissue-box",
        "name": ("علبة مناديل ليلك بني", "Lilac Brown Tissue Box"),
        "type": "boxes",
        "dims": (29, 16, Decimal("8.5")),
        "image": "Kent-LilacBrown-06-tissue-box.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "علبة مناديل أنيقة باللون البني بفتحة علوية تضيف لمسة راقية إلى المكتب.",
            "An elegant brown tissue box with a top slot that adds a refined touch to the desk.",
        ),
    },
    {
        "slug": "lilac-brown-pen-stand",
        "name": ("حامل قلم وبطاقات ليلك بني", "Lilac Brown Pen & Card Stand"),
        "type": "pen-holders",
        "dims": (21, 10, 11),
        "image": "Kent-LilacBrown-07-pen-stand.png",
        "materials": MATERIALS_WOOD_METAL,
        "short": (
            "حامل قلم وبطاقات باللون البني بفتحة لعرض البطاقات أو الملاحظات - "
            "متاح بساعة مكتب صغيرة مدمجة أو بدونها.",
            "A brown pen and card stand with a display slot for business cards or notes - "
            "available with a small embedded desk clock or without one.",
        ),
    },
    {
        "slug": "lilac-brown-phone-stand",
        "name": ("حامل موبايل ليلك بني", "Lilac Brown Phone Stand"),
        "type": "accessories",
        "dims": (11, 10, Decimal("14.5")),
        "image": "Kent-LilacBrown-08-phone-stand.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "حامل موبايل باللون البني بسند جلدي أسود بزاوية مريحة للعرض والشحن.",
            "A brown phone stand with a black leather backrest at a comfortable angle for "
            "viewing and charging.",
        ),
    },
    {
        "slug": "lilac-brown-coaster-set",
        "name": ("طقم كوستر ليلك بني", "Lilac Brown Coaster Set"),
        "type": "accessories",
        "dims": (14, 12, Decimal("5.5")),
        "image": "Kent-LilacBrown-09-coaster-set.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "طقم كوستر جلدي أسود مع حامل خشبي باللون البني يحفظه مرتباً على المكتب.",
            "A black leather coaster set with a brown wooden holder that keeps it tidy on "
            "the desk.",
        ),
    },
    {
        "slug": "lilac-brown-card-box",
        "name": ("حامل بطاقات ليلك بني", "Lilac Brown Card Box"),
        "type": "boxes",
        "dims": (16, Decimal("15.5"), Decimal("5.5")),
        "image": "Kent-LilacBrown-10-card-box.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "علبة بطاقات مفتوحة باللون البني بفتحة أمامية تسحب البطاقة بسهولة.",
            "An open brown card box with a front notch that makes a card easy to pull out.",
        ),
    },
    {
        "slug": "lilac-brown-stamp-box",
        "name": ("علبة ختم ليلك بني", "Lilac Brown Stamp Box"),
        "type": "boxes",
        "dims": (Decimal("13.5"), Decimal("9.5"), Decimal("7.5")),
        "image": "Kent-LilacBrown-11-stamp-box.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "علبة ختم باللون البني بغطاء محكم تحفظ الختم في مكانه على المكتب.",
            "A brown stamp box with a snug lid that keeps the stamp in its place on the desk.",
        ),
    },
    {
        "slug": "lilac-brown-letter-opener",
        "name": ("فتاحة خطابات ليلك بني", "Lilac Brown Letter Opener"),
        "type": "accessories",
        "dims": (18, Decimal("2.5"), None),
        "image": "Kent-LilacBrown-12-letter-opener.png",
        "materials": MATERIALS_WOOD_STEEL,
        "short": (
            "فتاحة خطابات بنصل معدني ومقبض خشبي باللون البني تفتح المظاريف بأناقة.",
            "A letter opener with a steel blade and a brown wooden handle that opens envelopes "
            "with elegance.",
        ),
    },
]

SET = {
    "slug": "lilac-brown-set",
    "name": ("طقم مكتب ليلك - بني", "Lilac Brown Office Set"),
    "subtitle": (
        "طقم مكتب ١٢ قطعة - متاح بساعة أو بدون ساعة",
        "12-piece desk set - available with or without a clock",
    ),
    "piece_count": 12,
    "image": "Kent-LilacBrown-00-set-cover.png",
    "materials": MATERIALS_WOOD_LEATHER,
    "short": (
        "تفاصيل تمنح مكتبك طابعه - طقم مكتبي متكامل من اثنتي عشرة قطعة باللون البني "
        "ولمسات الجلد الأسود. متاح بساعة مكتب أو بدونها.",
        "Details that give your desk its character - a complete twelve-piece desk set in brown "
        "wood with black leather accents. Available with or without a desk clock.",
    ),
    "description": (
        "طقم مكتب ليلك باللون البني يجمع بين دفء الخشب البني ولمسات الجلد الأسود الأنيقة. "
        "يضم اثنتي عشرة قطعة متناسقة لتنظيم المستندات وأدوات الكتابة والاحتياجات اليومية، "
        "ليمنح مساحة عملك مظهراً مرتباً ويجعل كل ما تحتاج إليه قريباً منك. "
        "الطقم متاح في نسختين: مع ساعة مكتب صغيرة مدمجة في حامل القلم والبطاقات، "
        "أو بدونها - اختر النسخة التي تناسبك. ويمكن تخصيص لوحة الاسم بالاسم أو المنصب أو الشعار.",
        "The Lilac brown office set brings together the warmth of brown wood and elegant black "
        "leather details. Its twelve coordinated pieces organize documents, writing instruments "
        "and daily essentials, giving your workspace a tidy look and keeping everything you "
        "need within reach. The set is available in two versions: with a small desk clock "
        "embedded in the pen and card stand, or without one - choose the version that suits "
        "you. The nameplate can be personalized with a name, title or emblem.",
    ),
}


def _dec(value):
    if value is None:
        return None
    return value if isinstance(value, Decimal) else Decimal(str(value))


def upsert(model, slug, values, force):
    """Create by slug, or fill empty fields (all fields with --force).

    Returns ``(obj, status)``.
    """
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
    help = 'Seed the "طقم مكتب ليلك - بني" (Lilac Brown) set, its 12 pieces and components.'

    def add_arguments(self, parser):
        parser.add_argument(
            "--images-dir",
            default=str(Path(settings.BASE_DIR) / "seed" / "images" / IMAGES_SUBDIR),
            help="Folder holding the Kent-LilacBrown-*.png photos.",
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
                f"Lilac Brown seeded: {c['created']} created, {c['updated']} updated, "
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
        self.stdout.write(
            "Clock option: the set can be sold WITH or WITHOUT a small desk clock "
            "(embedded in the pen & card stand). The note sits in the set and pen-stand "
            "descriptions - the admin can list two variants or sell it with a toggle."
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

        # Card photo: the home grid and the set hero lead with this.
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
            alt_ar=f"{name_ar} - {finish.name_ar}",
            alt_en=f"{name_en} - {finish.name_en}",
        )
        with source.open("rb") as fh:
            image.image.save(source.name, File(fh), save=False)
        image.save()
        self.counts["images"] += 1
