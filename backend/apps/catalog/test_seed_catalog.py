from decimal import Decimal
from io import StringIO
from tempfile import TemporaryDirectory

from django.core.management import call_command
from django.test import TestCase

from .models import Collection, Finish, Product, ProductType


class CatalogSeedTests(TestCase):
    def test_rerun_preserves_admin_edits_without_duplicating_records(self):
        with TemporaryDirectory() as images_dir:
            call_command("seed_catalog", images_dir=images_dir, stdout=StringIO())
            models = (Collection, Finish, Product, ProductType)
            counts = [model.objects.count() for model in models]
            self.assertTrue(all(count > 0 for count in counts))
            self.assertFalse(Product.objects.filter(is_purchasable=True).exists())

            product = Product.objects.first()
            product.name_en = "Edited by the client"
            product.price_egp = Decimal("1999.00")
            product.show_price = True
            product.is_purchasable = True
            product.is_active = False
            product.save()

            call_command("seed_catalog", images_dir=images_dir, stdout=StringIO())

            self.assertEqual([model.objects.count() for model in models], counts)
            product.refresh_from_db()
            self.assertEqual(product.name_en, "Edited by the client")
            self.assertEqual(product.price_egp, Decimal("1999.00"))
            self.assertTrue(product.show_price)
            self.assertTrue(product.is_purchasable)
            self.assertFalse(product.is_active)
