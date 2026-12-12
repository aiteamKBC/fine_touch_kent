"""
python manage.py seed_brown_walnut [--force]

Idempotent seed of the first real client set: "طقم خشب جوز بني" (Brown Walnut),
its ten pieces — each with structured centimetre measurements and a clean studio
photo — and the set components that link them.

It upserts everything by slug and only fills empty fields, so it never touches the
other collections or anything the admin has already edited. ``--force`` resets the
seeded fields (texts, flags, dimensions, relations) to the values here; it never
deletes images. Prices are left empty on purpose: the admin sets them later.

Photos come from ``backend/seed/images/Kent-Brown-Walnut/`` (the clean versions,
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

IMAGES_SUBDIR = Path("Kent-Brown-Walnut")

FINISH = {
    "slug": "walnut-brown",
    "name_ar": "جوز بني + أسود",
    "name_en": "Forest Brown + Black",
    "swatch_hex": "#6F4A2F",
    "swatch_image": "Kent-BrownWalnut-swatch.png",
}

COLLECTION = {
    "slug": "brown-walnut",
    "name_ar": "جوز بني",
    "name_en": "Brown Walnut",
    "descriptor_ar": "طقم مكتب كامل من خشب الجوز البني",
    "descriptor_en": "A complete desk set in brown walnut",
    "story_ar": (
        "طقم خشب جوز بني يجمع أدوات المكتب الأساسية في تكوين واحد متناسق من خشب الجوز "
        "البني الطبيعي، بخطوط هادئة ولمسة دافئة تمنح المكتب حضورًا أنيقًا ومنظمًا."
    ),
    "story_en": (
        "The Brown Walnut set brings the essential desk pieces together in one coordinated "
        "composition of natural brown walnut — quiet lines and a warm touch that give the "
        "desk an elegant, orderly presence."
    ),
    "order": 6,
}

CARE_AR = (
    "يُنظّف بقطعة قماش ناعمة وجافة، ويُحفظ بعيدًا عن أشعة الشمس المباشرة ومصادر الحرارة والرطوبة."
)
CARE_EN = "Wipe with a soft, dry cloth. Keep away from direct sunlight, heat and humidity."

MATERIALS_WOOD = ("خشب جوز بني طبيعي", "Natural brown walnut wood")
MATERIALS_WOOD_LEATHER = (
    "خشب جوز بني طبيعي مع جلد أسود",
    "Natural brown walnut wood with black leather",
)
MATERIALS_BRASS = ("نحاس مصقول", "Polished brass")

# slug · (ar, en) · product-type slug · (L, W, H) in cm (None = omit) · image file · materials
#   · (short_ar, short_en) · personalizable
PIECES = [
    {
        "slug": "brown-walnut-tissue-box",
        "name": ("علبة مناديل جوز بني", "Brown Walnut Tissue Box"),
        "type": "boxes",
        "dims": (26, 15, 7),
        "image": "Kent-BrownWalnut-01-tissue-box.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "علبة مناديل أنيقة من خشب الجوز البني الطبيعي تضيف لمسة دافئة إلى المكتب.",
            "An elegant tissue box in natural brown walnut that adds a warm touch to the desk.",
        ),
    },
    {
        "slug": "brown-walnut-pen-holder",
        "name": ("حامل أقلام جوز بني", "Brown Walnut Pen Holder"),
        "type": "pen-holders",
        "dims": (9, 9, 12),
        "image": "Kent-BrownWalnut-02-pen-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل أقلام من خشب الجوز البني الطبيعي يحفظ أدوات الكتابة في متناول اليد بترتيب أنيق.",
            "A brown walnut pen holder that keeps writing instruments close at hand.",
        ),
    },
    {
        "slug": "brown-walnut-desk-clock",
        "name": ("ساعة مكتب جوز بني", "Brown Walnut Desk Clock"),
        "type": "accessories",
        "dims": (12, 5, 12),
        "image": "Kent-BrownWalnut-03-desk-clock.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "ساعة مكتب من خشب الجوز البني الطبيعي بإطار كلاسيكي أنيق.",
            "A brown walnut desk clock with a classic, elegant face.",
        ),
    },
    {
        "slug": "brown-walnut-document-tray",
        "name": ("صينية أوراق جوز بني", "Brown Walnut Document Tray"),
        "type": "trays-files",
        "dims": (34, 24, 5),
        "image": "Kent-BrownWalnut-04-document-tray.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "صينية أوراق من خشب الجوز البني الطبيعي بقاعدة جلدية تنظّم الأوراق والملفات.",
            "A brown walnut document tray with a leather base to organize papers and files.",
        ),
    },
    {
        "slug": "brown-walnut-nameplate",
        "name": ("حامل لوحة اسم جوز بني", "Brown Walnut Nameplate Holder"),
        "type": "nameplates",
        "dims": (39, 8, 12),
        "image": "Kent-BrownWalnut-05-nameplate.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل لوحة اسم من خشب الجوز البني الطبيعي يعرّف بصاحب المكتب بحضور رسمي أنيق.",
            "A brown walnut nameplate holder that introduces the office holder with formal elegance.",
        ),
        "personalizable": True,
    },
    {
        "slug": "brown-walnut-desk-pad",
        "name": ("دسك باد جوز بني", "Brown Walnut Desk Pad"),
        "type": "desk-pads",
        "dims": (65, 40, None),
        "image": "Kent-BrownWalnut-06-desk-pad.png",
        "materials": MATERIALS_WOOD_LEATHER,
        "short": (
            "سطح كتابة فاخر بحاملين من خشب الجوز البني الطبيعي يحمي المكتب ويمنحه حضورًا منظمًا.",
            "A fine writing surface with brown walnut rails that protects the desk and keeps it tidy.",
        ),
    },
    {
        "slug": "brown-walnut-coaster-set",
        "name": ("طقم كوستر جوز بني", "Brown Walnut Coaster Set"),
        "type": "accessories",
        "dims": (10, 10, Decimal("4.5")),
        "image": "Kent-BrownWalnut-07-coaster-set.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "طقم كوستر من خشب الجوز البني الطبيعي مع حامل أنيق يحفظه مرتبًا.",
            "A brown walnut coaster set with an elegant holder that keeps it tidy.",
        ),
    },
    {
        "slug": "brown-walnut-memo-holder",
        "name": ("حامل ورق ملاحظات جوز بني", "Brown Walnut Memo Holder"),
        "type": "accessories",
        "dims": (14, 14, 5),
        "image": "Kent-BrownWalnut-08-memo-holder.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل ورق ملاحظات من خشب الجوز البني الطبيعي يحفظ الأوراق في متناول اليد.",
            "A brown walnut memo holder that keeps note paper within easy reach.",
        ),
    },
    {
        "slug": "brown-walnut-pen-stand",
        "name": ("حامل أقلام بقلمين جوز بني", "Brown Walnut Pen Stand with Two Pens"),
        "type": "pen-holders",
        "dims": (20, 9, 14),
        "image": "Kent-BrownWalnut-09-pen-stand.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل أقلام من خشب الجوز البني الطبيعي بقلمين ذهبيين وحامل للكروت أو الموبايل.",
            "A brown walnut pen stand with two gold pens and a card or phone slot.",
        ),
        "personalizable": True,
    },
    {
        "slug": "brown-walnut-phone-stand",
        "name": ("حامل موبايل جوز بني", "Brown Walnut Phone Stand"),
        "type": "accessories",
        "dims": (11, 9, 14),
        "image": "Kent-BrownWalnut-10-phone-stand.png",
        "materials": MATERIALS_WOOD,
        "short": (
            "حامل موبايل من خشب الجوز البني الطبيعي بزاوية مريحة للعرض.",
            "A brown walnut phone stand at a comfortable viewing angle.",
        ),
    },
    {
        # The 11th piece (from the full-set poster). Dimensions not supplied yet, and the photo
        # is a crop from the group shot — replace both from the admin when a clean one arrives.
        "slug": "brown-walnut-letter-opener",
        "name": ("فتاحة خطابات جوز بني", "Brown Walnut Letter Opener"),
        "type": "accessories",
        "dims": (None, None, None),
        "image": "Kent-BrownWalnut-11-letter-opener.png",
        "materials": MATERIALS_BRASS,
        "short": (
            "فتاحة خطابات من النحاس المصقول تكمل الطقم بلمسة كلاسيكية أنيقة.",
            "A polished brass letter opener that completes the set with a classic touch.",
        ),
    },
]

SET = {
    "slug": "brown-walnut-set",
    "name": ("طقم خشب جوز بني", "Brown Walnut Set"),
    "subtitle": ("طقم مكتب ١١ قطعة", "11-piece desk set"),
    "piece_count": 11,
    "price_egp": Decimal("25000"),
    "image": "Kent-BrownWalnut-00-set-cover.png",
    "materials": MATERIALS_WOOD,
    "short": (
        "تفاصيل تمنح مكتبك طابعه — طقم مكتبي متكامل من خشب الجوز بدرجاته البنية الدافئة "
        "والتفاصيل المعدنية الأنيقة.",
        "Details that give your desk its character — a complete desk set in warm brown walnut "
        "with elegant metal accents.",
    ),
    "description": (
        "طقم مكتبي متكامل يجمع بين جمال خشب اللوز بدرجاته البنية الدافئة والتفاصيل المعدنية "
        "الأنيقة. يضم قطعًا متناسقة لتنظيم المستندات وأدوات الكتابة والاحتياجات اليومية، ليمنح "
        "مساحة عملك مظهرًا مرتبًا ويجعل كل ما تحتاج إليه قريبًا إليك منك. ويمكن تخصيص لوحة الاسم "
        "بالاسم أو المنصب أو الشعار.",
        "A complete desk set that brings together the beauty of warm brown walnut wood and "
        "elegant metal details. Its coordinated pieces organize documents, writing instruments "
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
    help = 'Seed the "طقم خشب جوز بني" (Brown Walnut) set, its 10 pieces and components.'

    def add_arguments(self, parser):
        parser.add_argument(
            "--images-dir",
            default=str(Path(settings.BASE_DIR) / "seed" / "images" / IMAGES_SUBDIR),
            help="Folder holding the Kent-BrownWalnut-*.png photos.",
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
                f"Brown Walnut seeded: {c['created']} created, {c['updated']} updated, "
                f"{c['unchanged']} unchanged, {c['images']} images, "
                f"{c['components']} set components."
            )
        )
        if self.missing:
            self.stdout.write(self.style.WARNING("Missing image files (skipped):"))
            for path in self.missing:
                self.stdout.write(f"  - {path}")
        self.stdout.write(
            "Set price is published (25,000 EGP, show-price on, purchasable off). The letter "
            "opener still needs a clean studio photo and its dimensions - add them in the admin "
            "(Pieces -> Brown Walnut Letter Opener)."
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
                "order": 90,
            },
            self.force,
        )
        # Two-tone swatch (forest brown + black) so the one chip shows both of the set's colours.
        if self.force or not obj.swatch_image:
            source = self._source(FINISH["swatch_image"])
            if source is not None:
                with source.open("rb") as fh:
                    obj.swatch_image.save(source.name, File(fh), save=False)
                obj.save(update_fields=["swatch_image", "updated_at"])
                self.counts["images"] += 1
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
            "price_egp": SET["price_egp"],
            "order": 1,
        }
        product, status = upsert(Product, SET["slug"], values, self.force)
        if status == "created" or self.force:
            product.is_full_set = True
            product.is_personalizable = True
            product.is_active = True
            product.track_stock = False
            # The set's price is published (shown on the site); direct checkout stays off so the
            # high-value set goes through a quote. The admin can turn on "purchasable".
            product.show_price = True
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
