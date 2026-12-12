"""
python manage.py seed_trust [--force]

Idempotent seed of the client set "طقم مكتب تراست - زيتي" (Trust Office Set,
forest-green lacquered wood + black leather), its eleven pieces — each with
structured centimetre measurements and a clean, arrow-free studio photo — and the
set components that link them.

The "trust" collection and the "trust-set" product already exist as placeholders
from ``seed_catalog``; this command fills them with the real data instead of
creating a duplicate. It upserts everything by slug and only fills empty fields,
so it never touches the other collections or anything the admin has already
edited. ``--force`` resets the seeded fields (texts, flags, dimensions, relations,
the cover and the price) to the values here — use it on the first run to replace
the placeholder name, description, cover image and demo gallery photo. It never
deletes a piece's own images.

Photos come from ``backend/seed/images/Kent-Trust/`` (the clean versions, with the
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

IMAGES_SUBDIR = Path("Kent-Trust")

# The set is already public with a price; the promo poster states EGP 9,000.
SET_PRICE = Decimal("9000")

FINISH = {
    "slug": "forest-green",
    "name_ar": "زيتي + أسود",
    "name_en": "Forest Green + Black",
    "swatch_hex": "#2E4A34",
}

COLLECTION = {
    "slug": "trust",
    "name_ar": "ترست",
    "name_en": "Trust",
    "descriptor_ar": "طقم مكتب تراست باللون الزيتي الفاخر مع لمسات الجلد الأسود",
    "descriptor_en": "The Trust desk set in a rich forest green with black leather accents",
    "story_ar": (
        "طقم مكتب تراست يجمع أدوات المكتب الأساسية في تكوين واحد متناسق باللون الزيتي "
        "الفاخر مع لمسات من الجلد الأسود، بخطوط هادئة تمنح المكتب حضورًا أنيقًا ومنظمًا."
    ),
    "story_en": (
        "The Trust desk set brings the essential desk pieces together in one coordinated "
        "composition of rich forest green with black leather accents — quiet lines that give "
        "the desk an elegant, orderly presence."
    ),
    "order": 5,
}

CARE_AR = (
    "يُنظّف بقطعة قماش ناعمة وجافة، ويُحفظ بعيدًا عن أشعة الشمس المباشرة ومصادر الحرارة والرطوبة."
)
CARE_EN = "Wipe with a soft, dry cloth. Keep away from direct sunlight, heat and humidity."

MATERIALS_WOOD = ("خشب بدرجة الزيتي", "Forest-green lacquered wood")
MATERIALS_WOOD_LEATHER = (
    "خشب بدرجة الزيتي مع جلد أسود",
    "Forest-green lacquered wood with black leather",
)
MATERIALS_WOOD_PLATE = (
    "خشب بدرجة الزيتي مع لوحة معدنية",
    "Forest-green lacquered wood with a metal plate",
)

# slug · (ar, en) · product-type slug · (L, W, H) in cm (None = omit) · image file · materials
#   · (short_ar, short_en) · personalizable
PIECES = [
    {
        "slug": "trust-desk-pad",
        "name": ("دسك باد تراست", "Trust Desk Pad"),
        "type": "desk-pads",
        "dims": (60, 40, 1),
        "image": "Kent-Trust-01-desk-pad.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "سطح كتابة فاخر بسطح جلد أسود وحافة باللون الزيتي يحمي المكتب ويمنحه حضورًا منظمًا.",
            "A fine writing surface with a black leather top and a forest-green rail that "
            "protects the desk and keeps it tidy.",
        ),
    },
    {
        "slug": "trust-nameplate",
        "name": ("حامل لوحة اسم تراست", "Trust Nameplate Holder"),
        "type": "nameplates",
        "dims": (38, None, 15),
        "image": "Kent-Trust-02-nameplate.png",
        "materials": MATERIALS_WOOD_PLATE,
        "short": (
            "حامل لوحة اسم باللون الزيتي مع لوحة معدنية يعرّف بصاحب المكتب بحضور رسمي أنيق.",
            "A forest-green nameplate holder with a metal plate that introduces the office "
            "holder with formal elegance.",
        ),
        "personalizable": True,
    },
    {
        "slug": "trust-document-tray",
        "name": ("صينية أوراق تراست", "Trust Document Tray"),
        "type": "trays-files",
        "dims": (30, 26, 10),
        "image": "Kent-Trust-03-document-tray.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "صينية أوراق بطابقين باللون الزيتي تنظّم الأوراق والملفات على المكتب.",
            "A two-tier forest-green document tray that organizes papers and files.",
        ),
    },
    {
        "slug": "trust-pen-holder",
        "name": ("حامل أقلام تراست", "Trust Pen Holder"),
        "type": "pen-holders",
        "dims": (9, None, 12),
        "image": "Kent-Trust-04-pen-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل أقلام باللون الزيتي يحفظ أدوات الكتابة في متناول اليد.",
            "A forest-green pen holder that keeps writing instruments close at hand.",
        ),
    },
    {
        "slug": "trust-tissue-box",
        "name": ("علبة مناديل تراست", "Trust Tissue Box"),
        "type": "boxes",
        "dims": (27, None, 9),
        "image": "Kent-Trust-05-tissue-box.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "علبة مناديل أنيقة باللون الزيتي تضيف لمسة راقية إلى المكتب.",
            "An elegant forest-green tissue box that adds a refined touch to the desk.",
        ),
    },
    {
        "slug": "trust-phone-stand",
        "name": ("حامل موبايل تراست", "Trust Phone Stand"),
        "type": "accessories",
        "dims": (10, None, 14),
        "image": "Kent-Trust-06-phone-stand.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل موبايل باللون الزيتي بزاوية مريحة للعرض.",
            "A forest-green phone stand at a comfortable viewing angle.",
        ),
    },
    {
        "slug": "trust-letter-holder",
        "name": ("حامل خطابات تراست", "Trust Letter Holder"),
        "type": "accessories",
        "dims": (20, None, 7),
        "image": "Kent-Trust-07-letter-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل خطابات باللون الزيتي على قاعدة سوداء يرتّب المظاريف في أناقة.",
            "A forest-green letter holder on a black base that keeps mail neatly arranged.",
        ),
    },
    {
        "slug": "trust-memo-holder",
        "name": ("حامل ورق ملاحظات تراست", "Trust Memo Holder"),
        "type": "accessories",
        "dims": (14, None, 7),
        "image": "Kent-Trust-08-memo-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل ورق ملاحظات باللون الزيتي يحفظ الأوراق في متناول اليد.",
            "A forest-green memo holder that keeps note paper within easy reach.",
        ),
    },
    {
        "slug": "trust-note-holder",
        "name": ("حامل نوتة مكتبية تراست", "Trust Desk Note Holder"),
        "type": "accessories",
        "dims": (27, None, 6),
        "image": "Kent-Trust-09-notepad-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل نوتة مكتبية باللون الزيتي بمشبكين معدنيين لتثبيت أوراق التدوين اليومية.",
            "A forest-green desk note holder with two metal spikes to hold the day's note paper.",
        ),
    },
    {
        "slug": "trust-coaster-set",
        "name": ("طقم كوستر تراست", "Trust Coaster Set"),
        "type": "accessories",
        "dims": (13, None, 6),
        "image": "Kent-Trust-10-coaster-set.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "طقم كوستر من الجلد الأسود مع حامل باللون الزيتي يحفظه مرتبًا.",
            "A black leather coaster set with a forest-green holder that keeps it tidy.",
        ),
    },
    {
        "slug": "trust-stamp-box",
        "name": ("علبة ختم تراست", "Trust Stamp Box"),
        "type": "boxes",
        "dims": (12, None, 7),
        "image": "Kent-Trust-11-stamp-box.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "علبة ختم باللون الزيتي بغطاء محكم تحفظ الختم في مكانه على المكتب.",
            "A forest-green stamp box with a snug lid that keeps the stamp in its place.",
        ),
    },
]

SET = {
    "slug": "trust-set",
    "name": ("طقم مكتب تراست - زيتي", "Trust Office Set - Forest Green"),
    "subtitle": ("طقم مكتب ١١ قطعة", "11-piece desk set"),
    "piece_count": 11,
    "image": "Kent-Trust-00-set-cover.png",
    "materials": MATERIALS_WOOD_LEATHER,
    "short": (
        "تفاصيل تمنح مكتبك طابعه — طقم مكتبي متكامل باللون الزيتي الفاخر ولمسات الجلد "
        "الأسود الأنيقة.",
        "Details that give your desk its character — a complete desk set in rich forest green "
        "with elegant black leather accents.",
    ),
    "description": (
        "طقم مكتب تراست يجمع بين جمال الخشب باللون الزيتي الفاخر ولمسات الجلد الأسود الأنيقة. "
        "يضم إحدى عشرة قطعة متناسقة لتنظيم المستندات وأدوات الكتابة والاحتياجات اليومية، ليمنح "
        "مساحة عملك مظهرًا مرتبًا ويجعل كل ما تحتاج إليه قريبًا منك. ويمكن تخصيص لوحة الاسم "
        "بالاسم أو المنصب أو الشعار.",
        "The Trust office set brings together the beauty of forest-green wood and elegant black "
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
    help = 'Seed the "طقم مكتب تراست" (Trust) set, its 11 pieces and components.'

    def add_arguments(self, parser):
        parser.add_argument(
            "--images-dir",
            default=str(Path(settings.BASE_DIR) / "seed" / "images" / IMAGES_SUBDIR),
            help="Folder holding the Kent-Trust-*.png photos.",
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
                f"Trust seeded: {c['created']} created, {c['updated']} updated, "
                f"{c['unchanged']} unchanged, {c['images']} images, "
                f"{c['components']} set components."
            )
        )
        if self.missing:
            self.stdout.write(self.style.WARNING("Missing image files (skipped):"))
            for path in self.missing:
                self.stdout.write(f"  - {path}")
        self.stdout.write(
            "Set price is EGP 9,000 and shown. Each piece's price is left empty with show-price "
            "off: set per-piece prices in Admin -> Pieces, or adjust the set in Admin -> Sets."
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
                "order": 92,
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
            # The set is public with the poster price; keep it shown, not directly purchasable.
            if product.price_egp is None or self.force:
                product.price_egp = SET_PRICE
            product.show_price = True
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

        # Drop the placeholder demo gallery image (Shopify-*) left by seed_catalog, so the
        # set gallery shows the real cover + the component pieces and nothing stale.
        stale = product.images.filter(image__icontains="Shopify")
        if stale.exists():
            stale.delete()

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
