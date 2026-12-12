"""
python manage.py seed_leyenda_black [--force]

Idempotent seed of the client set "طقم مكتب لييندا - أسود" (Leyenda Black Office
Set) — the black colourway of the Leyenda desk set: twelve matte-black pieces with
black leather and black bases, each with structured centimetre measurements and a
clean, arrow-free studio photo, plus the set components that link them. An optional
crystal pen-and-clock stand can be sold with the set or on its own.

This is a NEW, SEPARATE set from the wooden ``leyenda-set`` (finish ``leyenda-wood``):
it has its own ``leyenda-black`` collection and ``leyenda-black`` finish, and never
touches the wood set or any other collection. It upserts everything by slug and only
fills empty fields, so it never overwrites anything the admin has edited. ``--force``
resets the seeded fields to the values here; it never deletes images.

Prices are left empty on purpose and ``show_price`` is off on the set and every
piece: the admin sets the price, availability and purchasability later, and can
replace or remove any photo from the admin. The crystal stand is included as an
optional component — remove it from the set in the admin to sell the set without it.

Photos come from ``backend/seed/images/Kent-Leyenda-Black/`` (clean, without any
measurement arrows — the sizes live in the structured fields and the site writes
them as text under each piece). The set cover and every piece sit on a pure-white
background; the listing surfaces tint them to the ivory tile tone via CSS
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

IMAGES_SUBDIR = Path("Kent-Leyenda-Black")

FINISH = {
    "slug": "leyenda-black",
    "name_ar": "لييندا أسود",
    "name_en": "Leyenda Black",
    "swatch_hex": "#141414",
    "order": 101,
}

COLLECTION = {
    "slug": "leyenda-black",
    "name_ar": "لييندا أسود",
    "name_en": "Leyenda Black",
    "descriptor_ar": "طقم مكتب لييندا باللون الأسود بتصميم التاج البيضاوي على قواعد سوداء",
    "descriptor_en": "The Leyenda desk set in black with its oval crown design over black bases",
    "story_ar": (
        "طقم مكتب لييندا باللون الأسود يجمع أدوات المكتب الأساسية في تكوين واحد متناسق "
        "بالكامل باللون الأسود المطفي مع لمسات الجلد، بخطوط هادئة تمنح المكتب حضورًا رسميًا أنيقًا."
    ),
    "story_en": (
        "The Leyenda desk set in black brings the essential desk pieces together in one "
        "fully coordinated composition of matte black with leather touches — quiet lines that "
        "give the desk a formal, elegant presence."
    ),
    "order": 15,
}

CARE_AR = (
    "يُنظّف بقطعة قماش ناعمة وجافة، ويُحفظ بعيدًا عن أشعة الشمس المباشرة ومصادر الحرارة والرطوبة."
)
CARE_EN = "Wipe with a soft, dry cloth. Keep away from direct sunlight, heat and humidity."

MATERIALS_BLACK = ("خشب أسود", "Black wood")
MATERIALS_BLACK_LEATHER = ("خشب أسود مع جلد أسود", "Black wood with black leather")
MATERIALS_BLACK_PLATE = ("خشب أسود مع لوحة معدنية", "Black wood with a metal plate")
MATERIALS_BLACK_METAL = ("خشب أسود ومعدن", "Black wood and metal")
MATERIALS_METAL = ("معدن", "Metal")
MATERIALS_CRYSTAL = ("كريستال مع قاعدة زجاجية سوداء", "Crystal with a black glass base")

# Twelve core pieces + an optional crystal stand, in display order.
# dims = (length, width, height) in cm; None = omitted.
PIECES = [
    {
        "slug": "leyenda-black-desk-pad",
        "name": ("دسك باد لييندا أسود", "Leyenda Black Desk Pad"),
        "type": "desk-pads",
        "dims": (59, Decimal("42.5"), None),
        "image": "Kent-LeyendaBlack-01-desk-pad.png",
        "materials": MATERIALS_BLACK_LEATHER,
        "short": (
            "سطح كتابة فاخر باللون الأسود بسطح جلدي وإطار يحمي المكتب ويمنحه حضورًا منظمًا.",
            "A fine black writing surface with a leather top and a frame that protects the desk "
            "and keeps it tidy.",
        ),
    },
    {
        "slug": "leyenda-black-nameplate",
        "name": ("حامل لوحة اسم لييندا أسود", "Leyenda Black Nameplate Holder"),
        "type": "nameplates",
        "dims": (None, None, None),
        "image": "Kent-LeyendaBlack-02-nameplate.png",
        "materials": MATERIALS_BLACK_PLATE,
        "short": (
            "حامل لوحة اسم باللون الأسود مع لوحة معدنية يعرّف بصاحب المكتب بحضور رسمي أنيق.",
            "A black nameplate holder with a metal plate that introduces the office holder with "
            "formal elegance.",
        ),
        "personalizable": True,
    },
    {
        "slug": "leyenda-black-document-tray",
        "name": ("صينية أوراق لييندا أسود", "Leyenda Black Document Tray"),
        "type": "trays-files",
        "dims": (30, 26, Decimal("10.5")),
        "image": "Kent-LeyendaBlack-03-document-tray.png",
        "materials": MATERIALS_BLACK,
        "short": (
            "صينية أوراق بطابقين باللون الأسود تنظّم الأوراق والملفات على المكتب.",
            "A two-tier black document tray that organizes papers and files.",
        ),
    },
    {
        "slug": "leyenda-black-tissue-box",
        "name": ("علبة مناديل لييندا أسود", "Leyenda Black Tissue Box"),
        "type": "boxes",
        "dims": (Decimal("27.5"), 17, 8),
        "image": "Kent-LeyendaBlack-04-tissue-box.png",
        "materials": MATERIALS_BLACK_LEATHER,
        "short": (
            "علبة مناديل أنيقة باللون الأسود بغطاء جلدي تضيف لمسة راقية إلى المكتب.",
            "An elegant black tissue box with a leather top that adds a refined touch to the desk.",
        ),
    },
    {
        "slug": "leyenda-black-pen-stand",
        "name": ("قاعدة قلمين لييندا أسود", "Leyenda Black Pen Stand"),
        "type": "pen-holders",
        "dims": (24, 11, 3),
        "image": "Kent-LeyendaBlack-05-pen-stand.png",
        "materials": MATERIALS_BLACK_METAL,
        "short": (
            "قاعدة بيضاوية باللون الأسود بقلمين تمنح المكتب حضورًا رسميًا أنيقًا.",
            "An oval black base with two pens that gives the desk a formal, elegant presence.",
        ),
    },
    {
        "slug": "leyenda-black-pen-holder",
        "name": ("حامل أقلام لييندا أسود", "Leyenda Black Pen Holder"),
        "type": "pen-holders",
        "dims": (11, 11, 12),
        "image": "Kent-LeyendaBlack-06-pen-holder.png",
        "materials": MATERIALS_BLACK,
        "short": (
            "حامل أقلام باللون الأسود على قاعدة يحفظ أدوات الكتابة في متناول اليد.",
            "A black pen holder on a base that keeps writing instruments close at hand.",
        ),
    },
    {
        "slug": "leyenda-black-phone-stand",
        "name": ("حامل موبايل لييندا أسود", "Leyenda Black Phone Stand"),
        "type": "accessories",
        "dims": (11, 10, Decimal("12.5")),
        "image": "Kent-LeyendaBlack-07-phone-stand.png",
        "materials": MATERIALS_BLACK,
        "short": (
            "حامل موبايل باللون الأسود بزاوية مريحة للعرض والشحن.",
            "A black phone stand at a comfortable angle for viewing and charging.",
        ),
    },
    {
        "slug": "leyenda-black-memo-holder",
        "name": ("حامل مكعب ورق لييندا أسود", "Leyenda Black Memo Cube Holder"),
        "type": "accessories",
        "dims": (Decimal("16.5"), Decimal("13.5"), 6),
        "image": "Kent-LeyendaBlack-08-memo-holder.png",
        "materials": MATERIALS_BLACK_LEATHER,
        "short": (
            "حامل مكعب ورق باللون الأسود بغطاء يحفظ أوراق الملاحظات في متناول اليد.",
            "A black memo cube holder with a lid that keeps note paper within easy reach.",
        ),
    },
    {
        "slug": "leyenda-black-note-holder",
        "name": ("حامل ورق ملاحظات لييندا أسود", "Leyenda Black Note Holder"),
        "type": "accessories",
        "dims": (Decimal("17.5"), 15, 6),
        "image": "Kent-LeyendaBlack-09-note-holder.png",
        "materials": MATERIALS_BLACK,
        "short": (
            "حامل ورق ملاحظات مفتوح باللون الأسود يرتّب الأوراق على المكتب.",
            "An open black note holder that keeps note paper neatly arranged.",
        ),
    },
    {
        "slug": "leyenda-black-letter-holder",
        "name": ("حامل خطابات لييندا أسود", "Leyenda Black Letter Holder"),
        "type": "accessories",
        "dims": (23, Decimal("9.5"), Decimal("7.5")),
        "image": "Kent-LeyendaBlack-10-letter-holder.png",
        "materials": MATERIALS_BLACK_METAL,
        "short": (
            "حامل خطابات باللون الأسود بمشبكين معدنيين يرتّب المظاريف والأوراق في أناقة.",
            "A black letter holder with two metal spikes that keeps mail and notes neatly arranged.",
        ),
    },
    {
        "slug": "leyenda-black-stamp-box",
        "name": ("علبة ختم لييندا أسود", "Leyenda Black Stamp Box"),
        "type": "boxes",
        "dims": (Decimal("13.5"), 8, Decimal("5.5")),
        "image": "Kent-LeyendaBlack-11-stamp-box.png",
        "materials": MATERIALS_BLACK,
        "short": (
            "علبة ختم باللون الأسود بغطاء منفصل وفتحة أمامية تحفظ الختم في مكانه على المكتب.",
            "A black stamp box with a lift-off lid and a front slot that keeps the stamp in its place.",
        ),
    },
    {
        "slug": "leyenda-black-letter-opener",
        "name": ("فتّاحة خطابات لييندا أسود", "Leyenda Black Letter Opener"),
        "type": "accessories",
        "dims": (None, None, None),
        "image": "Kent-LeyendaBlack-12-letter-opener.png",
        "materials": MATERIALS_METAL,
        "short": (
            "فتّاحة خطابات معدنية بمقبض أسود تفتح المظاريف بأناقة وسهولة.",
            "A metal letter opener with a black handle that opens envelopes neatly and easily.",
        ),
    },
    {
        "slug": "leyenda-black-crystal-stand",
        "name": ("ستاند كريستال لييندا أسود", "Leyenda Black Crystal Stand"),
        "type": "pen-holders",
        "dims": (None, None, None),
        "image": "Kent-LeyendaBlack-13-crystal-stand.png",
        "materials": MATERIALS_CRYSTAL,
        "short": (
            "ستاند كريستال بقاعدة زجاجية سوداء مع قلمين وساعة كريستال — يُباع مع الطقم أو منفردًا "
            "(قطعة اختيارية).",
            "A crystal stand with a black glass base, two pens and a crystal clock — sold with the "
            "set or on its own (an optional piece).",
        ),
    },
]

SET = {
    "slug": "leyenda-black-set",
    "name": ("طقم مكتب لييندا - أسود", "Leyenda Black Office Set"),
    "subtitle": ("طقم مكتب ١٢ قطعة", "12-piece desk set"),
    "piece_count": 12,
    "image": "Kent-LeyendaBlack-00-set-cover.png",
    "materials": MATERIALS_BLACK_LEATHER,
    "short": (
        "تفاصيل تمنح مكتبك طابعه — طقم مكتبي متكامل من اثنتي عشرة قطعة باللون الأسود المطفي "
        "مع لمسات الجلد الأنيقة، ويمكن إضافة ستاند الكريستال اختياريًا.",
        "Details that give your desk its character — a complete twelve-piece desk set in matte "
        "black with elegant leather touches, with an optional crystal stand.",
    ),
    "description": (
        "طقم مكتب لييندا باللون الأسود يجمع بين الأناقة الهادئة للون الأسود المطفي ولمسات الجلد "
        "على قواعد سوداء منسجمة. يضم اثنتي عشرة قطعة متناسقة لتنظيم المستندات وأدوات الكتابة "
        "والاحتياجات اليومية، ليمنح مساحة عملك مظهرًا مرتبًا ويجعل كل ما تحتاج إليه قريبًا منك. "
        "ويمكن تخصيص لوحة الاسم بالاسم أو المنصب أو الشعار. كما يتوفّر ستاند كريستال أنيق بقلمين "
        "وساعة يمكن اقتناؤه مع الطقم أو منفردًا.",
        "The Leyenda office set in black brings together the quiet elegance of matte black and "
        "leather touches over coordinated black bases. Its twelve pieces organize documents, "
        "writing instruments and daily essentials, giving your workspace a tidy look and keeping "
        "everything you need within reach. The nameplate can be personalized with a name, title "
        "or emblem. An elegant crystal stand with two pens and a clock is also available — with "
        "the set or on its own.",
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
    help = 'Seed the "طقم مكتب لييندا - أسود" (Leyenda Black) set, its 12 pieces + optional crystal stand.'

    def add_arguments(self, parser):
        parser.add_argument(
            "--images-dir",
            default=str(Path(settings.BASE_DIR) / "seed" / "images" / IMAGES_SUBDIR),
            help="Folder holding the Kent-LeyendaBlack-*.png photos.",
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
                f"Leyenda Black seeded: {c['created']} created, {c['updated']} updated, "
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
            "availability and purchasable flag from the admin (Sets / Pieces / Prices). "
            "The crystal stand is included as an optional component - remove it in the admin "
            "to sell the set without it."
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
