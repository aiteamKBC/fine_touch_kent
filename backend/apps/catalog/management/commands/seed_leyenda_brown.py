"""
python manage.py seed_leyenda_brown [--force]

Idempotent seed of the client set "طقم مكتب لييندا (بني)" (Leyenda Brown Office
Set) — the brown colour twin of the natural-beech "لييندا" (leyenda) set, with the
same oval-crown design in a warm reddish-brown wood on black bases and black
leather accents. Ten coordinated pieces, each with structured centimetre
measurements and a clean, arrow-free studio photo, plus the set components that
link them. A Kent nameplate holder is added as an OPTIONAL component (labelled
"اختياري").

It upserts everything by slug and only fills empty fields, so it never touches the
natural-beech "leyenda" set or any other collection, and never overwrites anything
the admin has already edited. ``--force`` resets the seeded fields to the values
here; it never deletes images.

Prices are left empty on purpose and ``show_price`` is off on the set and every
piece: the admin sets the price, availability and purchasability later, and can
replace or remove any photo from the admin.

Photos come from ``backend/seed/images/Kent-Leyenda-Brown/`` (clean, without the
measurement arrows). The set cover and every piece sit on a pure-white background;
the listing surfaces tint them to the tile tone via CSS ``mix-blend-mode:
multiply``, so no colour is baked into the images.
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

IMAGES_SUBDIR = Path("Kent-Leyenda-Brown")

FINISH = {
    "slug": "leyenda-brown-wood",
    "name_ar": "لييندا بني",
    "name_en": "Leyenda Brown",
    "swatch_hex": "#6E3A20",
    "order": 101,
}

COLLECTION = {
    "slug": "leyenda-brown",
    "name_ar": "لييندا بني",
    "name_en": "Leyenda Brown",
    "descriptor_ar": "طقم مكتب لييندا باللون البني بتصميم التاج البيضاوي على قواعد سوداء",
    "descriptor_en": "The Leyenda desk set in brown with its oval-crown design on black bases",
    "story_ar": (
        "طقم مكتب لييندا بني يجمع أدوات المكتب الأساسية في تكوين واحد متناسق من الخشب البني "
        "الدافئ وتصميم التاج البيضاوي المميّز على قواعد سوداء ولمسات من الجلد الأسود، ليمنح "
        "المكتب حضورًا راقيًا ومنظمًا."
    ),
    "story_en": (
        "The Leyenda brown desk set brings the essential desk pieces together in one coordinated "
        "composition of warm brown wood with its signature oval-crown design on black bases and "
        "black leather accents — a refined, orderly presence."
    ),
    "order": 15,
}

CARE_AR = (
    "يُنظّف بقطعة قماش ناعمة وجافة، ويُحفظ بعيدًا عن أشعة الشمس المباشرة ومصادر الحرارة والرطوبة."
)
CARE_EN = "Wipe with a soft, dry cloth. Keep away from direct sunlight, heat and humidity."

MATERIALS_WOOD = ("خشب بني", "Brown wood")
MATERIALS_WOOD_LEATHER = ("خشب بني مع جلد أسود", "Brown wood with black leather")
MATERIALS_WOOD_PLATE = ("خشب بني مع لوحة معدنية", "Brown wood with a metal plate")
MATERIALS_WOOD_METAL = ("خشب بني ومعدن", "Brown wood and metal")
MATERIALS_METAL = ("معدن", "Metal")

# Ten core pieces + one optional, in display order.
# dims = (length, width, height) in cm; None = omitted. optional=True => labelled اختياري.
PIECES = [
    {
        "slug": "leyenda-brown-desk-pad",
        "name": ("دسك باد لييندا بني", "Leyenda Brown Desk Pad"),
        "type": "desk-pads",
        "dims": (59, Decimal("42.5"), None),
        "image": "Kent-LeyendaBrown-01-desk-pad.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "سطح كتابة فاخر بسطح جلد أسود وحافة خشبية باللون البني يحمي المكتب ويمنحه حضورًا منظمًا.",
            "A fine writing surface with a black leather top and a brown wooden rail that protects "
            "the desk and keeps it tidy.",
        ),
    },
    {
        "slug": "leyenda-brown-tissue-box",
        "name": ("علبة مناديل لييندا بني", "Leyenda Brown Tissue Box"),
        "type": "boxes",
        "dims": (Decimal("27.5"), 17, 8),
        "image": "Kent-LeyendaBrown-02-tissue-box.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "علبة مناديل أنيقة باللون البني على قاعدة سوداء تضيف لمسة راقية إلى المكتب.",
            "An elegant brown tissue box on a black base that adds a refined touch to the desk.",
        ),
    },
    {
        "slug": "leyenda-brown-document-tray",
        "name": ("صينية أوراق لييندا بني", "Leyenda Brown Document Tray"),
        "type": "trays-files",
        "dims": (30, 26, Decimal("10.5")),
        "image": "Kent-LeyendaBrown-03-document-tray.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "صينية أوراق بطابقين تنظّم الأوراق والملفات على المكتب بجوانب خشبية باللون البني.",
            "A two-tier document tray with brown wooden sides that organizes papers and files.",
        ),
    },
    {
        "slug": "leyenda-brown-pen-stand",
        "name": ("قاعدة قلمين لييندا بني", "Leyenda Brown Two-Pen Stand"),
        "type": "pen-holders",
        "dims": (24, 11, 3),
        "image": "Kent-LeyendaBrown-04-pen-stand.png",
        "materials": MATERIALS_WOOD_METAL,
        "short": (
            "قاعدة بيضاوية باللون البني تحمل قلمين ذهبيين بحضور رسمي أنيق على المكتب.",
            "A brown oval base that holds two gold pens with a formal, elegant presence on the desk.",
        ),
    },
    {
        "slug": "leyenda-brown-pen-holder",
        "name": ("حامل أقلام لييندا بني", "Leyenda Brown Pen Holder"),
        "type": "pen-holders",
        "dims": (11, 11, 12),
        "image": "Kent-LeyendaBrown-05-pen-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل أقلام باللون البني على قاعدة سوداء يحفظ أدوات الكتابة في متناول اليد.",
            "A brown pen holder on a black base that keeps writing instruments close at hand.",
        ),
    },
    {
        "slug": "leyenda-brown-phone-stand",
        "name": ("حامل موبايل لييندا بني", "Leyenda Brown Phone Stand"),
        "type": "accessories",
        "dims": (11, 10, Decimal("12.5")),
        "image": "Kent-LeyendaBrown-06-phone-stand.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل موبايل باللون البني على قاعدة سوداء بزاوية مريحة للعرض والشحن.",
            "A brown phone stand on a black base at a comfortable angle for viewing and charging.",
        ),
    },
    {
        "slug": "leyenda-brown-memo-holder",
        "name": ("حامل مكعب ورق لييندا بني", "Leyenda Brown Memo Cube Holder"),
        "type": "accessories",
        "dims": (Decimal("16.5"), Decimal("13.5"), 6),
        "image": "Kent-LeyendaBrown-07-memo-holder.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "حامل مكعب ورق باللون البني بسطح جلدي أسود يحفظ أوراق الملاحظات في متناول اليد.",
            "A brown memo-cube holder with a black leather top that keeps note paper within reach.",
        ),
    },
    {
        "slug": "leyenda-brown-note-holder",
        "name": ("حامل ورق ملاحظات لييندا بني", "Leyenda Brown Note Holder"),
        "type": "accessories",
        "dims": (Decimal("17.5"), 15, 6),
        "image": "Kent-LeyendaBrown-08-note-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل ورق ملاحظات مفتوح باللون البني على قاعدة سوداء يرتّب الأوراق على المكتب.",
            "An open brown note holder on a black base that keeps notes neatly arranged.",
        ),
    },
    {
        "slug": "leyenda-brown-stamp-box",
        "name": ("علبة ختم لييندا بني", "Leyenda Brown Stamp Box"),
        "type": "boxes",
        "dims": (Decimal("13.5"), 8, Decimal("5.5")),
        "image": "Kent-LeyendaBrown-09-stamp-box.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "علبة ختم باللون البني بغطاء وفتحة أمامية تحفظ الأختام في متناول اليد.",
            "A brown stamp box with a lid and a front slot that keeps stamps within reach.",
        ),
    },
    {
        "slug": "leyenda-brown-letter-opener",
        "name": ("فتاحة خطابات لييندا بني", "Leyenda Brown Letter Opener"),
        "type": "accessories",
        "dims": (None, None, None),
        "image": "Kent-LeyendaBrown-10-letter-opener.png",
        "materials": MATERIALS_METAL,
        "short": (
            "فتاحة خطابات معدنية بلون برونزي بمقبض مزخرف يحمل اسم كنت لفتح المظاريف بأناقة.",
            "A bronze-toned metal letter opener with an ornate Kent handle that opens envelopes "
            "with elegance.",
        ),
    },
    {
        "slug": "leyenda-brown-nameplate",
        "name": ("حامل اسم لييندا بني (اختياري)", "Leyenda Brown Nameplate Holder (optional)"),
        "type": "nameplates",
        "dims": (None, None, None),
        "image": "Kent-LeyendaBrown-11-nameplate.png",
        "materials": MATERIALS_WOOD_PLATE,
        "optional": True,
        "personalizable": True,
        "short": (
            "حامل لوحة اسم باللون البني مع لوحة معدنية ذهبية يُضاف للطقم اختياريًا ويمكن تخصيصه "
            "بالاسم أو المنصب أو الشعار.",
            "A brown nameplate holder with a gold metal plate — an optional addition to the set, "
            "and can be personalized with a name, title or emblem.",
        ),
    },
]

SET = {
    "slug": "leyenda-brown-set",
    "name": ("طقم مكتب لييندا بني", "Leyenda Brown Office Set"),
    "subtitle": ("طقم مكتب ١٠ قطع", "10-piece desk set"),
    "piece_count": 10,
    "image": "Kent-LeyendaBrown-00-set-cover.png",
    "materials": MATERIALS_WOOD_LEATHER,
    "short": (
        "تفاصيل تمنح مكتبك طابعه — طقم مكتبي متكامل من عشر قطع باللون البني الدافئ وتصميم "
        "التاج البيضاوي المميّز، مع قلمين ذهبيين.",
        "Details that give your desk its character — a complete ten-piece desk set in warm brown "
        "with the signature oval-crown design, and two gold pens.",
    ),
    "description": (
        "طقم مكتب لييندا بني يجمع بين دفء الخشب باللون البني وتصميم التاج البيضاوي المميّز على "
        "قواعد سوداء ولمسات الجلد الأسود. يضم عشر قطع متناسقة لتنظيم المستندات وأدوات الكتابة "
        "والاحتياجات اليومية مع قلمين ذهبيين، ليمنح مساحة عملك مظهرًا مرتبًا. ويمكن أن يُضاف إليه "
        "اختياريًا حامل لوحة اسم كنت أو استاند كريستال للأقلام.",
        "The Leyenda brown office set brings together the warmth of brown wood, the signature "
        "oval-crown design on black bases, and black leather details. Its ten coordinated pieces "
        "organize documents, writing instruments and daily essentials — with two gold pens — giving "
        "your workspace a tidy look. A Kent nameplate holder or a crystal pen stand can be added "
        "to the set as an option.",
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
    help = 'Seed the "طقم مكتب لييندا بني" (Leyenda Brown) set, its 10 pieces (+ optional nameplate) and components.'

    def add_arguments(self, parser):
        parser.add_argument(
            "--images-dir",
            default=str(Path(settings.BASE_DIR) / "seed" / "images" / IMAGES_SUBDIR),
            help="Folder holding the Kent-LeyendaBrown-*.png photos.",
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
                f"Leyenda Brown seeded: {c['created']} created, {c['updated']} updated, "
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
