import json
import tempfile
from pathlib import Path
from xml.etree import ElementTree

from django.test import TestCase, override_settings

from apps.catalog.models import Collection, Product, ProductType

from .seo import metadata


@override_settings(SITE_URL="https://kent.example", SEO_INDEXABLE=True)
class SeoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.collection = Collection.objects.create(slug="wood", name_ar="خشب", name_en="Wood")
        kind = ProductType.objects.create(slug="pads", name="Pads")
        cls.product = Product.objects.create(
            slug="desk-pad",
            name_ar="قاعدة مكتب",
            name_en="Desk pad",
            collection=cls.collection,
            product_type=kind,
            price_egp="500.00",
            show_price=True,
            is_purchasable=True,
            track_stock=True,
            stock_quantity=0,
            seo_title_ar="عنوان مخصص",
            short_description_en="A leather desk pad.",
        )

    def test_localized_titles_and_reciprocal_alternates(self):
        ar = metadata("/ar/products/desk-pad")
        en = metadata("/en/products/desk-pad")
        self.assertIn("عنوان مخصص", ar["title"])
        self.assertIn("Desk pad", en["title"])
        self.assertEqual(ar["alternates"], en["alternates"])
        self.assertEqual(en["canonical"], "https://kent.example/en/products/desk-pad")

    def test_filters_noindex_but_tracking_preserves_indexability(self):
        result = metadata("/en/products?finish=black&utm_source=test")
        self.assertEqual(result["canonical"], "https://kent.example/en/products")
        self.assertEqual(result["robots"], "noindex,follow")
        self.assertTrue(metadata("/en/products?utm_source=test")["robots"].startswith("index"))

    def test_private_and_placeholder_routes_not_indexed(self):
        for route in ("cart", "checkout", "checkout/result", "legal/privacy"):
            with self.subTest(route=route):
                result = metadata("/ar/" + route)
                self.assertEqual(result["robots"], "noindex,follow")
                self.assertFalse(result["alternates"])

    def test_actual_price_stock_and_no_invented_ratings(self):
        item = metadata("/en/products/desk-pad")["schema"][0]
        self.assertEqual(item["offers"]["price"], "500.00")
        self.assertEqual(item["offers"]["availability"], "https://schema.org/OutOfStock")
        self.assertNotIn("aggregateRating", item)
        self.product.is_purchasable = False
        self.product.show_price = False
        self.product.save()
        self.assertNotIn("offers", metadata("/en/products/desk-pad")["schema"][0])

    def test_inactive_product_and_collection_return_missing(self):
        self.product.is_active = False
        self.product.save()
        self.assertEqual(metadata("/ar/products/desk-pad")["status"], 404)
        self.product.is_active = True
        self.product.save()
        self.collection.is_active = False
        self.collection.save()
        self.assertEqual(metadata("/ar/products/desk-pad")["status"], 404)
        self.assertEqual(metadata("/ar/collections/wood")["status"], 404)

    def test_sitemap_contains_only_public_active_routes(self):
        response = self.client.get("/sitemap.xml")
        root = ElementTree.fromstring(response.content)  # noqa: S314 - our own generated XML
        urls = [node.text for node in root.findall("{*}url/{*}loc")]
        self.assertIn("https://kent.example/ar/products/desk-pad", urls)
        self.assertIn("https://kent.example/en/products/desk-pad", urls)
        self.assertFalse(any("checkout" in url or "legal/" in url for url in urls))
        self.collection.is_active = False
        self.collection.save()
        self.assertNotIn(b"desk-pad", self.client.get("/sitemap.xml").content)

    @override_settings(SEO_INDEXABLE=False)
    def test_preview_is_not_indexable(self):
        self.assertEqual(self.client.get("/robots.txt").content, b"User-agent: *\nDisallow: /\n")
        self.assertEqual(metadata("/ar")["robots"], "noindex,follow")

    def test_public_robots_advertises_sitemap(self):
        self.assertIn(
            b"Sitemap: https://kent.example/sitemap.xml", self.client.get("/robots.txt").content
        )

    def test_api_rejects_external_paths(self):
        self.assertEqual(
            self.client.get("/api/seo/", {"path": "https://evil.example"}).status_code, 400
        )

    def test_initial_html_metadata_escaping_and_real_404(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "index.html").write_text(
                '<html lang="ar"><head><title>old</title></head><body><div id="root"></div></body></html>'
            )
            with override_settings(FRONTEND_DIST=Path(directory)):
                self.product.name_en = '</script><script>alert("x")</script>'
                self.product.save()
                response = self.client.get("/en/products/desk-pad")
                html = response.content.decode()
                self.assertEqual(response.status_code, 200)
                self.assertEqual(html.count("<title>"), 1)
                self.assertIn('rel="canonical"', html)
                self.assertNotIn('<script>alert("x")', html)
                raw = html.split('type="application/ld+json">')[1].split("</script>")[0]
                self.assertTrue(json.loads(raw))
                self.assertEqual(self.client.get("/en/products/missing").status_code, 404)
                self.assertEqual(self.client.get("/en/missing").status_code, 404)
