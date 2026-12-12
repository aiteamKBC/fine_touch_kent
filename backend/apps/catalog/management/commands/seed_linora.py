"""
python manage.py seed_linora [--force]

Idempotent seed of the client set "طقم مكتب لينورا - خشب زان" (Linora Office Set,
beech wood, chestnut brown + black), its ten pieces — each with structured
centimetre measurements and a clean studio photo — and the set components that
link them.

It upserts everything by slug and only fills empty fields, so it never touches
the Brown Walnut set, the other collections, or anything the admin has already
edited. ``--force`` resets the seeded fields (texts, flags, dimensions,
relations) to the values here; it never deletes images. Prices are left empty on
purpose and ``show_price`` stays off: the admin sets the price and publishes it.

Photos come from ``backend/seed/images/Kent-Linora/`` (the clean versions,
without the measurement arrows — the sizes live in the structured fields and the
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

IMAGES_SUBDIR = Path("Kent-Linora")

FINISH = {
    "slug": "chestnut-brown",
    "name_ar": "كستنائي بني + أسود",
    "name_en": "Chestnut Brown + Black",
    "swatch_hex": "#8A4B2A",
}

COLLECTION = {
    "slug": "linora",
    "name_ar": "لينورا",
    "name_en": "Linora",
    "descriptor_ar": "طقم مكتب لينورا من خشب الزان بدرجة البني الكستنائي",
    "descriptor_en": "The Linora desk set in chestnut-brown beech wood",
    "story_ar": (
        "طقم مكتب لينورا يجمع أدوات المكتب الأساسية في تكوين واحد متناسق من خشب الزان "
        "بدرجة البني الكستنائي مع لمسات من الجلد الأسود، بخطوط هادئة تمنح المكتب حضورًا "
        "أنيقًا ومنظمًا."
    ),
    "story_en": (
        "The Linora desk set brings the essential desk pieces together in one coordinated "
        "composition of chestnut-brown beech wood with black leather accents — quiet lines "
        "that give the desk an elegant, orderly presence."
    ),
    "order": 7,
}

CARE_AR = (
    "يُنظّف بقطعة قماش ناعمة وجافة، ويُحفظ بعيدًا عن أشعة الشمس المباشرة ومصادر الحرارة والرطوبة."
)
CARE_EN = "Wipe with a soft, dry cloth. Keep away from direct sunlight, heat and humidity."

MATERIALS_WOOD = ("خشب زان بدرجة البني الكستنائي", "Beech wood in chestnut brown")
MATERIALS_WOOD_LEATHER = (
    "خشب زان بدرجة البني الكستنائي مع جلد أسود",
    "Chestnut-brown beech wood with black leather",
)
MATERIALS_WOOD_BRASS = (
    "خشب زان بدرجة البني الكستنائي مع جلد أسود وقلم نحاسي",
    "Chestnut-brown beech wood with black leather and a brass pen",
)
MATERIALS_STEEL = (
    "مقبض خشب زان ونصل ستانلس ستيل",
    "Beech wood handle with a stainless steel blade",
)

# slug · (ar, en) · product-type slug · (L, W, H) in cm (None = omit) · image file · materials
#   · (short_ar, short_en) · personalizable
PIECES = [
    {
        "slug": "linora-desk-pad",
        "name": ("دسك باد لينورا", "Linora Desk Pad"),
        "type": "desk-pads",
        "dims": (58, 39, 1),
        "image": "Kent-Linora-01-desk-pad.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "سطح كتابة فاخر بسطح جلد أسود وحافة من خشب الزان يحمي المكتب ويمنحه حضورًا منظمًا.",
            "A fine writing surface with a black leather top and a beech-wood rail that protects "
            "the desk and keeps it tidy.",
        ),
    },
    {
        "slug": "linora-nameplate",
        "name": ("حامل لوحة اسم لينورا", "Linora Nameplate Holder"),
        "type": "nameplates",
        "dims": (40, 10, 13),
        "image": "Kent-Linora-02-nameplate.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل لوحة اسم من خشب الزان بدرجة البني الكستنائي يعرّف بصاحب المكتب بحضور رسمي أنيق.",
            "A chestnut-brown beech nameplate holder that introduces the office holder with "
            "formal elegance.",
        ),
        "personalizable": True,
    },
    {
        "slug": "linora-document-tray",
        "name": ("صينية أوراق لينورا", "Linora Document Tray"),
        "type": "trays-files",
        "dims": (33, 25, 10),
        "image": "Kent-Linora-03-document-tray.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "صينية أوراق بطابقين من خشب الزان بدرجة البني الكستنائي تنظّم الأوراق والملفات.",
            "A two-tier chestnut-brown beech document tray that organizes papers and files.",
        ),
    },
    {
        "slug": "linora-pen-holder",
        "name": ("حامل أقلام لينورا", "Linora Pen Holder"),
        "type": "pen-holders",
        "dims": (10, 10, 11),
        "image": "Kent-Linora-04-pen-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل أقلام من خشب الزان بدرجة البني الكستنائي يحفظ أدوات الكتابة في متناول اليد.",
            "A chestnut-brown beech pen holder that keeps writing instruments close at hand.",
        ),
    },
    {
        "slug": "linora-tissue-box",
        "name": ("علبة مناديل لينورا", "Linora Tissue Box"),
        "type": "boxes",
        "dims": (28, 17, 10),
        "image": "Kent-Linora-05-tissue-box.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "علبة مناديل أنيقة من خشب الزان بدرجة البني الكستنائي تضيف لمسة دافئة إلى المكتب.",
            "An elegant chestnut-brown beech tissue box that adds a warm touch to the desk.",
        ),
    },
    {
        "slug": "linora-phone-stand",
        "name": ("حامل موبايل لينورا", "Linora Phone Stand"),
        "type": "accessories",
        "dims": (13, 12, 14),
        "image": "Kent-Linora-06-phone-stand.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل موبايل من خشب الزان بدرجة البني الكستنائي بزاوية مريحة للعرض.",
            "A chestnut-brown beech phone stand at a comfortable viewing angle.",
        ),
    },
    {
        "slug": "linora-letter-holder",
        "name": ("حامل خطابات وقلم لينورا", "Linora Letter Holder with Pen"),
        "type": "accessories",
        "dims": (22, 11, 7),
        "image": "Kent-Linora-07-letter-holder.png",
        "materials": MATERIALS_WOOD_BRASS,
        "short": (
            "حامل خطابات من خشب الزان على قاعدة جلدية سوداء مع قلم نحاسي، يرتّب المظاريف في أناقة.",
            "A beech letter holder on a black leather base with a brass pen that keeps mail "
            "neatly arranged.",
        ),
    },
    {
        "slug": "linora-memo-holder",
        "name": ("حامل ورق ملاحظات لينورا", "Linora Memo Holder"),
        "type": "accessories",
        "dims": (14, 14, 10),
        "image": "Kent-Linora-08-memo-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل ورق ملاحظات من خشب الزان بدرجة البني الكستنائي يحفظ الأوراق في متناول اليد.",
            "A chestnut-brown beech memo holder that keeps note paper within easy reach.",
        ),
    },
    {
        "slug": "linora-coaster-set",
        "name": ("طقم كوستر لينورا", "Linora Coaster Set"),
        "type": "accessories",
        "dims": (13, 13, 5),
        "image": "Kent-Linora-09-coaster-set.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "طقم كوستر من الجلد الأسود مع حامل من خشب الزان بدرجة البني الكستنائي يحفظه مرتبًا.",
            "A black leather coaster set with a chestnut-brown beech holder that keeps it tidy.",
        ),
    },
    {
        "slug": "linora-letter-opener",
        "name": ("فتاحة خطابات لينورا", "Linora Letter Opener"),
        "type": "accessories",
        "dims": (18, 2, None),
        "image": "Kent-Linora-10-letter-opener.png",
        "materials": MATERIALS_STEEL,
        "short": (
            "فتاحة خطابات بمقبض من خشب الزان ونصل ستانلس ستيل تكمل الطقم بلمسة كلاسيكية أنيقة.",
            "A letter opener with a beech-wood handle and a stainless steel blade that completes "
            "the set with a classic touch.",
        ),
    },
]

SET = {
    "slug": "linora-set",
    "name": ("طقم مكتب لينورا - خشب زان", "Linora Office Set - Beech Wood"),
    "subtitle": ("طقم مكتب ١٠ قطع", "10-piece desk set"),
    "piece_count": 10,
    "image": "Kent-Linora-00-set-cover.png",
    "materials": MATERIALS_WOOD_LEATHER,
    "short": (
        "تفاصيل تمنح مكتبك طابعه — طقم مكتبي متكامل من خشب الزان بدرجة البني الكستنائي "
        "ولمسات الجلد الأسود الأنيقة.",
        "Details that give your desk its character — a complete desk set in chestnut-brown "
        "beech wood with elegant black leather accents.",
    ),
    "description": (
        "طقم مكتب لينورا يجمع بين جمال خشب الزان بدرجة البني الكستنائي ولمسات الجلد الأسود "
        "الأنيقة. يضم عشر قطع متناسقة لتنظيم المستندات وأدوات الكتابة والاحتياجات اليومية، "
        "ليمنح مساحة عملك مظهرًا مرتبًا ويجعل كل ما تحتاج إليه قريبًا منك. ويمكن تخصيص لوحة "
        "الاسم بالاسم أو المنصب أو الشعار.",
        "The Linora office set brings together the beauty of chestnut-brown beech wood and "
        "elegant black leather details. Its ten coordinated pieces organize documents, writing "
        "instruments and daily essentials, giving your workspace a tidy look and keeping "
        "everything you need within reach. The nameplate can be personalized with a name, "
        "title or emblem.",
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
    help = 'Seed the "طقم مكتب لينورا" (Linora) set, its 10 pieces and components.'

    def add_arguments(self, parser):
        parser.add_argument(
            "--images-dir",
            default=str(Path(settings.BASE_DIR) / "seed" / "images" / IMAGES_SUBDIR),
            help="Folder holding the Kent-Linora-*.png photos.",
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
                f"Linora seeded: {c['created']} created, {c['updated']} updated, "
                f"{c['unchanged']} unchanged, {c['images']} images, "
                f"{c['components']} set components."
            )
        )
        if self.missing:
            self.stdout.write(self.style.WARNING("Missing image files (skipped):"))
            for path in self.missing:
                self.stdout.write(f"  - {path}")
        self.stdout.write(
            "Prices are empty and show-price is off: set the price in Admin -> Sets -> Linora "
            "(and each piece under Pieces), then turn show-price on to publish it."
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
            "order": 1,
        }
        product, status = upsert(Product, SET["slug"], values, self.force)
        if status == "created" or self.force:
            product.is_full_set = True
            product.is_personalizable = True
            product.is_active = True
            product.track_stock = False
            # Price is left empty for the admin to set; keep it hidden until they publish it.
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
