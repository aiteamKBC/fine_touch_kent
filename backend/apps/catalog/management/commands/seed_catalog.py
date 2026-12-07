"""
python manage.py seed_catalog [--images-dir PATH] [--force]

Idempotent seed of product types, finishes, collections and products (spec §16),
upserting by slug and importing images from backend/seed/images/.

By default it only creates missing objects and fills empty fields, so re-running it
never overwrites what the client edited in the admin. ``--force`` resets the seeded
fields (texts, flags, relations) to the seed values; it never deletes images.
"""

from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.catalog import seed_data as data
from apps.catalog.models import Collection, Finish, Product, ProductImage, ProductType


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
    help = "Seed the catalog (types, finishes, collections, products, images) — spec §16."

    def add_arguments(self, parser):
        parser.add_argument(
            "--images-dir",
            default=str(Path(settings.BASE_DIR) / "seed" / "images"),
            help="Folder holding Shopify-Images/ and Shopify-Filora-White/.",
        )
        parser.add_argument(
            "--force",
            action="store_true",
            help="Overwrite seeded fields even if they were edited in the admin.",
        )

    def handle(self, *args, images_dir, force, **options):
        self.images_dir = Path(images_dir)
        if not self.images_dir.is_dir():
            raise CommandError(
                f"Images folder not found: {self.images_dir}. Unzip Kent-Shopify-Images.zip there."
            )
        self.force = force
        self.counts = {"created": 0, "updated": 0, "unchanged": 0, "images": 0}
        self.missing: list[str] = []

        with transaction.atomic():
            types = self.seed_types()
            finishes = self.seed_finishes()
            collections = self.seed_collections()
            self.seed_products(types, finishes, collections)

        c = self.counts
        self.stdout.write(
            self.style.SUCCESS(
                f"Catalog seeded: {c['created']} created, {c['updated']} updated, "
                f"{c['unchanged']} unchanged, {c['images']} images imported."
            )
        )
        if self.missing:
            self.stdout.write(self.style.WARNING("Missing image files (skipped):"))
            for path in self.missing:
                self.stdout.write(f"  - {path}")
        targets = [p["slug"] for p in data.PRODUCTS if p.get("purchasable_target")]
        self.stdout.write(
            "TODO: set prices in the admin, then enable 'purchasable' for: " + ", ".join(targets)
        )
        self.stdout.write("Product copy is placeholder text - filter Products by 'copy review'.")

    # ------------------------------------------------------------------ helpers

    def _track(self, status):
        self.counts[status] += 1

    def _source(self, rel_path):
        path = self.images_dir / rel_path
        if not path.is_file():
            self.missing.append(rel_path)
            return None
        return path

    # ------------------------------------------------------------------ steps

    def seed_types(self):
        out = {}
        for order, (slug, ar, en) in enumerate(data.PRODUCT_TYPES, start=1):
            obj, status = upsert(
                ProductType, slug, {"name_ar": ar, "name_en": en, "order": order}, self.force
            )
            self._track(status)
            out[slug] = obj
        return out

    def seed_finishes(self):
        out = {}
        for order, (slug, ar, en, hex_) in enumerate(data.FINISHES, start=1):
            values = {"name_ar": ar, "name_en": en, "swatch_hex": hex_, "order": order}
            obj, status = upsert(Finish, slug, values, self.force)
            self._track(status)
            out[slug] = obj
        return out

    def seed_collections(self):
        out = {}
        for order, spec in enumerate(data.COLLECTIONS, start=1):
            values = {
                "name_ar": spec["name"][0],
                "name_en": spec["name"][1],
                "descriptor_ar": spec["descriptor"][0],
                "descriptor_en": spec["descriptor"][1],
                "story_ar": spec["story"][0],
                "story_en": spec["story"][1],
                "order": order,
            }
            obj, status = upsert(Collection, spec["slug"], values, self.force)
            if status == "created" or self.force:
                obj.is_featured = spec.get("is_featured", False)
                obj.is_active = True
                obj.save(update_fields=["is_featured", "is_active", "updated_at"])
            self._track(status)
            self.attach_collection_images(obj, spec["image"])
            out[spec["slug"]] = obj
        return out

    def attach_collection_images(self, collection, rel_path):
        """Cover and hero start as the same set render, stored once on disk."""
        fields = [f for f in ("cover_image", "hero_image") if not getattr(collection, f)]
        if not fields:
            return
        stored = next(
            (getattr(collection, f).name for f in ("cover_image", "hero_image") if f not in fields),
            None,
        )
        if stored is None:
            source = self._source(rel_path)
            if source is None:
                return
            with source.open("rb") as fh:
                stored = collection.cover_image.storage.save(
                    collection.cover_image.field.generate_filename(collection, source.name),
                    File(fh),
                )
            self.counts["images"] += 1
        for field in fields:
            getattr(collection, field).name = stored
        collection.save(update_fields=[*fields, "updated_at"])

    def seed_products(self, types, finishes, collections):
        order_in_collection: dict[str, int] = {}
        for spec in data.PRODUCTS:
            coll = spec["collection"]
            order_in_collection[coll] = order_in_collection.get(coll, 0) + 1
            name_ar, name_en = spec["name"]
            personalizable = spec.get("is_personalizable", False)
            purchasable_target = spec.get("purchasable_target", False)

            notes = data.COPY_REVIEW_NOTE
            if purchasable_target:
                notes += "\n" + data.PRICE_TODO_NOTE

            values = {
                "name_ar": name_ar,
                "name_en": name_en,
                "subtitle_ar": spec.get("subtitle", ("", ""))[0],
                "subtitle_en": spec.get("subtitle", ("", ""))[1],
                **data.product_copy(spec["type"], spec["finish"], name_ar, name_en, personalizable),
                "collection": collections[coll],
                "product_type": types[spec["type"]],
                "default_finish": finishes[spec["finish"]],
                "piece_count": spec.get("piece_count"),
                "order": order_in_collection[coll],
                "internal_notes": notes,
            }
            flags = {
                "is_full_set": spec.get("is_full_set", False),
                "is_personalizable": personalizable,
                "is_featured": spec.get("featured", False),
                # Purchasable targets show their price once set; they stay non-purchasable
                # until the admin enters one (model validation, spec §16.4).
                "show_price": purchasable_target,
                "is_purchasable": False,
                "is_active": True,
            }
            product, status = upsert(Product, spec["slug"], values, self.force)
            if status == "created" or self.force:
                for field, value in flags.items():
                    setattr(product, field, value)
                product.save()
            self._track(status)

            wanted = [finishes[s] for s in spec["finishes"]]
            if self.force or not product.finishes.exists():
                product.finishes.set(wanted)

            self.attach_product_images(product, spec, finishes)

    def attach_product_images(self, product, spec, finishes):
        existing = [Path(img.image.name).stem for img in product.images.all()]
        name_ar, name_en = spec["name"]
        for order, (rel_path, finish_slug, is_primary) in enumerate(spec["images"], start=1):
            stem = Path(rel_path).stem
            # Django may append a random suffix on name clashes, hence startswith.
            if any(e == stem or e.startswith(f"{stem}_") for e in existing):
                continue
            source = self._source(rel_path)
            if source is None:
                continue
            finish = finishes[finish_slug] if finish_slug else None
            suffix_ar = f" — {finish.name_ar}" if finish else ""
            suffix_en = f" — {finish.name_en}" if finish else ""
            image = ProductImage(
                product=product,
                finish=finish,
                order=order,
                is_primary=is_primary,
                alt_ar=f"{name_ar}{suffix_ar}",
                alt_en=f"{name_en}{suffix_en}",
            )
            with source.open("rb") as fh:
                image.image.save(source.name, File(fh), save=False)
            image.save()
            self.counts["images"] += 1
