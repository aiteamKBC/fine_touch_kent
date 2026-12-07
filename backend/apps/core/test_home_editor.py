from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.translation import override

from apps.catalog.models import Collection, Product, ProductType

from .models import HomePage, HomeSection, HomeSectionItem, validate_home_link
from .serializers import home_payload


class HomeEditorTests(TestCase):
    def test_seeded_sections_and_localized_copy(self):
        self.assertEqual(HomeSection.objects.count(), 13)
        hero = HomeSection.objects.get(key="hero")
        hero.title_ar = "عنوان عربي"
        hero.title_en = "English headline"
        hero.is_visible = False
        hero.order = 17
        hero.save()
        with override("en"):
            item = next(
                s for s in home_payload(HomePage.get_solo())["sections"] if s["key"] == "hero"
            )
        self.assertEqual(item["title"], "English headline")
        self.assertFalse(item["visible"])
        self.assertEqual(item["order"], 17)

    def test_selected_products_never_publish_drafts(self):
        collection = Collection.objects.create(slug="editor", name_ar="مجموعة", is_active=True)
        kind = ProductType.objects.create(slug="editor", name_ar="نوع")
        live = Product.objects.create(
            slug="live", name_ar="منشور", collection=collection, product_type=kind, is_active=True
        )
        draft = Product.objects.create(
            slug="draft", name_ar="مسودة", collection=collection, product_type=kind, is_active=False
        )
        section = HomeSection.objects.get(key="pieces")
        section.products.set([live, draft])
        payload = home_payload(HomePage.get_solo())["sections"]
        self.assertEqual(
            [p["slug"] for p in next(s for s in payload if s["key"] == "pieces")["products"]],
            ["live"],
        )

    def test_item_order_and_hidden_state(self):
        section = HomeSection.objects.get(key="contact")
        HomeSectionItem.objects.create(section=section, title_ar="ثاني", order=20)
        HomeSectionItem.objects.create(section=section, title_ar="أول", order=10, is_visible=False)
        row = next(
            s for s in home_payload(HomePage.get_solo())["sections"] if s["key"] == "contact"
        )
        self.assertFalse(row["items"][0]["visible"])
        self.assertEqual(len(row["items"]), 2)

    def test_only_safe_links(self):
        for value in ["javascript:alert(1)", "//example.com", "data:text/html,test", "/\\evil"]:
            with self.subTest(value=value), self.assertRaises(ValidationError):
                validate_home_link(value)
        for value in ["/sets", "#home-sets", "https://example.com/contact", ""]:
            validate_home_link(value)

    @override_settings(LOCAL_PREVIEW_ADMIN=False)
    def test_staff_without_content_permission_cannot_edit(self):
        user = User.objects.create_user(username="limited", is_staff=True)
        self.client.force_login(user)
        section = HomeSection.objects.get(key="hero")
        response = self.client.get(reverse("admin:core_homesection_change", args=[section.pk]))
        self.assertEqual(response.status_code, 403)

    def test_admin_editor_renders(self):
        user = User.objects.create_superuser(username="editor", email="editor@example.com")
        self.client.force_login(user)
        section = HomeSection.objects.get(key="sets")
        response = self.client.get(reverse("admin:core_homesection_change", args=[section.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="products"')
