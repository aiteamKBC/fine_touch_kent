from decimal import Decimal

from django.test import TestCase

from .models import Collection, Product, ProductType


class PublicCatalogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.collection = Collection.objects.create(
            slug="qa-collection", name_ar="مجموعة اختبار", name_en="Test collection"
        )
        cls.product_type = ProductType.objects.create(slug="qa-pad", name_ar="مسند")
        cls.product = Product.objects.create(
            slug="qa-product",
            name_ar="منتج اختبار",
            name_en="Test product",
            collection=cls.collection,
            product_type=cls.product_type,
            price_egp=Decimal("1250.00"),
            show_price=False,
            internal_notes="PRIVATE QA NOTE",
        )

    def test_hidden_price_and_internal_notes_are_not_exposed(self):
        response = self.client.get("/api/products/qa-product/")

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()["price"])
        self.assertIsNone(response.json()["currency"])
        self.assertNotIn("internal_notes", response.json())
        self.assertNotContains(response, "PRIVATE QA NOTE")

    def test_visible_price_has_currency(self):
        self.product.show_price = True
        self.product.save(update_fields=["show_price"])

        response = self.client.get("/api/products/qa-product/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Decimal(str(response.json()["price"])), Decimal("1250.00"))
        self.assertEqual(response.json()["currency"], "EGP")

    def test_explicit_api_language_overrides_browser_language(self):
        response = self.client.get("/api/products/qa-product/?lang=en", HTTP_ACCEPT_LANGUAGE="ar")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["name"], "Test product")
        self.assertEqual(response.headers["Content-Language"], "en")

        response = self.client.get("/api/products/qa-product/", HTTP_ACCEPT_LANGUAGE="en")
        self.assertEqual(response.json()["name"], "منتج اختبار")
        self.assertEqual(response.headers["Content-Language"], "ar")

    def test_tile_has_localized_subtitle_and_latin_collection_name(self):
        self.product.subtitle_ar = "طقم 14 قطعة"
        self.product.subtitle_en = "14-piece set"
        self.product.save(update_fields=["subtitle_ar", "subtitle_en"])

        ar = self.client.get("/api/products/?lang=ar").json()["results"][0]
        en = self.client.get("/api/products/?lang=en").json()["results"][0]

        self.assertEqual(ar["subtitle"], "طقم 14 قطعة")
        self.assertEqual(en["subtitle"], "14-piece set")
        self.assertEqual(ar["collection"]["name"], "مجموعة اختبار")
        self.assertEqual(ar["collection"]["latin_name"], "Test collection")

    def test_inactive_products_are_absent_from_list_and_detail(self):
        self.product.is_active = False
        self.product.save(update_fields=["is_active"])

        self.assertEqual(self.client.get("/api/products/").json()["count"], 0)
        self.assertEqual(self.client.get("/api/products/qa-product/").status_code, 404)

    def test_inactive_collection_also_hides_its_products(self):
        self.collection.is_active = False
        self.collection.save(update_fields=["is_active"])

        self.assertEqual(self.client.get("/api/products/").json()["count"], 0)
        self.assertEqual(self.client.get("/api/products/qa-product/").status_code, 404)
        self.assertEqual(self.client.get("/api/collections/").json(), [])
        self.assertEqual(self.client.get("/api/collections/qa-collection/").status_code, 404)

    def test_public_catalog_rejects_writes_and_caches_successful_reads(self):
        self.assertEqual(self.client.post("/api/products/", {}).status_code, 405)
        response = self.client.get("/api/products/")
        self.assertIn("public", response.headers["Cache-Control"])
        self.assertIn("max-age=300", response.headers["Cache-Control"])

    def test_full_set_lists_its_components_with_public_prices_only(self):
        from .models import SetComponent

        full = ProductType.objects.create(slug="qa-full", name_ar="أطقم")
        qa_set = Product.objects.create(
            slug="qa-set",
            name_ar="طقم اختبار",
            collection=self.collection,
            product_type=full,
            is_full_set=True,
        )
        pen = Product.objects.create(
            slug="qa-pen",
            name_ar="حامل أقلام",
            collection=self.collection,
            product_type=self.product_type,
            price_egp=Decimal("900.00"),
            show_price=True,
            length_cm=Decimal("8"),
            height_cm=Decimal("11"),
        )
        SetComponent.objects.create(set=qa_set, piece=pen, quantity=2, order=1)
        SetComponent.objects.create(set=qa_set, piece=self.product, quantity=1, order=0)

        components = self.client.get("/api/products/qa-set/").json()["components"]

        self.assertEqual([c["slug"] for c in components], ["qa-product", "qa-pen"])
        self.assertIsNone(components[0]["price"])  # show_price off stays hidden
        self.assertEqual(components[1]["price"], 900.0)
        self.assertEqual(components[1]["quantity"], 2)
        self.assertEqual(components[1]["product_type"], "qa-pad")
        self.assertTrue(components[1]["dimensions"])
        self.assertTrue(components[1]["is_available"])
        self.assertEqual(self.client.get("/api/products/qa-pen/").json()["components"], [])

    def test_product_types_carry_an_illustration_slot(self):
        types = self.client.get("/api/product-types/").json()
        self.assertEqual(types[0]["slug"], "qa-pad")
        self.assertIn("image", types[0])
        self.assertIsNone(types[0]["image"])  # no photo uploaded
