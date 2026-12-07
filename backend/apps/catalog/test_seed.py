import io
import tempfile
from pathlib import Path

from django.core.management import call_command
from django.test import TestCase

from . import seed_data
from .models import Collection, Finish, Product, ProductImage, ProductType
from .testing import TempMediaMixin, jpeg_bytes


def required_image_paths():
    paths = {c["image"] for c in seed_data.COLLECTIONS}
    for product in seed_data.PRODUCTS:
        paths.update(path for path, _, _ in product["images"])
    return sorted(paths)


class SeedCatalogTests(TempMediaMixin, TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._images = tempfile.TemporaryDirectory(prefix="kent-seed-")
        cls.images_dir = Path(cls._images.name)
        for rel in required_image_paths():
            target = cls.images_dir / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(jpeg_bytes(32, 32))

    @classmethod
    def tearDownClass(cls):
        cls._images.cleanup()
        super().tearDownClass()

    def seed(self, *args):
        out = io.StringIO()
        call_command("seed_catalog", "--images-dir", str(self.images_dir), *args, stdout=out)
        return out.getvalue()

    def test_seed_matches_spec(self):
        self.seed()
        self.assertEqual(ProductType.objects.count(), 7)
        self.assertEqual(Finish.objects.count(), 4)
        self.assertEqual(
            list(Collection.objects.values_list("slug", flat=True)),
            ["leyenda", "filora", "cardian", "lilac", "trust"],
        )
        self.assertEqual(Product.objects.count(), 21)
        self.assertEqual(ProductImage.objects.count(), 25)
        self.assertFalse(ProductImage.objects.filter(image="").exists())
        self.assertEqual(
            set(Product.objects.filter(is_featured=True).values_list("slug", flat=True)),
            {
                "filora-full-set",
                "leyenda-14-piece-set",
                "cardian-pino-set",
                "lilac-set-with-clock",
                "trust-set",
                "leyenda-nameplate",
            },
        )
        # Purchasable targets: price visible once set, but not purchasable until priced.
        tissue = Product.objects.get(slug="filora-tissue-box")
        self.assertTrue(tissue.show_price)
        self.assertFalse(tissue.is_purchasable)
        self.assertIsNone(tissue.price_egp)
        self.assertIn("TODO [PRICE]", tissue.internal_notes)
        self.assertFalse(Product.objects.filter(is_purchasable=True).exists())
        self.assertFalse(Product.objects.exclude(internal_notes__contains="[COPY REVIEW]").exists())
        # Collections share one stored file for cover + hero.
        leyenda = Collection.objects.get(slug="leyenda")
        self.assertEqual(leyenda.cover_image.name, leyenda.hero_image.name)
        self.assertTrue(leyenda.is_featured)
        self.assertEqual(leyenda.piece_count, 14)
        self.assertEqual(Collection.objects.get(slug="filora").piece_count, 12)
        # Desk pad: two finishes, mahogany image tied to the mahogany finish.
        pad = Product.objects.get(slug="filora-desk-pad")
        self.assertEqual(
            set(pad.finishes.values_list("slug", flat=True)), {"walnut-black", "mahogany-black"}
        )
        # The approved provisional Shopify photo leads the gallery and selects its finish.
        self.assertEqual(pad.images.get(finish__slug="mahogany-black").order, 1)
        self.assertTrue(pad.images.get(finish__slug="mahogany-black").is_primary)
        self.assertEqual(pad.default_finish.slug, "mahogany-black")
        # Bilingual placeholder copy.
        self.assertTrue(pad.description_ar and pad.description_en)
        self.assertEqual(pad.name_en, "Filora Desk Pad")

    def test_rerun_is_idempotent_and_keeps_admin_edits(self):
        self.seed()
        pad = Product.objects.get(slug="filora-desk-pad")
        pad.name_en = "Edited by client"
        pad.is_featured = True
        pad.save()

        output = self.seed()

        self.assertIn("0 created, 0 updated, 37 unchanged, 0 images imported", output)
        self.assertEqual(Product.objects.count(), 21)
        self.assertEqual(ProductImage.objects.count(), 25)
        pad.refresh_from_db()
        self.assertEqual(pad.name_en, "Edited by client")
        self.assertTrue(pad.is_featured)

    def test_force_resets_seeded_fields(self):
        self.seed()
        Product.objects.filter(slug="filora-desk-pad").update(name_en="Edited")
        self.seed("--force")
        self.assertEqual(Product.objects.get(slug="filora-desk-pad").name_en, "Filora Desk Pad")
        self.assertEqual(ProductImage.objects.count(), 25)

    def test_missing_images_are_reported_not_fatal(self):
        missing = self.images_dir / "Shopify-Images" / "Shopify-trust.jpg"
        data = missing.read_bytes()
        missing.unlink()
        try:
            output = self.seed()
        finally:
            missing.write_bytes(data)
        self.assertIn("Shopify-Images/Shopify-trust.jpg", output)
        self.assertEqual(Product.objects.get(slug="trust-set").images.count(), 0)
        # A later run with the file present fills the gap.
        self.seed()
        self.assertEqual(Product.objects.get(slug="trust-set").images.count(), 1)

    def test_missing_folder_is_an_error(self):
        from django.core.management.base import CommandError

        with self.assertRaises(CommandError):
            call_command(
                "seed_catalog", "--images-dir", str(self.images_dir / "nope"), stdout=io.StringIO()
            )
