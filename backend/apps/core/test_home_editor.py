from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.translation import override

from apps.catalog.models import Collection, Product, ProductType

from .models import HomePage, HomeSection, HomeSectionItem, validate_home_link, validate_video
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

    def test_video_validator_accepts_only_real_videos(self):
        mp4 = SimpleUploadedFile("clip.mp4", b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 32)
        webm = SimpleUploadedFile("clip.webm", b"\x1a\x45\xdf\xa3" + b"\x00" * 32)
        validate_video(mp4)
        validate_video(webm)
        for name, data in [("clip.mp4", b"not a video at all"), ("clip.exe", b"\x1a\x45\xdf\xa3")]:
            with self.subTest(name=name), self.assertRaises(ValidationError):
                validate_video(SimpleUploadedFile(name, data))

    def test_hero_slide_video_in_payload(self):
        hero = HomeSection.objects.get(key="hero")
        HomeSectionItem.objects.create(section=hero, video="home/videos/clip.mp4", order=1)
        row = next(s for s in home_payload(HomePage.get_solo())["sections"] if s["key"] == "hero")
        self.assertTrue(row["items"][-1]["video"].endswith("home/videos/clip.mp4"))
        self.assertIsNone(row["items"][-1]["image"])

    def test_hero_background_video_editor_and_payload(self):
        hero = HomeSection.objects.get(key="hero")
        hero.video = "home/videos/bg.mp4"
        hero.save()
        row = next(s for s in home_payload(HomePage.get_solo())["sections"] if s["key"] == "hero")
        self.assertTrue(row["video"].endswith("home/videos/bg.mp4"))
        user = User.objects.create_superuser(username="hero", email="hero@example.com")
        self.client.force_login(user)
        response = self.client.get(reverse("admin:core_homesection_change", args=[hero.pk]))
        self.assertContains(response, 'name="video"')
        self.assertContains(response, "<video")  # preview of what the site shows now
        other = HomeSection.objects.get(key="sets")
        response = self.client.get(reverse("admin:core_homesection_change", args=[other.pk]))
        self.assertNotContains(response, 'name="video"')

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
