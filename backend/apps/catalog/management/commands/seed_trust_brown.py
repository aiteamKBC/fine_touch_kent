"""
python manage.py seed_trust_brown [--force]

Idempotent seed of the sixth real client set: "طقم مكتب تراست بني" (Trust Brown) —
a mahogany-brown + black desk set of thirteen pieces, each with structured
centimetre measurements and a clean, arrow-free studio photo, plus the set
components that link them.

It upserts everything by slug and only fills empty fields, so it never touches the
other collections (brown-walnut / linora / trust / silver / trust-black) or anything
the admin has already edited. ``--force`` resets the seeded fields to the values
here; it never deletes images.

Prices are left empty on purpose and ``show_price`` is off on the set and every
piece: the admin sets the price, availability and purchasability later, and can
replace or remove any photo from the admin.

Photos come from ``backend/seed/images/Kent-Trust-Brown/`` (the clean versions,
without the measurement arrows — the sizes live in the structured fields and the
site writes them as text under each piece). The set cover already has the site's
ivory #F0E7DA baked in, like the other five covers.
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

IMAGES_SUBDIR = Path("Kent-Trust-Brown")

FINISH = {
    "slug": "trust-brown",
    "name_ar": "تراست بني + أسود",
    "name_en": "Trust Brown + Black",
    "swatch_hex": "#6B2E27",
    "order": 95,
}

COLLECTION = {
    "slug": "trust-brown",
    "name_ar": "تراست بني",
    "name_en": "Trust Brown",
    "descriptor_ar": "طقم مكتب كامل باللون البني مع قاعدة جلدية سوداء",
    "descriptor_en": "A complete desk set in brown with a black leather base",
    "story_ar": (
        "طقم مكتب تراست بني يجمع أدوات المكتب الأساسية في تكوين واحد متناسق باللون البني "
        "اللامع مع تفاصيل سوداء وقاعدة جلدية، بخطوط هادئة ولمسة راقية تمنح المكتب حضورًا "
        "رسميًا ومنظمًا."
    ),
    "story_en": (
        "The Trust Brown set brings the essential desk pieces together in one coordinated "
        "composition of glossy brown with black detailing and a leather base — quiet lines "
        "and a refined touch that give the desk a formal, orderly presence."
    ),
    "order": 9,
}

CARE_AR = (
    "يُنظّف بقطعة قماش ناعمة وجافة، ويُحفظ بعيدًا عن أشعة الشمس المباشرة ومصادر الحرارة والرطوبة."
)
CARE_EN = "Wipe with a soft, dry cloth. Keep away from direct sunlight, heat and humidity."

MATERIALS_WOOD = ("خشب بني فاخر بلمسة لامعة", "Fine brown wood with a glossy finish")
MATERIALS_WOOD_LEATHER = (
    "خشب بني فاخر مع جلد أسود",
    "Fine brown wood with black leather",
)
MATERIALS_BRASS_WOOD = ("نحاس وخشب", "Polished brass and wood")
MATERIALS_CRYSTAL = ("كريستال ومعدن", "Crystal and metal")

# Thirteen pieces, in display order. dims = (length, width, height) in cm; None = omitted.
PIECES = [
    {
        "slug": "trust-brown-desk-pad",
        "name": ("قاعدة مكتب جلدية تراست بني", "Trust Brown Leather Desk Pad"),
        "type": "desk-pads",
        "dims": (60, 40, None),
        "image": "Kent-TrustBrown-01-desk-pad.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "قاعدة مكتب جلدية واسعة بحافة بنية تحمي سطح المكتب وتمنحه حضورًا منظمًا.",
            "A wide leather desk pad with a brown edge that protects the desk and keeps it tidy.",
        ),
    },
    {
        "slug": "trust-brown-nameplate",
        "name": ("حامل لوحة اسم تراست بني", "Trust Brown Nameplate Holder"),
        "type": "nameplates",
        "dims": (38, None, 15),
        "image": "Kent-TrustBrown-02-nameplate.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل لوحة اسم باللون البني يعرّف بصاحب المكتب بحضور رسمي أنيق.",
            "A brown nameplate holder that introduces the office holder with formal elegance.",
        ),
        "personalizable": True,
    },
    {
        "slug": "trust-brown-document-tray",
        "name": ("درج مستندات تراست بني", "Trust Brown Document Tray"),
        "type": "trays-files",
        "dims": (30, 26, 10),
        "image": "Kent-TrustBrown-03-document-tray.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "درج مستندات من طبقتين بواجهة بنية وقاعدة سوداء ينظّم الأوراق والملفات.",
            "A two-tier document tray with a brown front and black base to organize papers and files.",
        ),
    },
    {
        "slug": "trust-brown-tissue-box",
        "name": ("علبة مناديل تراست بني", "Trust Brown Tissue Box"),
        "type": "boxes",
        "dims": (27, None, 9),
        "image": "Kent-TrustBrown-04-tissue-box.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "علبة مناديل أنيقة باللون البني تضيف لمسة راقية إلى المكتب.",
            "An elegant brown tissue box that adds a refined touch to the desk.",
        ),
    },
    {
        "slug": "trust-brown-card-tray",
        "name": ("منظّم مكتب تراست بني", "Trust Brown Desk Organizer Tray"),
        "type": "trays-files",
        "dims": (27, None, 6),
        "image": "Kent-TrustBrown-05-card-tray.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "منظّم مكتب باللون البني بحامل معدني يجمع الكروت والملاحظات في متناول اليد.",
            "A brown desk organizer tray with a metal clip that keeps cards and notes within reach.",
        ),
    },
    {
        "slug": "trust-brown-pen-holder",
        "name": ("حامل أقلام تراست بني", "Trust Brown Pen Holder"),
        "type": "pen-holders",
        "dims": (9, None, 12),
        "image": "Kent-TrustBrown-06-pen-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل أقلام باللون البني يحفظ أدوات الكتابة في متناول اليد بترتيب أنيق.",
            "A brown pen holder that keeps writing instruments close at hand.",
        ),
    },
    {
        "slug": "trust-brown-letter-holder",
        "name": ("حامل رسائل تراست بني", "Trust Brown Letter Holder"),
        "type": "accessories",
        "dims": (20, None, 7),
        "image": "Kent-TrustBrown-07-letter-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل رسائل بخانتين باللون البني على قاعدة سوداء يرتّب الرسائل والمظاريف.",
            "A two-slot brown letter holder on a black base that organizes letters and envelopes.",
        ),
    },
    {
        "slug": "trust-brown-memo-holder",
        "name": ("حامل ورق ملاحظات تراست بني", "Trust Brown Memo Holder"),
        "type": "accessories",
        "dims": (14, None, 7),
        "image": "Kent-TrustBrown-08-memo-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل ورق ملاحظات باللون البني يحفظ الأوراق في متناول اليد.",
            "A brown memo holder that keeps note paper within easy reach.",
        ),
    },
    {
        "slug": "trust-brown-coaster-set",
        "name": ("طقم كوستر تراست بني", "Trust Brown Coaster Set"),
        "type": "accessories",
        "dims": (13, None, 6),
        "image": "Kent-TrustBrown-09-coaster-set.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "طقم كوستر باللون البني مع حامل أنيق يحفظه مرتبًا.",
            "A brown coaster set with an elegant holder that keeps it tidy.",
        ),
    },
    {
        "slug": "trust-brown-stamp-box",
        "name": ("علبة ختم تراست بني", "Trust Brown Stamp Box"),
        "type": "boxes",
        "dims": (12, None, 7),
        "image": "Kent-TrustBrown-10-stamp-box.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "علبة ختم باللون البني على قاعدة سوداء تحفظ الختم بأناقة.",
            "A brown stamp box on a black base that keeps the stamp neatly in place.",
        ),
    },
    {
        "slug": "trust-brown-phone-stand",
        "name": ("حامل موبايل تراست بني", "Trust Brown Phone Stand"),
        "type": "accessories",
        "dims": (10, None, 14),
        "image": "Kent-TrustBrown-11-phone-stand.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل موبايل باللون البني بزاوية مريحة للعرض.",
            "A brown phone stand at a comfortable viewing angle.",
        ),
    },
    {
        "slug": "trust-brown-desk-clock",
        "name": ("ساعة كريستال تراست بني", "Trust Brown Crystal Clock"),
        "type": "accessories",
        "dims": (Decimal("7.8"), 4, 3),
        "image": "Kent-TrustBrown-12-desk-clock.png",
        "materials": MATERIALS_CRYSTAL,
        "short": (
            "ساعة مكتب من الكريستال على شكل ألماسة بقاعدة سوداء ومينا كلاسيكية.",
            "A diamond-shaped crystal desk clock on a black base with a classic face.",
        ),
    },
    {
        "slug": "trust-brown-letter-opener",
        "name": ("فتاحة خطابات تراست بني", "Trust Brown Letter Opener"),
        "type": "accessories",
        "dims": (13, None, None),
        "image": "Kent-TrustBrown-13-letter-opener.png",
        "materials": MATERIALS_BRASS_WOOD,
        "short": (
            "فتاحة خطابات بنصل نحاسي ومقبض خشبي بني تكمل الطقم بلمسة كلاسيكية.",
            "A letter opener with a brass blade and a brown wooden handle that completes the set.",
        ),
    },
]

SET = {
    "slug": "trust-brown-set",
    "name": ("طقم مكتب تراست بني", "Trust Brown Office Set"),
    "subtitle": ("طقم مكتب ١٣ قطعة", "13-piece desk set"),
    "piece_count": 13,
    "image": "Kent-TrustBrown-00-set-cover.png",
    "materials": MATERIALS_WOOD_LEATHER,
    "short": (
        "طقم مكتب متكامل من ثلاث عشرة قطعة باللون البني اللامع مع قاعدة جلدية سوداء — "
        "تفاصيل متناسقة تمنح مكتبك طابعًا رسميًا ومنظمًا.",
        "A complete thirteen-piece desk set in glossy brown with a black leather base — "
        "coordinated details that give your desk a formal, orderly character.",
    ),
    "description": (
        "طقم مكتب تراست بني طقم متكامل يجمع أدوات المكتب الأساسية في تكوين واحد متناسق "
        "باللون البني اللامع مع قاعدة جلدية سوداء وتفاصيل معدنية أنيقة. يضم ثلاث عشرة قطعة "
        "لتنظيم المستندات وأدوات الكتابة والاحتياجات اليومية، إلى جانب ساعة كريستال وحامل "
        "لوحة اسم يمكن تخصيصه بالاسم أو المنصب أو الشعار، ليمنح مساحة عملك مظهرًا مرتبًا "
        "وحضورًا رسميًا.",
        "The Trust Brown office set is a complete composition that brings the essential desk "
        "pieces together in coordinated glossy brown with a black leather base and elegant "
        "metal accents. Its thirteen pieces organize documents, writing instruments and daily "
        "essentials — alongside a crystal clock and a nameplate holder that can be personalized "
        "with a name, title or emblem — giving your workspace a tidy look and a formal presence.",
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
    help = 'Seed the "طقم مكتب تراست بني" (Trust Brown) set, its 13 pieces and components.'

    def add_arguments(self, parser):
        parser.add_argument(
            "--images-dir",
            default=str(Path(settings.BASE_DIR) / "seed" / "images" / IMAGES_SUBDIR),
            help="Folder holding the Kent-TrustBrown-*.png photos.",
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
                f"Trust Brown seeded: {c['created']} created, {c['updated']} updated, "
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
