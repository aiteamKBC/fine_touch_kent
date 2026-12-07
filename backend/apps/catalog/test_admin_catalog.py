"""Catalog admin (approved designs 21–24): sets and pieces as separate lists, set components,
draft/publish, the overview's to-do counts and the Arabic admin catalog."""

from decimal import Decimal
from unittest import mock

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.messages.storage.cookie import CookieStorage
from django.core.exceptions import ValidationError
from django.test import RequestFactory
from django.urls import reverse
from django.utils import translation
from django.utils.translation import gettext

from .models import DeskSet, Piece, Product, SetComponent, Shape
from .test_api import CatalogFixture


class CatalogAdminTests(CatalogFixture):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.superuser = get_user_model().objects.create_superuser(
            "root", "root@example.com", "x" * 12
        )
        SetComponent.objects.create(set=cls.set14, piece=cls.pad, quantity=2, order=1)
        SetComponent.objects.create(set=cls.set14, piece=cls.box, quantity=1, order=2)

    def setUp(self):
        self.client.force_login(self.superuser)

    def request(self):
        request = RequestFactory().post("/")
        request.user = self.superuser
        request._messages = CookieStorage(request)
        return request

    def test_admin_pages_render(self):
        urls = [
            reverse("admin:index"),
            reverse("admin:catalog_deskset_changelist"),
            reverse("admin:catalog_deskset_add"),
            reverse("admin:catalog_deskset_change", args=[self.set14.pk]),
            reverse("admin:catalog_piece_changelist"),
            reverse("admin:catalog_piece_add"),
            reverse("admin:catalog_piece_change", args=[self.pad.pk]),
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_sets_and_pieces_are_separate_lists(self):
        sets = self.client.get(reverse("admin:catalog_deskset_changelist"))
        pieces = self.client.get(reverse("admin:catalog_piece_changelist"))
        self.assertEqual(
            {p.pk for p in sets.context["cl"].result_list}, {self.set14.pk, self.set12.pk}
        )
        self.assertNotIn(self.set14.pk, {p.pk for p in pieces.context["cl"].result_list})
        self.assertIn(self.pad.pk, {p.pk for p in pieces.context["cl"].result_list})

    def test_set_page_shows_components_and_piece_page_shows_its_sets(self):
        set_page = self.client.get(reverse("admin:catalog_deskset_change", args=[self.set14.pk]))
        self.assertContains(set_page, reverse("admin:catalog_piece_change", args=[self.pad.pk]))
        piece_page = self.client.get(reverse("admin:catalog_piece_change", args=[self.pad.pk]))
        self.assertContains(
            piece_page, reverse("admin:catalog_deskset_change", args=[self.set14.pk])
        )

    def test_component_rules(self):
        with self.assertRaises(ValidationError):
            SetComponent(set=self.set14, piece=self.set14).clean()
        with self.assertRaises(ValidationError):
            SetComponent(set=self.set14, piece=self.set12).clean()
        SetComponent(set=self.set12, piece=self.pad).clean()

    def test_saving_a_set_counts_its_pieces_from_the_components(self):
        model_admin = admin.site._registry[DeskSet]
        form = mock.Mock(instance=DeskSet.objects.get(pk=self.set14.pk))
        model_admin.save_related(self.request(), form, [], change=True)
        self.set14.refresh_from_db()
        self.assertEqual(self.set14.piece_count, 3)

    def test_set_and_piece_admins_keep_the_set_flag(self):
        request = self.request()
        new_set = DeskSet(slug="new-set", name_ar="طقم", collection=self.filora)
        admin.site._registry[DeskSet].save_model(request, new_set, mock.Mock(), change=False)
        self.assertTrue(Product.objects.get(slug="new-set").is_full_set)
        piece = Piece(
            slug="new-piece", name_ar="قطعة", collection=self.filora, product_type=self.pads
        )
        admin.site._registry[Piece].save_model(request, piece, mock.Mock(), change=False)
        self.assertFalse(Product.objects.get(slug="new-piece").is_full_set)

    def test_save_as_draft_and_toggle_publish(self):
        model_admin = admin.site._registry[Piece]
        model_admin.save_as_draft(self.request(), self.pad)
        self.pad.refresh_from_db()
        self.assertFalse(self.pad.is_active)
        response = model_admin.toggle_publish(self.request(), str(self.pad.pk))
        self.pad.refresh_from_db()
        self.assertTrue(self.pad.is_active)
        self.assertEqual(response.url, reverse("admin:catalog_piece_changelist"))

    def test_missing_info_filter_matches_the_overview_counts(self):
        self.box.length_cm, self.box.width_cm = Decimal("10"), Decimal("8")
        self.box.save()
        response = self.client.get(
            reverse("admin:catalog_piece_changelist"), {"missing": "measurements"}
        )
        listed = {p.pk for p in response.context["cl"].result_list}
        self.assertIn(self.pad.pk, listed)
        self.assertNotIn(self.box.pk, listed)

        overview = self.client.get(reverse("admin:index"))
        counts = {
            t["url"].split("missing=")[1]: t["count"]
            for t in overview.context["kent_tasks"]
            if "missing=" in t["url"]
        }
        self.assertEqual(counts["measurements"], len(listed))

    def test_overview_hides_what_the_user_cannot_see(self):
        staff = get_user_model().objects.create_user("staff", password="x" * 12, is_staff=True)
        self.client.force_login(staff)
        response = self.client.get(reverse("admin:index"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["kent_stats"], [])
        self.assertIsNone(response.context["kent_requests"])
        self.assertEqual(response.context["kent_tasks"], [])
        self.assertEqual(response.context["kent_overview_stats"], [])
        self.assertEqual(response.context["kent_attention"], [])
        self.assertEqual(response.context["kent_quick_actions"], [])
        self.assertEqual(response.context["kent_updates"], [])

    def test_sidebar_marks_only_the_open_section(self):
        response = self.client.get(reverse("admin:catalog_deskset_changelist"))
        active = {
            str(item["link"])
            for group in response.context["sidebar_navigation"]
            for item in group.get("items", [])
            if item["active"]
        }
        self.assertEqual(active, {reverse("admin:catalog_deskset_changelist")})


class CatalogOrderingAndMeasurementsTests(CatalogFixture):
    def test_position_sort_follows_the_admin_order(self):
        self.set14.order, self.set12.order = 5, 1
        self.set14.save()
        self.set12.save()
        response = self.client.get(
            "/api/products/", {"lang": "en", "type": "full-sets", "sort": "position"}
        )
        self.assertEqual(
            [p["slug"] for p in response.json()["results"]], [self.set12.slug, self.set14.slug]
        )

    def test_detail_dimensions_fall_back_to_the_measurements(self):
        self.pad.dimensions_en = ""
        self.pad.dimensions_ar = ""
        self.pad.shape = Shape.RECTANGLE
        self.pad.length_cm, self.pad.width_cm = Decimal("60.0"), Decimal("40.0")
        self.pad.save()
        detail = self.client.get(f"/api/products/{self.pad.slug}/", {"lang": "en"}).json()
        self.assertEqual(detail["dimensions"], "60 × 40 cm")


class ArabicAdminCatalogTests(CatalogFixture):
    def test_admin_strings_are_translated(self):
        with translation.override("ar"):
            self.assertEqual(gettext("Sets"), "الأطقم")
            self.assertEqual(gettext("Overview"), "نظرة عامة")
            # Unfold ships no Arabic; the project catalog covers its visible strings.
            self.assertEqual(gettext("General"), "البيانات الأساسية")
            self.assertEqual(gettext("Select value"), "اختر")


class ShopAdminTests(CatalogFixture):
    """Prices & stock, the home page control and the overview's sales panel."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.superuser = get_user_model().objects.create_superuser(
            "root", "root@example.com", "x" * 12
        )

    def setUp(self):
        self.client.force_login(self.superuser)

    def prices_url(self):
        return reverse("admin:catalog_pricestock_changelist")

    def test_prices_and_stock_lists_everything_and_filters_stock(self):
        Product.objects.filter(pk=self.pad.pk).update(track_stock=True, stock_quantity=0)
        Product.objects.filter(pk=self.set14.pk).update(track_stock=True, stock_quantity=9)
        everything = self.client.get(self.prices_url())
        self.assertContains(everything, gettext("Out of stock"))
        self.assertEqual(
            {p.pk for p in everything.context["cl"].result_list},
            set(Product.objects.values_list("pk", flat=True)),
        )
        low = self.client.get(self.prices_url(), {"stock": "low"})
        self.assertEqual([p.pk for p in low.context["cl"].result_list], [self.pad.pk])
        sets = self.client.get(self.prices_url(), {"kind": "sets"})
        self.assertTrue(all(p.is_full_set for p in sets.context["cl"].result_list))

    def test_prices_and_stock_are_edited_in_the_list(self):
        formset = self.client.get(self.prices_url()).context["cl"].formset
        data = {
            "form-TOTAL_FORMS": str(formset.total_form_count()),
            "form-INITIAL_FORMS": str(formset.initial_form_count()),
            "_save": "Save",
        }
        for i, form in enumerate(formset.forms):
            data[f"form-{i}-id"] = form.instance.pk
            for name in ("price_egp", "show_price", "is_purchasable", "track_stock"):
                value = form.initial.get(name)
                if value not in (None, False):
                    data[f"form-{i}-{name}"] = "on" if value is True else value
            data[f"form-{i}-stock_quantity"] = form.initial.get("stock_quantity") or 0
            if form.instance.pk == self.pad.pk:
                data.update(
                    {
                        f"form-{i}-price_egp": "1500",
                        f"form-{i}-track_stock": "on",
                        f"form-{i}-stock_quantity": "4",
                    }
                )
        response = self.client.post(self.prices_url(), data)
        self.assertEqual(response.status_code, 302, response.content[:3000])
        self.pad.refresh_from_db()
        self.assertEqual((self.pad.price_egp, self.pad.stock_quantity), (Decimal("1500"), 4))
        self.assertTrue(self.pad.track_stock)

    def test_opening_a_row_goes_to_the_set_or_piece_page(self):
        url = reverse("admin:catalog_pricestock_change", args=[self.set14.pk])
        self.assertRedirects(
            self.client.get(url),
            reverse("admin:catalog_deskset_change", args=[self.set14.pk]),
            fetch_redirect_response=False,
        )
        self.assertEqual(self.client.get(reverse("admin:catalog_pricestock_add")).status_code, 403)

    def test_home_page_control_drives_the_site(self):
        from apps.core.models import HomePage

        response = self.client.get(reverse("admin:core_homepage_changelist"), follow=True)
        self.assertEqual(response.status_code, 200)
        home = HomePage.get_solo()
        home.title_en = "Every set"
        home.sets_per_page = 9
        home.show_corporate = False
        home.save()
        payload = self.client.get("/api/settings/", {"lang": "en"}).json()["home"]
        self.assertEqual(payload["title"], "Every set")
        self.assertEqual(payload["sets_per_page"], 9)
        self.assertFalse(payload["corporate"]["show"])

    def test_overview_shows_this_months_sales(self):
        from apps.orders.models import Order, ShippingZone

        zone = ShippingZone.objects.create(governorate_ar="القاهرة", governorate_en="Cairo")
        common = {
            "phone": "+201001234567",
            "governorate": zone,
            "city": "Maadi",
            "address_line1": "Street 9",
            "shipping_fee": 0,
        }
        Order.objects.create(
            name="Paid",
            subtotal=900,
            total=900,
            payment_method="PAYMOB",
            payment_status="PAID",
            **common,
        )
        Order.objects.create(name="Cash", subtotal=100, total=100, payment_method="COD", **common)
        Order.objects.create(
            name="Unpaid", subtotal=5000, total=5000, payment_method="PAYMOB", **common
        )
        sales = self.client.get(reverse("admin:index")).context["kent_sales"]
        self.assertEqual(sales["count"], 2)  # the unpaid online order is not a sale yet
        self.assertIn("1,000", sales["total"])
        self.assertEqual(len(sales["orders"]), 3)
        self.assertEqual(sales["order_count"], 3)
        filtered = self.client.get(reverse("admin:index"), {"q": "Unpaid", "period": "all"})
        self.assertEqual(len(filtered.context["kent_sales"]["orders"]), 1)
        self.assertEqual(filtered.context["kent_sales"]["orders"][0]["customer"], "Unpaid")
        self.assertIn("1,000", filtered.context["kent_sales"]["total"])
        self.assertEqual(filtered.context["kent_period"], "all")
