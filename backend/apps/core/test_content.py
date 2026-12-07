import io
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth.models import Group, Permission, User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from apps.catalog.testing import TempMediaMixin, uploaded_jpeg

from .models import MediaSlot, Page, SiteSettings, TrustStat
from .roles import ADMIN_GROUP, SALES_GROUP, is_admin_user, sync_roles


class SettingsApiTests(TempMediaMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        site = SiteSettings.get_solo()
        site.company_name_ar = "شركة كنت"
        site.company_name_en = "Kent Fine Touch"
        site.sales_email = "sales@example.com"
        site.public_email = "hello@example.com"
        site.whatsapp = "201001234567"
        site.save()
        TrustStat.objects.create(value="+500", label_ar="مكتب", label_en="offices", order=1)
        MediaSlot.objects.create(
            key=MediaSlot.Key.CRAFT_WOOD, image=uploaded_jpeg("wood.jpg"), alt_ar="خشب"
        )

    def test_settings_payload(self):
        response = self.client.get(reverse("core:settings"), {"lang": "en"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Cache-Control"], "public, max-age=300")
        data = response.json()
        self.assertEqual(data["site"]["company_name"], "Kent Fine Touch")
        self.assertEqual(data["site"]["whatsapp"], "201001234567")
        self.assertEqual(data["trust_stats"], [{"value": "+500", "label": "offices"}])
        self.assertEqual(set(data["media_slots"]), set(MediaSlot.Key.values))
        self.assertIsNone(data["media_slots"]["HERO_MAIN"])
        wood = data["media_slots"]["CRAFT_WOOD"]
        self.assertEqual(wood["alt"], "خشب")  # alt_en empty → Arabic fallback
        self.assertIn("card", wood["renditions"])

    def test_sales_email_and_secrets_are_never_public(self):
        body = self.client.get(reverse("core:settings")).content.decode()
        self.assertNotIn("sales@example.com", body)
        self.assertNotIn("sales_email", body)
        self.assertNotIn("PAYMOB", body.upper().replace("META_PIXEL", ""))

    def test_arabic_is_default(self):
        data = self.client.get(reverse("core:settings")).json()
        self.assertEqual(data["site"]["company_name"], "شركة كنت")


class PageApiTests(TestCase):
    def test_page(self):
        Page.objects.create(slug="terms", title_ar="الشروط", title_en="Terms", body_en="<p>x</p>")
        data = self.client.get(reverse("core:page", args=["terms"]), {"lang": "en"}).json()
        self.assertEqual(data["title"], "Terms")
        self.assertEqual(data["body"], "<p>x</p>")
        self.assertEqual(self.client.get(reverse("core:page", args=["nope"])).status_code, 404)


class SeedSiteTests(TestCase):
    ENV = {
        "SITE_COMPANY_NAME_AR": "شركة كنت للمنتجات الخشبية والجلدية",
        "SITE_COMPANY_NAME_EN": "Kent Fine Touch",
        "SITE_FOUNDED_YEAR": "[FOUNDED_YEAR]",
        "SITE_PHONE": "[PHONE]",
        "SITE_WHATSAPP": "[WHATSAPP]",
        "SITE_SALES_EMAIL": "[SALES_EMAIL]",
        "SITE_PUBLIC_EMAIL": "info@example.com",
        "SITE_FREE_SHIPPING_THRESHOLD": "0",
    }

    def run_seed(self, *args):
        out = io.StringIO()
        with patch.dict("os.environ", self.ENV):
            call_command("seed_site", *args, stdout=out)
        return out.getvalue()

    def test_placeholders_skipped_for_validated_fields(self):
        output = self.run_seed()
        site = SiteSettings.get_solo()
        self.assertEqual(site.company_name_en, "Kent Fine Touch")
        self.assertEqual(site.public_email, "info@example.com")
        self.assertEqual(site.phone, "[PHONE]")  # free text keeps the visible reminder
        self.assertEqual(site.sales_email, "")
        self.assertEqual(site.whatsapp, "")
        self.assertEqual(site.founded_year, "")
        self.assertIn("SITE_SALES_EMAIL", output)
        site.full_clean()  # admin form stays saveable

    def test_creates_stats_slots_pages_and_is_idempotent(self):
        self.run_seed()
        self.assertEqual(TrustStat.objects.count(), 4)
        self.assertEqual(MediaSlot.objects.count(), len(MediaSlot.Key.values))
        self.assertEqual(Page.objects.count(), 4)
        self.assertIn("[LEGAL REVIEW REQUIRED]", Page.objects.get(slug="privacy").body_en)
        output = self.run_seed()
        self.assertIn("Site settings: 0 fields set", output)
        self.assertEqual(TrustStat.objects.count(), 4)
        self.assertEqual(Page.objects.count(), 4)


class RolesTests(TestCase):
    def test_groups_exist_after_migrate(self):
        admin = Group.objects.get(name=ADMIN_GROUP)
        sales = Group.objects.get(name=SALES_GROUP)
        self.assertEqual(admin.permissions.count(), Permission.objects.count())
        # Sales never touches Catalog, Content, Settings or Users (spec §10.2).
        forbidden = sales.permissions.filter(
            content_type__app_label__in=["catalog", "core", "auth"]
        )
        self.assertFalse(forbidden.exists())
        self.assertFalse(sales.permissions.filter(codename__startswith="delete_").exists())
        self.assertFalse(sales.permissions.filter(codename__startswith="add_").exists())

    def test_sync_is_idempotent(self):
        sync_roles()
        sync_roles()
        self.assertEqual(Group.objects.filter(name__in=[ADMIN_GROUP, SALES_GROUP]).count(), 2)

    def test_is_admin_user(self):
        staff = User.objects.create_user("sales", password="x" * 12, is_staff=True)
        staff.groups.add(Group.objects.get(name=SALES_GROUP))
        boss = User.objects.create_user("boss", password="x" * 12, is_staff=True)
        boss.groups.add(Group.objects.get(name=ADMIN_GROUP))
        self.assertFalse(is_admin_user(staff))
        self.assertTrue(is_admin_user(boss))
        self.assertTrue(is_admin_user(User(is_superuser=True, is_active=True)))


class AdminSmokeTests(TempMediaMixin, TestCase):
    """Every Phase 2 admin screen renders for a superuser and is closed to Sales."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_site", stdout=io.StringIO())
        cls.superuser = User.objects.create_superuser("root", "root@example.com", "x" * 12)
        cls.sales = User.objects.create_user("sales", password="x" * 12, is_staff=True)
        cls.sales.groups.add(Group.objects.get(name=SALES_GROUP))

    def url(self, name, *args):
        return reverse(f"admin:{name}", args=args)

    def test_superuser_screens(self):
        from apps.catalog.models import Collection, Product, ProductType

        coll = Collection.objects.create(slug="c", name_ar="ك")
        ptype = ProductType.objects.create(slug="t", name_ar="ن")
        product = Product.objects.create(slug="p", name_ar="م", collection=coll, product_type=ptype)
        self.client.force_login(self.superuser)
        for name, args in [
            ("index", ()),
            ("catalog_collection_changelist", ()),
            ("catalog_product_changelist", ()),
            ("catalog_product_changelist", ()),
            ("catalog_product_add", ()),
            ("catalog_product_change", (product.pk,)),
            ("catalog_collection_change", (coll.pk,)),
            ("catalog_producttype_changelist", ()),
            ("catalog_finish_changelist", ()),
            ("core_page_changelist", ()),
            ("core_truststat_changelist", ()),
            ("core_mediaslot_changelist", ()),
            ("core_sitesettings_change", ()),
            ("auth_user_changelist", ()),
            ("auth_group_changelist", ()),
        ]:
            with self.subTest(name=name):
                response = self.client.get(self.url(name, *args), follow=True)
                self.assertEqual(response.status_code, 200)
        response = self.client.get(self.url("catalog_product_changelist"), {"copy_review": "yes"})
        self.assertEqual(response.status_code, 200)

    def test_sales_cannot_open_catalog_or_content(self):
        self.client.force_login(self.sales)
        for name in [
            "catalog_product_changelist",
            "core_sitesettings_change",
            "auth_user_changelist",
        ]:
            with self.subTest(name=name):
                self.assertEqual(self.client.get(self.url(name)).status_code, 403)

    def test_admin_lives_at_configured_path(self):
        self.assertTrue(self.url("index").startswith(f"/{settings.ADMIN_PATH}/"))
