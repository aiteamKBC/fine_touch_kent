"""
python manage.py seed_velora [--force]

Idempotent seed of the client set "طقم مكتب فيلورا بني" (Velora Brown Office Set) —
a warm reddish-brown wooden desk set of eleven pieces with black leather accents,
each with structured centimetre measurements and a clean, arrow-free studio photo,
plus the set components that link them.

It upserts everything by slug and only fills empty fields, so it never touches the
other collections (brown-walnut / linora / trust / silver / trust-black /
trust-brown / refinado / green / doba) or anything the admin has already edited.
``--force`` resets the seeded fields to the values here; it never deletes images.

Prices are left empty on purpose and ``show_price`` is off on the set and every
piece: the admin sets the price, availability and purchasability later, and can
replace or remove any photo from the admin.

Photos come from ``backend/seed/images/Kent-Velora/`` (the clean versions, without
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

IMAGES_SUBDIR = Path("Kent-Velora")

FINISH = {
    "slug": "velora-brown",
    "name_ar": "فيلورا بني",
    "name_en": "Velora Brown",
    "swatch_hex": "#9C4A28",
    "order": 98,
}

COLLECTION = {
    "slug": "velora",
    "name_ar": "فيلورا بني",
    "name_en": "Velora Brown",
    "descriptor_ar": "طقم مكتب فيلورا باللون البني الدافئ مع لمسات الجلد الأسود",
    "descriptor_en": "The Velora desk set in warm brown with black leather accents",
    "story_ar": (
        "طقم مكتب فيلورا يجمع أدوات المكتب الأساسية في تكوين واحد متناسق باللون البني "
        "الدافئ مع لمسات من الجلد الأسود، بخطوط هادئة تمنح المكتب حضورًا راقيًا ومنظمًا."
    ),
    "story_en": (
        "The Velora desk set brings the essential desk pieces together in one coordinated "
        "composition of warm brown wood with black leather accents — quiet lines that give the "
        "desk a refined, orderly presence."
    ),
    "order": 12,
}

CARE_AR = (
    "يُنظّف بقطعة قماش ناعمة وجافة، ويُحفظ بعيدًا عن أشعة الشمس المباشرة ومصادر الحرارة والرطوبة."
)
CARE_EN = "Wipe with a soft, dry cloth. Keep away from direct sunlight, heat and humidity."

MATERIALS_WOOD = ("خشب بني", "Brown wood")
MATERIALS_WOOD_LEATHER = ("خشب بني مع جلد أسود", "Brown wood with black leather")
MATERIALS_WOOD_PLATE = ("خشب بني مع لوحة معدنية", "Brown wood with a metal plate")
MATERIALS_WOOD_METAL = ("خشب بني ومعدن", "Brown wood and metal")

# Eleven pieces, in display order. dims = (length, width, height) in cm; None = omitted.
PIECES = [
    {
        "slug": "velora-desk-pad",
        "name": ("دسك باد فيلورا", "Velora Desk Pad"),
        "type": "desk-pads",
        "dims": (60, 40, None),
        "image": "Kent-Velora-01-desk-pad.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "سطح كتابة فاخر بسطح جلد أسود وحافة خشبية يحمي المكتب ويمنحه حضورًا منظمًا.",
            "A fine writing surface with a black leather top and a wooden rail that protects the "
            "desk and keeps it tidy.",
        ),
    },
    {
        "slug": "velora-nameplate",
        "name": ("حامل لوحة اسم فيلورا", "Velora Nameplate Holder"),
        "type": "nameplates",
        "dims": (Decimal("32.5"), 10, Decimal("11.5")),
        "image": "Kent-Velora-02-nameplate.png",
        "materials": MATERIALS_WOOD_PLATE,
        "short": (
            "حامل لوحة اسم باللون البني مع لوحة معدنية يعرّف بصاحب المكتب بحضور رسمي أنيق.",
            "A brown nameplate holder with a metal plate that introduces the office holder with "
            "formal elegance.",
        ),
        "personalizable": True,
    },
    {
        "slug": "velora-document-tray",
        "name": ("صينية أوراق فيلورا", "Velora Document Tray"),
        "type": "trays-files",
        "dims": (33, 25, 10),
        "image": "Kent-Velora-03-document-tray.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "صينية أوراق بطابقين باللون البني تنظّم الأوراق والملفات على المكتب.",
            "A two-tier brown document tray that organizes papers and files.",
        ),
    },
    {
        "slug": "velora-pen-holder",
        "name": ("حامل أقلام فيلورا", "Velora Pen Holder"),
        "type": "pen-holders",
        "dims": (8, 9, 11),
        "image": "Kent-Velora-04-pen-holder.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "حامل أقلام باللون البني بجوانب من الجلد الأسود يحفظ أدوات الكتابة في متناول اليد.",
            "A brown pen holder with black leather sides that keeps writing instruments close at "
            "hand.",
        ),
    },
    {
        "slug": "velora-tissue-box",
        "name": ("علبة مناديل فيلورا", "Velora Tissue Box"),
        "type": "boxes",
        "dims": (Decimal("28.5"), 16, 9),
        "image": "Kent-Velora-05-tissue-box.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "علبة مناديل أنيقة باللون البني على قاعدة جلدية تضيف لمسة راقية إلى المكتب.",
            "An elegant brown tissue box on a leather base that adds a refined touch to the desk.",
        ),
    },
    {
        "slug": "velora-phone-stand",
        "name": ("حامل موبايل فيلورا", "Velora Phone Stand"),
        "type": "accessories",
        "dims": (Decimal("12.5"), 9, 13),
        "image": "Kent-Velora-06-phone-stand.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "حامل موبايل باللون البني على قاعدة جلدية بزاوية مريحة للعرض والشحن.",
            "A brown phone stand on a leather base at a comfortable angle for viewing and charging.",
        ),
    },
    {
        "slug": "velora-letter-holder",
        "name": ("حامل خطابات فيلورا", "Velora Letter Holder"),
        "type": "accessories",
        "dims": (18, Decimal("11.5"), Decimal("8.5")),
        "image": "Kent-Velora-07-letter-holder.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "حامل خطابات باللون البني على قاعدة جلدية بفواصل متدرّجة يرتّب المظاريف في أناقة.",
            "A brown letter holder on a leather base with stepped dividers that keeps mail neatly "
            "arranged.",
        ),
    },
    {
        "slug": "velora-memo-holder",
        "name": ("حامل ورق ملاحظات فيلورا", "Velora Memo Holder"),
        "type": "accessories",
        "dims": (13, 13, Decimal("5.5")),
        "image": "Kent-Velora-08-memo-holder.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "حامل ورق ملاحظات باللون البني بسطح جلدي يحفظ الأوراق في متناول اليد.",
            "A brown memo holder with a leather base that keeps note paper within easy reach.",
        ),
    },
    {
        "slug": "velora-card-box",
        "name": ("علبة كروت فيلورا", "Velora Card Box"),
        "type": "boxes",
        "dims": (12, 9, 6),
        "image": "Kent-Velora-09-card-box.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "علبة كروت باللون البني بغطاء وفتحة أمامية تحفظ بطاقات العمل في متناول اليد.",
            "A brown card box with a lid and a front slot that keeps business cards within reach.",
        ),
    },
    {
        "slug": "velora-coaster-set",
        "name": ("طقم كوستر فيلورا", "Velora Coaster Set"),
        "type": "accessories",
        "dims": (13, 13, Decimal("5.5")),
        "image": "Kent-Velora-10-coaster-set.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "طقم كوستر من الجلد الأسود مع حامل باللون البني يحفظه مرتبًا.",
            "A black leather coaster set with a brown holder that keeps it tidy.",
        ),
    },
    {
        "slug": "velora-letter-opener",
        "name": ("فتاحة خطابات فيلورا", "Velora Letter Opener"),
        "type": "accessories",
        "dims": (18, None, None),
        "image": "Kent-Velora-11-letter-opener.png",
        "materials": MATERIALS_WOOD_METAL,
        "short": (
            "فتاحة خطابات بمقبض خشبي باللون البني ونصل معدني لفتح المظاريف بسهولة.",
            "A letter opener with a brown wooden handle and a metal blade that opens envelopes "
            "with ease.",
        ),
    },
]

SET = {
    "slug": "velora-set",
    "name": ("طقم مكتب فيلورا بني", "Velora Brown Office Set"),
    "subtitle": ("طقم مكتب ١١ قطعة", "11-piece desk set"),
    "piece_count": 11,
    "image": "Kent-Velora-00-set-cover.png",
    "materials": MATERIALS_WOOD_LEATHER,
    "short": (
        "تفاصيل تمنح مكتبك طابعه — طقم مكتبي متكامل من إحدى عشرة قطعة باللون البني الدافئ "
        "ولمسات الجلد الأسود الأنيقة.",
        "Details that give your desk its character — a complete eleven-piece desk set in warm "
        "brown with elegant black leather accents.",
    ),
    "description": (
        "طقم مكتب فيلورا يجمع بين دفء الخشب باللون البني ولمسات الجلد الأسود الأنيقة. "
        "يضم إحدى عشرة قطعة متناسقة لتنظيم المستندات وأدوات الكتابة والاحتياجات اليومية، ليمنح "
        "مساحة عملك مظهرًا مرتبًا ويجعل كل ما تحتاج إليه قريبًا منك. ويمكن تخصيص لوحة الاسم "
        "بالاسم أو المنصب أو الشعار.",
        "The Velora office set brings together the warmth of brown wood and elegant black leather "
        "details. Its eleven coordinated pieces organize documents, writing instruments and daily "
        "essentials, giving your workspace a tidy look and keeping everything you need within "
        "reach. The nameplate can be personalized with a name, title or emblem.",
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
    help = 'Seed the "طقم مكتب فيلورا بني" (Velora) set, its 11 pieces and components.'

    def add_arguments(self, parser):
        parser.add_argument(
            "--images-dir",
            default=str(Path(settings.BASE_DIR) / "seed" / "images" / IMAGES_SUBDIR),
            help="Folder holding the Kent-Velora-*.png photos.",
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
                f"Velora seeded: {c['created']} created, {c['updated']} updated, "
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
