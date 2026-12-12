"""
python manage.py seed_doba [--force]

Idempotent seed of the client set "طقم مكتب دوبا" (Doba Office Set) — a glossy
black wooden desk set of eleven pieces, each with structured centimetre
measurements and a clean, arrow-free studio photo, plus the set components that
link them. It is the same eleven-piece composition as Trust, in glossy black.

It upserts everything by slug and only fills empty fields, so it never touches the
other collections (brown-walnut / linora / trust / silver / trust-black /
trust-brown / refinado / green) or anything the admin has already edited.
``--force`` resets the seeded fields to the values here; it never deletes images.

Prices are left empty on purpose and ``show_price`` is off on the set and every
piece: the admin sets the price, availability and purchasability later, and can
replace or remove any photo from the admin.

Photos come from ``backend/seed/images/Kent-Doba/`` (the clean versions, without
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

IMAGES_SUBDIR = Path("Kent-Doba")

FINISH = {
    "slug": "doba-black",
    "name_ar": "دوبا أسود",
    "name_en": "Doba Black",
    "swatch_hex": "#101010",
    "order": 97,
}

COLLECTION = {
    "slug": "doba",
    "name_ar": "دوبا",
    "name_en": "Doba",
    "descriptor_ar": "طقم مكتب دوبا باللون الأسود اللامع مع لمسات الجلد الأسود",
    "descriptor_en": "The Doba desk set in glossy black with black leather accents",
    "story_ar": (
        "طقم مكتب دوبا يجمع أدوات المكتب الأساسية في تكوين واحد متناسق باللون الأسود "
        "اللامع مع لمسات من الجلد الأسود، بخطوط هادئة تمنح المكتب حضورًا رسميًا ومنظمًا."
    ),
    "story_en": (
        "The Doba desk set brings the essential desk pieces together in one coordinated "
        "composition of glossy black with black leather accents — quiet lines that give the "
        "desk a formal, orderly presence."
    ),
    "order": 11,
}

CARE_AR = (
    "يُنظّف بقطعة قماش ناعمة وجافة، ويُحفظ بعيدًا عن أشعة الشمس المباشرة ومصادر الحرارة والرطوبة."
)
CARE_EN = "Wipe with a soft, dry cloth. Keep away from direct sunlight, heat and humidity."

MATERIALS_WOOD = ("خشب أسود لامع", "Glossy black wood")
MATERIALS_WOOD_LEATHER = ("خشب أسود لامع مع جلد أسود", "Glossy black wood with black leather")
MATERIALS_WOOD_PLATE = ("خشب أسود لامع مع لوحة معدنية", "Glossy black wood with a metal plate")
MATERIALS_WOOD_METAL = ("خشب أسود لامع ومعدن", "Glossy black wood and metal")

# Eleven pieces, in display order. dims = (length, width, height) in cm; None = omitted.
PIECES = [
    {
        "slug": "doba-desk-pad",
        "name": ("دسك باد دوبا", "Doba Desk Pad"),
        "type": "desk-pads",
        "dims": (59, 40, None),
        "image": "Kent-Doba-01-desk-pad.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "سطح كتابة فاخر بسطح جلد أسود وحافة لامعة يحمي المكتب ويمنحه حضورًا منظمًا.",
            "A fine writing surface with a black leather top and a glossy rail that protects the "
            "desk and keeps it tidy.",
        ),
    },
    {
        "slug": "doba-nameplate",
        "name": ("حامل لوحة اسم دوبا", "Doba Nameplate Holder"),
        "type": "nameplates",
        "dims": (40, None, 7),
        "image": "Kent-Doba-02-nameplate.png",
        "materials": MATERIALS_WOOD_PLATE,
        "short": (
            "حامل لوحة اسم باللون الأسود اللامع مع لوحة معدنية يعرّف بصاحب المكتب بحضور رسمي أنيق.",
            "A glossy black nameplate holder with a metal plate that introduces the office holder "
            "with formal elegance.",
        ),
        "personalizable": True,
    },
    {
        "slug": "doba-document-tray",
        "name": ("صينية أوراق دوبا", "Doba Document Tray"),
        "type": "trays-files",
        "dims": (30, Decimal("22.5"), 10),
        "image": "Kent-Doba-03-document-tray.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "صينية أوراق بطابقين باللون الأسود اللامع تنظّم الأوراق والملفات على المكتب.",
            "A two-tier glossy black document tray that organizes papers and files.",
        ),
    },
    {
        "slug": "doba-pen-holder",
        "name": ("حامل أقلام دوبا", "Doba Pen Holder"),
        "type": "pen-holders",
        "dims": (9, 6, 10),
        "image": "Kent-Doba-04-pen-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل أقلام باللون الأسود اللامع يحفظ أدوات الكتابة في متناول اليد.",
            "A glossy black pen holder that keeps writing instruments close at hand.",
        ),
    },
    {
        "slug": "doba-tissue-box",
        "name": ("علبة مناديل دوبا", "Doba Tissue Box"),
        "type": "boxes",
        "dims": (Decimal("28.5"), Decimal("16.5"), 7),
        "image": "Kent-Doba-05-tissue-box.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "علبة مناديل أنيقة باللون الأسود اللامع تضيف لمسة راقية إلى المكتب.",
            "An elegant glossy black tissue box that adds a refined touch to the desk.",
        ),
    },
    {
        "slug": "doba-phone-stand",
        "name": ("حامل موبايل دوبا", "Doba Phone Stand"),
        "type": "accessories",
        "dims": (Decimal("8.5"), 8, Decimal("8.5")),
        "image": "Kent-Doba-06-phone-stand.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل موبايل باللون الأسود اللامع بزاوية مريحة للعرض والشحن.",
            "A glossy black phone stand at a comfortable angle for viewing and charging.",
        ),
    },
    {
        "slug": "doba-letter-holder",
        "name": ("حامل خطابات دوبا", "Doba Letter Holder"),
        "type": "accessories",
        "dims": (20, 10, None),
        "image": "Kent-Doba-07-letter-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل خطابات باللون الأسود اللامع على قاعدة بفواصل منحنية يرتّب المظاريف في أناقة.",
            "A glossy black letter holder on a base with curved dividers that keeps mail neatly "
            "arranged.",
        ),
    },
    {
        "slug": "doba-memo-holder",
        "name": ("حامل ورق ملاحظات دوبا", "Doba Memo Holder"),
        "type": "accessories",
        "dims": (Decimal("10.5"), Decimal("10.5"), 5),
        "image": "Kent-Doba-08-memo-holder.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "حامل ورق ملاحظات باللون الأسود اللامع بسطح جلدي يحفظ الأوراق في متناول اليد.",
            "A glossy black memo holder with a leather top that keeps note paper within easy reach.",
        ),
    },
    {
        "slug": "doba-coaster-set",
        "name": ("طقم كوستر دوبا", "Doba Coaster Set"),
        "type": "accessories",
        "dims": (12, 12, 5),
        "image": "Kent-Doba-09-coaster-set.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "طقم كوستر من الجلد الأسود مع حامل باللون الأسود اللامع يحفظه مرتبًا.",
            "A black leather coaster set with a glossy black holder that keeps it tidy.",
        ),
    },
    {
        "slug": "doba-note-holder",
        "name": ("حامل نوتة مكتبية دوبا", "Doba Desk Note Holder"),
        "type": "accessories",
        "dims": (25, Decimal("20.5"), 6),
        "image": "Kent-Doba-10-note-holder.png",
        "materials": MATERIALS_WOOD_METAL,
        "short": (
            "حامل نوتة مكتبية باللون الأسود اللامع بمشبكين معدنيين لتثبيت أوراق التدوين اليومية.",
            "A glossy black desk note holder with two metal spikes to hold the day's note paper.",
        ),
    },
    {
        "slug": "doba-stamp-box",
        "name": ("علبة ختم دوبا", "Doba Stamp Box"),
        "type": "boxes",
        "dims": (Decimal("10.5"), 7, 4),
        "image": "Kent-Doba-11-stamp-box.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "علبة ختم باللون الأسود اللامع بغطاء محكم تحفظ الختم في مكانه على المكتب.",
            "A glossy black stamp box with a snug lid that keeps the stamp in its place.",
        ),
    },
]

SET = {
    "slug": "doba-set",
    "name": ("طقم مكتب دوبا", "Doba Office Set"),
    "subtitle": ("طقم مكتب ١١ قطعة", "11-piece desk set"),
    "piece_count": 11,
    "image": "Kent-Doba-00-set-cover.png",
    "materials": MATERIALS_WOOD_LEATHER,
    "short": (
        "تفاصيل تمنح مكتبك طابعه — طقم مكتبي متكامل من إحدى عشرة قطعة باللون الأسود اللامع "
        "ولمسات الجلد الأسود الأنيقة.",
        "Details that give your desk its character — a complete eleven-piece desk set in glossy "
        "black with elegant black leather accents.",
    ),
    "description": (
        "طقم مكتب دوبا يجمع بين جمال الخشب باللون الأسود اللامع ولمسات الجلد الأسود الأنيقة. "
        "يضم إحدى عشرة قطعة متناسقة لتنظيم المستندات وأدوات الكتابة والاحتياجات اليومية، ليمنح "
        "مساحة عملك مظهرًا مرتبًا ويجعل كل ما تحتاج إليه قريبًا منك. ويمكن تخصيص لوحة الاسم "
        "بالاسم أو المنصب أو الشعار.",
        "The Doba office set brings together the beauty of glossy black wood and elegant black "
        "leather details. Its eleven coordinated pieces organize documents, writing instruments "
        "and daily essentials, giving your workspace a tidy look and keeping everything you need "
        "within reach. The nameplate can be personalized with a name, title or emblem.",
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
    help = 'Seed the "طقم مكتب دوبا" (Doba) set, its 11 pieces and components.'

    def add_arguments(self, parser):
        parser.add_argument(
            "--images-dir",
            default=str(Path(settings.BASE_DIR) / "seed" / "images" / IMAGES_SUBDIR),
            help="Folder holding the Kent-Doba-*.png photos.",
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
                f"Doba seeded: {c['created']} created, {c['updated']} updated, "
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
