from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from apps.catalog.models import Collection, Product, ProductImage, ProductType, SetComponent
from apps.catalog.testing import TempMediaMixin, uploaded_jpeg

from .catalogue import pages_from_sets
from .models import Catalogue, CataloguePage, CataloguePhoto, HomeSection, validate_pdf


class CatalogueTests(TempMediaMixin, TestCase):
    def setUp(self):
        self.collection = Collection.objects.create(
            slug="leyenda", name_ar="ليندا", name_en="Leyenda", is_active=True
        )
        self.kind = ProductType.objects.create(slug="full-sets", name_ar="أطقم")

    def make_product(self, slug, *, full_set, active=True, name_ar="قطعة", name_en="Piece"):
        product = Product.objects.create(
            slug=slug,
            name_ar=name_ar,
            name_en=name_en,
            collection=self.collection,
            product_type=self.kind,
            is_full_set=full_set,
            is_active=active,
        )
        ProductImage.objects.create(product=product, image=uploaded_jpeg(f"{slug}.jpg"))
        return product

    def test_home_section_sits_between_pieces_and_materials(self):
        order = {s.key: s.order for s in HomeSection.objects.all()}
        self.assertLess(order["pieces"], order["catalogue"])
        self.assertLess(order["catalogue"], order["materials"])

    def test_public_api_shows_only_visible_pages_and_published_sets(self):
        draft = self.make_product("draft-set", full_set=True, active=False)
        page = CataloguePage.objects.create(
            title_ar="ليندا", title_en="Leyenda", image=uploaded_jpeg(), product=draft
        )
        CataloguePhoto.objects.create(page=page, image=uploaded_jpeg(), caption_ar="حامل أقلام")
        CataloguePage.objects.create(title_ar="مخفية", image=uploaded_jpeg(), is_visible=False)

        data = self.client.get("/api/catalogue/?lang=ar", HTTP_HOST="localhost").json()
        self.assertEqual([p["title"] for p in data["pages"]], ["ليندا"])
        self.assertIsNone(data["pages"][0]["product"])  # a draft set is never linked
        self.assertEqual(data["pages"][0]["photos"][0]["caption"], "حامل أقلام")
        self.assertIsNone(data["pdf"])

        settings = self.client.get("/api/settings/?lang=en", HTTP_HOST="localhost").json()
        self.assertEqual(settings["catalogue"]["page_count"], 1)
        self.assertNotIn("pages", settings["catalogue"])

    def test_pdf_validation(self):
        validate_pdf(SimpleUploadedFile("kent.pdf", b"%PDF-1.7\n...", "application/pdf"))
        with self.assertRaises(ValidationError):
            validate_pdf(SimpleUploadedFile("kent.pdf", b"<html>", "application/pdf"))
        with self.assertRaises(ValidationError):
            validate_pdf(SimpleUploadedFile("kent.exe", b"%PDF-1.7", "application/pdf"))

    def test_pages_from_sets_copies_photos_once(self):
        full = self.make_product("leyenda-set", full_set=True, name_ar="طقم ليندا")
        piece = self.make_product("pen-holder", full_set=False, name_ar="حامل أقلام")
        SetComponent.objects.create(set=full, piece=piece)
        self.make_product("hidden-set", full_set=True, active=False)

        self.assertEqual(pages_from_sets(), 1)
        page = CataloguePage.objects.get()
        self.assertEqual((page.title_ar, page.title_en, page.product), ("ليندا", "Leyenda", full))
        self.assertNotEqual(page.image.name, full.images.get().image.name)  # a copy
        self.assertEqual(list(page.photos.values_list("caption_ar", flat=True)), ["حامل أقلام"])
        self.assertEqual(pages_from_sets(), 0)  # never duplicated

    def test_admin_screens_open(self):
        admin = User.objects.create_superuser("boss", "boss@example.com", "pw")
        self.client.force_login(admin)
        page = CataloguePage.objects.create(title_ar="ليندا", image=uploaded_jpeg())
        for url in (
            reverse("admin:core_catalogue_change", args=[Catalogue.get_solo().pk]),
            reverse("admin:core_cataloguepage_changelist"),
            reverse("admin:core_cataloguepage_change", args=[page.pk]),
            reverse("admin:core_cataloguepage_add"),
        ):
            response = self.client.get(url, HTTP_HOST="localhost")
            self.assertEqual(response.status_code, 200, url)
