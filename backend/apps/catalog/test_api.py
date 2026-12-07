from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from apps.core.imaging import generate_renditions

from .models import Collection, Finish, Product, ProductImage, ProductType
from .testing import TempMediaMixin, uploaded_jpeg


class CatalogFixture(TempMediaMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.sets = ProductType.objects.create(
            slug="full-sets", name_ar="أطقم كاملة", name_en="Full Sets", order=1
        )
        cls.pads = ProductType.objects.create(
            slug="desk-pads", name_ar="دسك باد", name_en="Desk Pads", order=2
        )
        cls.boxes = ProductType.objects.create(
            slug="boxes", name_ar="علب", name_en="Boxes", order=3
        )
        cls.walnut = Finish.objects.create(
            slug="walnut-black", name_ar="جوز", name_en="Walnut", swatch_hex="#8A5A36", order=1
        )
        cls.mahogany = Finish.objects.create(
            slug="mahogany-black",
            name_ar="ماهوجني",
            name_en="Mahogany",
            swatch_hex="#5E2C1C",
            order=2,
        )
        cls.filora = Collection.objects.create(
            slug="filora", name_ar="فيلورا", name_en="Filora", descriptor_ar="خطوط ناعمة", order=2
        )
        cls.leyenda = Collection.objects.create(
            slug="leyenda", name_ar="ليندا", name_en="Leyenda", order=1, is_featured=True
        )
        cls.hidden_collection = Collection.objects.create(
            slug="hidden", name_ar="مخفية", name_en="Hidden", is_active=False
        )

        def product(slug, collection, ptype, **kw):
            p = Product.objects.create(
                slug=slug,
                name_ar=kw.pop("name_ar", f"منتج {slug}"),
                name_en=kw.pop("name_en", f"Product {slug}"),
                collection=collection,
                product_type=ptype,
                default_finish=cls.walnut,
                **kw,
            )
            p.finishes.set([cls.walnut])
            return p

        cls.set14 = product(
            "leyenda-14", cls.leyenda, cls.sets, is_full_set=True, piece_count=14, is_featured=True
        )
        cls.set12 = product(
            "leyenda-12", cls.leyenda, cls.sets, is_full_set=True, piece_count=12, order=2
        )
        cls.pad = product(
            "filora-desk-pad",
            cls.filora,
            cls.pads,
            short_description_ar="وصف قصير",
            short_description_en="",  # falls back to Arabic
            price_egp=Decimal("1250.00"),
            show_price=False,
        )
        cls.pad.finishes.set([cls.walnut, cls.mahogany])
        cls.box = product(
            "filora-card-box",
            cls.filora,
            cls.boxes,
            price_egp=Decimal("400.00"),
            show_price=True,
            is_purchasable=True,
            order=2,
        )
        cls.inactive = product("filora-old", cls.filora, cls.boxes, is_active=False, order=3)
        cls.orphan = product("hidden-piece", cls.hidden_collection, cls.boxes)

        cls.img_walnut = ProductImage.objects.create(
            product=cls.pad,
            finish=cls.walnut,
            image=uploaded_jpeg("pad-walnut.jpg"),
            is_primary=True,
            order=1,
        )
        cls.img_mahogany = ProductImage.objects.create(
            product=cls.pad, finish=cls.mahogany, image=uploaded_jpeg("pad-mahogany.jpg"), order=2
        )
        cls.img_shared = ProductImage.objects.create(
            product=cls.pad, finish=None, image=uploaded_jpeg("pad-detail.jpg"), order=3
        )


class ProductApiTests(CatalogFixture):
    def get(self, name, *args, **params):
        return self.client.get(reverse(f"catalog:{name}", args=args), params)

    def test_list_is_localized_and_cacheable(self):
        ar = self.get("product-list")
        en = self.get("product-list", lang="en")
        self.assertEqual(ar.status_code, 200)
        self.assertEqual(ar["Cache-Control"], "public, max-age=300")
        self.assertEqual(ar["Content-Language"], "ar")
        self.assertEqual(en["Content-Language"], "en")
        names_ar = {p["slug"]: p["name"] for p in ar.json()["results"]}
        names_en = {p["slug"]: p["name"] for p in en.json()["results"]}
        self.assertEqual(names_ar["filora-desk-pad"], "منتج filora-desk-pad")
        self.assertEqual(names_en["filora-desk-pad"], "Product filora-desk-pad")
        self.assertNotIn("name_ar", en.json()["results"][0])

    def test_unknown_language_falls_back_to_arabic(self):
        response = self.get("product-list", lang="fr")
        self.assertEqual(response["Content-Language"], "ar")

    def test_empty_english_field_falls_back_to_arabic(self):
        data = self.get("product-detail", "filora-desk-pad", lang="en").json()
        self.assertEqual(data["short_description"], "وصف قصير")

    def test_inactive_products_and_collections_are_hidden(self):
        slugs = {p["slug"] for p in self.get("product-list").json()["results"]}
        self.assertNotIn("filora-old", slugs)
        self.assertNotIn("hidden-piece", slugs)
        self.assertEqual(self.get("product-detail", "filora-old").status_code, 404)
        self.assertEqual(self.get("product-detail", "hidden-piece").status_code, 404)
        self.assertEqual(self.get("product-detail", "missing").status_code, 404)

    def test_price_is_only_exposed_when_show_price(self):
        hidden = self.get("product-detail", "filora-desk-pad").json()
        shown = self.get("product-detail", "filora-card-box").json()
        self.assertIsNone(hidden["price"])
        self.assertIsNone(hidden["currency"])
        self.assertNotIn("1250", str(hidden))
        self.assertNotIn("price_egp", hidden)
        self.assertEqual(shown["price"], 400.0)
        self.assertEqual(shown["currency"], "EGP")
        self.assertTrue(shown["is_purchasable"])

    def test_filters(self):
        def slugs(**params):
            return [p["slug"] for p in self.get("product-list", **params).json()["results"]]

        self.assertEqual(slugs(type="boxes"), ["filora-card-box"])
        self.assertEqual(slugs(collection="leyenda"), ["leyenda-14", "leyenda-12"])
        self.assertEqual(slugs(featured="1"), ["leyenda-14"])
        # Ordered by collection order, then product order.
        self.assertEqual(slugs()[0], "leyenda-14")

    def test_pagination_is_12_per_page(self):
        for i in range(15):
            Product.objects.create(
                slug=f"extra-{i}",
                name_ar=f"إضافي {i}",
                collection=self.filora,
                product_type=self.boxes,
                order=10 + i,
            )
        page1 = self.get("product-list").json()
        page2 = self.get("product-list", page=2).json()
        self.assertEqual(page1["count"], 19)
        self.assertEqual(len(page1["results"]), 12)
        self.assertEqual(len(page2["results"]), 7)

    def test_detail_images_grouped_by_finish(self):
        data = self.get("product-detail", "filora-desk-pad").json()
        self.assertEqual(
            [i["id"] for i in data["images"]],
            [self.img_walnut.pk, self.img_mahogany.pk, self.img_shared.pk],
        )
        groups = {k: [i["id"] for i in v] for k, v in data["images_by_finish"].items()}
        # Images without a finish apply to every finish.
        self.assertEqual(groups["walnut-black"], [self.img_walnut.pk, self.img_shared.pk])
        self.assertEqual(groups["mahogany-black"], [self.img_mahogany.pk, self.img_shared.pk])
        image = data["image"]
        self.assertEqual(image["id"], self.img_walnut.pk)
        self.assertEqual(set(image["renditions"]), {"thumb", "card", "large", "zoom"})
        self.assertIn("480w", image["srcset"])
        self.assertIn("2400w", image["srcset"])
        self.assertTrue(image["renditions"]["card"].endswith(".webp"))
        self.assertEqual(image["alt"], "منتج filora-desk-pad")  # falls back to product name

    def test_related_falls_back_to_collection_then_uses_manual(self):
        data = self.get("product-detail", "leyenda-12").json()
        self.assertEqual([p["slug"] for p in data["related"]], ["leyenda-14"])
        self.set12.related_products.set([self.box])
        data = self.get("product-detail", "leyenda-12").json()
        self.assertEqual([p["slug"] for p in data["related"]], ["filora-card-box"])

    def test_read_endpoints_reject_writes(self):
        self.assertEqual(self.client.post(reverse("catalog:product-list")).status_code, 405)


class CollectionApiTests(CatalogFixture):
    def test_list(self):
        data = self.client.get(reverse("catalog:collection-list"), {"lang": "en"}).json()
        self.assertEqual([c["slug"] for c in data], ["leyenda", "filora"])  # inactive hidden
        leyenda, filora = data
        self.assertEqual(leyenda["name"], "Leyenda")
        self.assertEqual(leyenda["piece_count"], 14)
        self.assertEqual(leyenda["product_count"], 2)
        self.assertTrue(leyenda["is_featured"])
        self.assertEqual(filora["product_count"], 2)  # inactive product not counted
        self.assertEqual(
            [p["slug"] for p in filora["preview"]], ["filora-desk-pad", "filora-card-box"]
        )

    def test_detail(self):
        data = self.client.get(reverse("catalog:collection-detail", args=["leyenda"])).json()
        self.assertEqual(data["name"], "ليندا")
        self.assertEqual([t["slug"] for t in data["product_types"]], ["full-sets"])
        self.assertEqual(data["full_set"]["slug"], "leyenda-14")
        self.assertEqual([p["slug"] for p in data["products"]], ["leyenda-14", "leyenda-12"])
        self.assertEqual(data["seo"]["title"], "ليندا")

    def test_detail_finishes_and_types_present(self):
        data = self.client.get(reverse("catalog:collection-detail", args=["filora"])).json()
        self.assertEqual([t["slug"] for t in data["product_types"]], ["desk-pads", "boxes"])
        self.assertEqual([f["slug"] for f in data["finishes"]], ["walnut-black", "mahogany-black"])

    def test_inactive_collection_404(self):
        response = self.client.get(reverse("catalog:collection-detail", args=["hidden"]))
        self.assertEqual(response.status_code, 404)

    def test_types_and_finishes(self):
        types = self.client.get(reverse("catalog:product-type-list"), {"lang": "en"}).json()
        # A type carries an illustrating piece photo; none of these test pieces has one.
        self.assertEqual(types[0], {"slug": "full-sets", "name": "Full Sets", "image": None})
        finishes = self.client.get(reverse("catalog:finish-list")).json()
        self.assertEqual(finishes[0]["swatch_hex"], "#8A5A36")


class ProductRulesTests(CatalogFixture):
    def test_purchasable_requires_visible_price(self):
        product = Product(
            slug="x",
            name_ar="س",
            collection=self.filora,
            product_type=self.boxes,
            is_purchasable=True,
        )
        with self.assertRaises(ValidationError) as ctx:
            product.full_clean()
        self.assertIn("is_purchasable", ctx.exception.message_dict)

        product.show_price = True
        with self.assertRaises(ValidationError):
            product.full_clean()

        product.price_egp = Decimal("10")
        product.full_clean()  # now valid

    def test_database_enforces_purchasable_rule(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Product.objects.filter(pk=self.pad.pk).update(
                is_purchasable=True
            )  # show_price is False

    def test_single_primary_image(self):
        ProductImage.objects.create(
            product=self.pad, image=uploaded_jpeg("new-primary.jpg"), is_primary=True, order=9
        )
        self.assertEqual(self.pad.images.filter(is_primary=True).count(), 1)

    def test_rendition_task_writes_webp_files(self):
        count = generate_renditions("catalog.ProductImage", self.img_walnut.pk)
        self.assertEqual(count, 4)
        rendition = self.img_walnut.image_card
        self.assertTrue(rendition.storage.exists(rendition.name))
        self.assertEqual(generate_renditions("catalog.ProductImage", 999999), 0)

    def test_saving_an_image_queues_renditions(self):
        with self.captureOnCommitCallbacks(execute=False) as callbacks:
            ProductImage.objects.create(product=self.box, image=uploaded_jpeg("box.jpg"))
        self.assertEqual(len(callbacks), 1)
