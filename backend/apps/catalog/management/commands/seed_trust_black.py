"""
python manage.py seed_trust_black [--force]

Idempotent seed of the client set "طقم مكتب تراست - أسود" (Trust Office Set,
glossy black lacquered wood + black leather), its eleven pieces — each with
structured centimetre measurements and a clean, arrow-free studio photo — and the
set components that link them.

This is a brand-new set, independent of the olive/forest-green "trust-set": it
creates its own ``trust-black`` collection, ``onyx-black`` finish, ``trust-black-set``
product and ``trust-black-*`` pieces, and never touches the Trust (olive) data.

It upserts everything by slug and only fills empty fields, so re-running it never
overwrites anything the admin has edited. ``--force`` resets the seeded fields
(texts, flags, dimensions, relations and the cover) to the values here. It never
deletes a piece's own images.

Price is left EMPTY with show-price off on both the set and every piece — the
admin sets the price and availability and flips show-price on when ready.

Photos come from ``backend/seed/images/Kent-Trust-Black/`` (the clean versions,
with the measurement arrows stripped out — the sizes live in the structured
fields and the site writes them as text under each piece).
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

IMAGES_SUBDIR = Path("Kent-Trust-Black")

FINISH = {
    "slug": "onyx-black",
    "name_ar": "أسود لامع",
    "name_en": "Glossy Black",
    "swatch_hex": "#141414",
    "order": 94,
}

COLLECTION = {
    "slug": "trust-black",
    "name_ar": "ترست أسود",
    "name_en": "Trust Black",
    "descriptor_ar": "طقم مكتب تراست باللون الأسود اللامع الفاخر مع لمسات الجلد الأسود",
    "descriptor_en": "The Trust desk set in a rich glossy black with black leather accents",
    "story_ar": (
        "طقم مكتب تراست باللون الأسود يجمع أدوات المكتب الأساسية في تكوين واحد متناسق "
        "باللون الأسود اللامع الفاخر مع لمسات من الجلد الأسود، بخطوط هادئة تمنح المكتب "
        "حضورًا أنيقًا ومنظمًا."
    ),
    "story_en": (
        "The black Trust desk set brings the essential desk pieces together in one coordinated "
        "composition of rich glossy black with black leather accents — quiet lines that give "
        "the desk an elegant, orderly presence."
    ),
    "order": 8,
}

CARE_AR = (
    "يُنظّف بقطعة قماش ناعمة وجافة، ويُحفظ بعيدًا عن أشعة الشمس المباشرة ومصادر الحرارة والرطوبة."
)
CARE_EN = "Wipe with a soft, dry cloth. Keep away from direct sunlight, heat and humidity."

MATERIALS_WOOD = ("خشب أسود لامع", "Glossy black lacquered wood")
MATERIALS_WOOD_LEATHER = (
    "خشب أسود لامع مع جلد أسود",
    "Glossy black lacquered wood with black leather",
)
MATERIALS_WOOD_PLATE = (
    "خشب أسود لامع مع لوحة معدنية",
    "Glossy black lacquered wood with a metal plate",
)

# slug · (ar, en) · product-type slug · (L, W, H) in cm (None = omit) · image file · materials
#   · (short_ar, short_en) · personalizable
PIECES = [
    {
        "slug": "trust-black-desk-pad",
        "name": ("دسك باد تراست أسود", "Trust Black Desk Pad"),
        "type": "desk-pads",
        "dims": (60, 40, 1),
        "image": "Kent-Trust-Black-01-desk-pad.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "سطح كتابة فاخر بسطح جلد أسود وحافة سوداء يحمي المكتب ويمنحه حضورًا منظمًا.",
            "A fine writing surface with a black leather top and a black rail that "
            "protects the desk and keeps it tidy.",
        ),
    },
    {
        "slug": "trust-black-nameplate",
        "name": ("حامل لوحة اسم تراست أسود", "Trust Black Nameplate Holder"),
        "type": "nameplates",
        "dims": (38, None, 15),
        "image": "Kent-Trust-Black-02-nameplate.png",
        "materials": MATERIALS_WOOD_PLATE,
        "short": (
            "حامل لوحة اسم أسود مع لوحة معدنية يعرّف بصاحب المكتب بحضور رسمي أنيق.",
            "A black nameplate holder with a metal plate that introduces the office "
            "holder with formal elegance.",
        ),
        "personalizable": True,
    },
    {
        "slug": "trust-black-document-tray",
        "name": ("صينية أوراق تراست أسود", "Trust Black Document Tray"),
        "type": "trays-files",
        "dims": (30, 26, 10),
        "image": "Kent-Trust-Black-03-document-tray.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "صينية أوراق بطابقين باللون الأسود تنظّم الأوراق والملفات على المكتب.",
            "A two-tier black document tray that organizes papers and files.",
        ),
    },
    {
        "slug": "trust-black-pen-holder",
        "name": ("حامل أقلام تراست أسود", "Trust Black Pen Holder"),
        "type": "pen-holders",
        "dims": (9, None, 12),
        "image": "Kent-Trust-Black-04-pen-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل أقلام أسود يحفظ أدوات الكتابة في متناول اليد.",
            "A black pen holder that keeps writing instruments close at hand.",
        ),
    },
    {
        "slug": "trust-black-tissue-box",
        "name": ("علبة مناديل تراست أسود", "Trust Black Tissue Box"),
        "type": "boxes",
        "dims": (27, None, 9),
        "image": "Kent-Trust-Black-05-tissue-box.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "علبة مناديل أنيقة باللون الأسود تضيف لمسة راقية إلى المكتب.",
            "An elegant black tissue box that adds a refined touch to the desk.",
        ),
    },
    {
        "slug": "trust-black-phone-stand",
        "name": ("حامل موبايل تراست أسود", "Trust Black Phone Stand"),
        "type": "accessories",
        "dims": (10, None, 14),
        "image": "Kent-Trust-Black-06-phone-stand.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل موبايل أسود بزاوية مريحة للعرض.",
            "A black phone stand at a comfortable viewing angle.",
        ),
    },
    {
        "slug": "trust-black-letter-holder",
        "name": ("حامل خطابات تراست أسود", "Trust Black Letter Holder"),
        "type": "accessories",
        "dims": (20, 10, 7),
        "image": "Kent-Trust-Black-07-letter-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل خطابات أسود على قاعدة أنيقة يرتّب المظاريف والكروت في أناقة.",
            "A black letter holder on an elegant base that keeps mail and cards neatly arranged.",
        ),
    },
    {
        "slug": "trust-black-memo-holder",
        "name": ("حامل ورق ملاحظات تراست أسود", "Trust Black Memo Holder"),
        "type": "accessories",
        "dims": (14, None, 7),
        "image": "Kent-Trust-Black-08-memo-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل ورق ملاحظات أسود يحفظ الأوراق في متناول اليد.",
            "A black memo holder that keeps note paper within easy reach.",
        ),
    },
    {
        "slug": "trust-black-note-holder",
        "name": ("حامل نوتة مكتبية تراست أسود", "Trust Black Desk Note Holder"),
        "type": "accessories",
        "dims": (27, None, 6),
        "image": "Kent-Trust-Black-09-notepad-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل نوتة مكتبية أسود بمشبكين معدنيين لتثبيت أوراق التدوين اليومية.",
            "A black desk note holder with two metal spikes to hold the day's note paper.",
        ),
    },
    {
        "slug": "trust-black-coaster-set",
        "name": ("طقم كوستر تراست أسود", "Trust Black Coaster Set"),
        "type": "accessories",
        "dims": (13, None, 6),
        "image": "Kent-Trust-Black-10-coaster-set.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "طقم كوستر من الجلد الأسود مع حامل أسود يحفظه مرتبًا.",
            "A black leather coaster set with a black holder that keeps it tidy.",
        ),
    },
    {
        "slug": "trust-black-stamp-box",
        "name": ("علبة ختم تراست أسود", "Trust Black Stamp Box"),
        "type": "boxes",
        "dims": (12, None, 7),
        "image": "Kent-Trust-Black-11-stamp-box.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "علبة ختم سوداء بغطاء محكم تحفظ الختم في مكانه على المكتب.",
            "A black stamp box with a snug lid that keeps the stamp in its place.",
        ),
    },
]

SET = {
    "slug": "trust-black-set",
    "name": ("طقم مكتب تراست - أسود", "Trust Office Set - Black"),
    "subtitle": ("طقم مكتب ١١ قطعة", "11-piece desk set"),
    "piece_count": 11,
    "image": "Kent-Trust-Black-00-set-cover.png",
    "materials": MATERIALS_WOOD_LEATHER,
    "short": (
        "تفاصيل تمنح مكتبك طابعه — طقم مكتبي متكامل باللون الأسود اللامع الفاخر "
        "ولمسات الجلد الأسود الأنيقة.",
        "Details that give your desk its character — a complete desk set in rich glossy black "
        "with elegant black leather accents.",
    ),
    "description": (
        "طقم مكتب تراست باللون الأسود يجمع بين جمال الخشب الأسود اللامع الفاخر ولمسات الجلد "
        "الأسود الأنيقة. يضم إحدى عشرة قطعة متناسقة لتنظيم المستندات وأدوات الكتابة والاحتياجات "
        "اليومية، ليمنح مساحة عملك مظهرًا مرتبًا ويجعل كل ما تحتاج إليه قريبًا منك. ويمكن تخصيص "
        "لوحة الاسم بالاسم أو المنصب أو الشعار.",
        "The black Trust office set brings together the beauty of rich glossy black wood and "
        "elegant black leather details. Its eleven coordinated pieces organize documents, writing "
        "instruments and daily essentials, giving your workspace a tidy look and keeping everything "
        "you need within reach. The nameplate can be personalized with a name, title or emblem.",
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
    help = 'Seed the "طقم مكتب تراست - أسود" (Trust Black) set, its 11 pieces and components.'

    def add_arguments(self, parser):
        parser.add_argument(
            "--images-dir",
            default=str(Path(settings.BASE_DIR) / "seed" / "images" / IMAGES_SUBDIR),
            help="Folder holding the Kent-Trust-Black-*.png photos.",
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
                f"Trust Black seeded: {c['created']} created, {c['updated']} updated, "
                f"{c['unchanged']} unchanged, {c['images']} images, "
                f"{c['components']} set components."
            )
        )
        if self.missing:
            self.stdout.write(self.style.WARNING("Missing image files (skipped):"))
            for path in self.missing:
                self.stdout.write(f"  - {path}")
        self.stdout.write(
            "Price is left empty with show-price off on the set and every piece: set the price "
            "and availability in Admin -> Sets / Admin -> Pieces, then flip show-price on."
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
            # Price left for the admin: empty value, hidden until they set it.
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
