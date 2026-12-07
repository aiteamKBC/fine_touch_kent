import re
from unittest.mock import patch

from django.contrib.auth.models import Group, User
from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from django.utils.module_loading import import_string

from apps.catalog.models import Collection, Finish, Product, ProductType
from apps.core.models import SiteSettings
from apps.core.roles import ADMIN_GROUP, SALES_GROUP

from .admin import csv_safe
from .models import LeadStatus, QuoteRequest


def run_task_now(func_path, *args, **kwargs):
    """Stand-in for django_q.async_task: run the task inline."""
    return import_string(func_path)(*args)


@override_settings(
    SALES_EMAIL="", SITE_URL="https://kent.example", BACKEND_URL="https://kent.example"
)
class QuoteApiTests(TestCase):
    url = reverse("leads:quote-create")

    @classmethod
    def setUpTestData(cls):
        ptype = ProductType.objects.create(slug="desk-pads", name_ar="دسك باد", name_en="Desk Pads")
        cls.walnut = Finish.objects.create(
            slug="walnut", name_ar="جوز", name_en="Walnut", swatch_hex="#8A5A36"
        )
        cls.black = Finish.objects.create(
            slug="black-gold", name_ar="أسود", name_en="Black", swatch_hex="#1B1A18"
        )
        cls.collection = Collection.objects.create(
            slug="filora", name_ar="فيلورا", name_en="Filora"
        )
        cls.product = Product.objects.create(
            slug="filora-desk-pad",
            name_ar="دسك باد فيلورا",
            name_en="Filora Desk Pad",
            collection=cls.collection,
            product_type=ptype,
        )
        cls.product.finishes.set([cls.walnut])
        site = SiteSettings.get_solo()
        site.company_name_ar = "شركة كنت"
        site.company_name_en = "Kent Fine Touch"
        site.sales_email = "sales@kent.example"
        site.whatsapp = "201001234567"
        site.save()

    def setUp(self):
        cache.clear()  # rate-limit counters
        patcher = patch("apps.notifications.tasks.async_task", side_effect=run_task_now)
        self.async_task = patcher.start()
        self.addCleanup(patcher.stop)

    def payload(self, **overrides):
        data = {
            "name": "  Ahmed Hassan ",
            "phone": "+20 100 123 4567",
            "email": "ahmed@example.com",
            "organization": "Ministry",
            "country": "EG",
            "quantity": 3,
            "message": "For the minister's office",
            "product": "filora-desk-pad",
            "finish": "walnut",
            "page_url": "https://kent.example/en/products/filora-desk-pad",
            "language": "en",
            "utm": {"utm_source": "google", "utm_campaign": "launch", "evil": "x"},
            "website": "",
        }
        data.update(overrides)
        return data

    def post(self, data, lang="en", **extra):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(
                f"{self.url}?lang={lang}", data, content_type="application/json", **extra
            )

    def test_creates_quote_with_reference_and_emails(self):
        response = self.post(self.payload())

        self.assertEqual(response.status_code, 201)
        reference = response.json()["reference"]
        self.assertRegex(reference, rf"^KQ-{timezone.localdate().year}-\d{{6}}$")
        quote = QuoteRequest.objects.get(reference=reference)
        self.assertEqual(quote.status, LeadStatus.NEW)
        self.assertEqual(quote.name, "Ahmed Hassan")
        self.assertEqual(quote.collection, self.collection)  # inferred from the product
        self.assertEqual(quote.finish, self.walnut)
        self.assertEqual(quote.language, "en")
        self.assertEqual(quote.utm, {"utm_source": "google", "utm_campaign": "launch"})

        self.assertEqual(len(mail.outbox), 2)
        customer, sales = mail.outbox
        self.assertEqual(customer.to, ["ahmed@example.com"])
        self.assertIn(reference, customer.subject)
        self.assertIn("one business day", customer.body)
        self.assertIn("Filora Desk Pad", customer.body)
        html = customer.alternatives[0][0]
        self.assertIn('dir="ltr"', html)
        self.assertEqual(sales.to, ["sales@kent.example"])
        self.assertEqual(sales.reply_to, ["ahmed@example.com"])
        self.assertIn("طلب عرض سعر جديد", sales.subject)
        self.assertIn("+20 100 123 4567", sales.body)
        self.assertIn(
            f"https://kent.example/admin/leads/quoterequest/{quote.pk}/change/", sales.body
        )

    def test_arabic_customer_email(self):
        self.post(self.payload(language="ar"), lang="ar")
        customer = mail.outbox[0]
        self.assertIn("تم استلام طلبكم", customer.subject)
        self.assertIn("دسك باد فيلورا", customer.body)
        self.assertIn('dir="rtl"', customer.alternatives[0][0])

    def test_html_email_escapes_customer_input(self):
        self.post(self.payload(name="<script>alert(1)</script>"))
        for message in mail.outbox:
            html = message.alternatives[0][0]
            self.assertNotIn("<script>", html)

    def test_no_customer_email_without_address(self):
        response = self.post(self.payload(email=""))
        self.assertEqual(response.status_code, 201)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["sales@kent.example"])
        self.assertEqual(mail.outbox[0].reply_to, [])

    def test_sales_email_falls_back_to_env_setting(self):
        SiteSettings.objects.update(sales_email="")
        with override_settings(SALES_EMAIL="fallback@kent.example"):
            self.post(self.payload(email=""))
        self.assertEqual(mail.outbox[0].to, ["fallback@kent.example"])

    def test_minimal_quote_from_header_button(self):
        response = self.post({"name": "Sara", "phone": "0100 123 4567", "country": "SA"})
        self.assertEqual(response.status_code, 201)
        quote = QuoteRequest.objects.get()
        self.assertIsNone(quote.product)
        self.assertEqual(quote.language, "en")  # from ?lang

    def test_references_are_sequential(self):
        refs = [self.post(self.payload()).json()["reference"] for _ in range(3)]
        numbers = [int(r.rsplit("-", 1)[1]) for r in refs]
        self.assertEqual(numbers, [numbers[0], numbers[0] + 1, numbers[0] + 2])

    def test_required_fields_and_localized_errors(self):
        response = self.post({}, lang="ar")
        self.assertEqual(response.status_code, 400)
        errors = response.json()
        self.assertEqual(set(errors), {"name", "phone", "country"})
        self.assertRegex(errors["name"][0], r"[؀-ۿ]")  # Arabic message

    def test_invalid_phone_message_in_both_languages(self):
        ar = self.post(self.payload(phone="abc"), lang="ar").json()
        en = self.post(self.payload(phone="12"), lang="en").json()
        self.assertEqual(ar["phone"], ["رقم الموبايل غير صحيح"])
        self.assertEqual(en["phone"], ["Invalid mobile number"])

    def test_finish_must_belong_to_product(self):
        response = self.post(self.payload(finish="black-gold"))
        self.assertEqual(response.status_code, 400)
        self.assertIn("finish", response.json())

    def test_unknown_or_inactive_product_rejected(self):
        self.assertEqual(self.post(self.payload(product="nope")).status_code, 400)
        Product.objects.filter(pk=self.product.pk).update(is_active=False)
        self.assertEqual(self.post(self.payload()).status_code, 400)

    def test_honeypot_returns_success_but_saves_nothing(self):
        response = self.post(self.payload(website="http://spam.example"))
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.json()["reference"].startswith("KQ-"))
        self.assertFalse(QuoteRequest.objects.exists())
        self.assertEqual(mail.outbox, [])

    def test_rate_limit_five_per_minute(self):
        codes = [self.post(self.payload()).status_code for _ in range(6)]
        self.assertEqual(codes, [201] * 5 + [429])
        self.assertEqual(QuoteRequest.objects.count(), 5)

    def test_cross_site_origin_is_refused(self):
        refused = self.post(self.payload(), HTTP_ORIGIN="https://evil.example")
        self.assertEqual(refused.status_code, 403)
        self.assertFalse(QuoteRequest.objects.exists())
        allowed = self.post(self.payload(), HTTP_ORIGIN="https://kent.example")
        self.assertEqual(allowed.status_code, 201)
        same_host = self.post(self.payload(), HTTP_ORIGIN="http://testserver")
        self.assertEqual(same_host.status_code, 201)
        referer = self.post(self.payload(), HTTP_REFERER="https://evil.example/page")
        self.assertEqual(referer.status_code, 403)

    def test_multipart_is_accepted(self):
        data = self.payload(utm='{"utm_source": "newsletter"}')
        data.pop("quantity")
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(self.url, data)  # multipart/form-data
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(QuoteRequest.objects.get().utm, {"utm_source": "newsletter"})

    def test_get_not_allowed(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)


class LeadsAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user("boss", password="x" * 12, is_staff=True)
        cls.admin.groups.add(Group.objects.get(name=ADMIN_GROUP))
        cls.sales = User.objects.create_user("sales", password="x" * 12, is_staff=True)
        cls.sales.groups.add(Group.objects.get(name=SALES_GROUP))
        cls.quote = QuoteRequest.objects.create(
            name='=HYPERLINK("http://x")', phone="+201001234567", country="EG", message="hello"
        )

    def change_url(self):
        return reverse("admin:leads_quoterequest_change", args=[self.quote.pk])

    def test_sales_group_has_view_and_change_only(self):
        codenames = set(
            Group.objects.get(name=SALES_GROUP)
            .permissions.filter(content_type__app_label="leads")
            .values_list("codename", flat=True)
        )
        self.assertEqual(
            codenames,
            {
                "view_quoterequest",
                "change_quoterequest",
                "view_contactmessage",
                "change_contactmessage",
            },
        )

    def test_sales_can_only_change_workflow_fields(self):
        self.client.force_login(self.sales)
        response = self.client.get(self.change_url())
        self.assertEqual(response.status_code, 200)
        form = response.context["adminform"].form
        self.assertEqual(set(form.fields), {"status", "internal_notes", "assigned_to"})

        self.client.post(
            self.change_url(),
            {
                "status": "CONTACTED",
                "internal_notes": "Called",
                "assigned_to": "",
                "name": "Changed",
            },
        )
        self.quote.refresh_from_db()
        self.assertEqual(self.quote.status, "CONTACTED")
        self.assertEqual(self.quote.internal_notes, "Called")
        self.assertTrue(self.quote.name.startswith("=HYPERLINK"))

    def test_nobody_adds_and_sales_cannot_delete(self):
        self.client.force_login(self.sales)
        self.assertEqual(self.client.get(reverse("admin:leads_quoterequest_add")).status_code, 403)
        delete = reverse("admin:leads_quoterequest_delete", args=[self.quote.pk])
        self.assertEqual(self.client.get(delete).status_code, 403)

    def test_admin_group_can_edit_customer_fields(self):
        self.client.force_login(self.admin)
        form = self.client.get(self.change_url()).context["adminform"].form
        self.assertIn("name", form.fields)
        self.assertNotIn("reference", form.fields)

    def test_csv_export(self):
        self.client.force_login(self.sales)
        response = self.client.post(
            reverse("admin:leads_quoterequest_changelist"),
            {"action": "export_csv", "_selected_action": [self.quote.pk]},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv; charset=utf-8")
        body = response.content.decode("utf-8")
        self.assertTrue(body.startswith("﻿reference,"))
        self.assertIn(self.quote.reference, body)
        self.assertIn("'=HYPERLINK", body)  # formula neutralised
        self.assertIn(",+201001234567,", body)  # phone kept readable

    def test_changelist_with_status_filter(self):
        self.client.force_login(self.sales)
        response = self.client.get(
            reverse("admin:leads_quoterequest_changelist"), {"status__exact": "NEW"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.quote.reference)

    def test_csv_safe(self):
        self.assertEqual(csv_safe("=1+1"), "'=1+1")
        self.assertEqual(csv_safe("@SUM(A1)"), "'@SUM(A1)")
        self.assertEqual(csv_safe("-cmd"), "'-cmd")
        self.assertEqual(csv_safe("+201001234567"), "+201001234567")
        self.assertEqual(csv_safe(None), "")


class ReferenceTests(TestCase):
    def test_format_and_year_reset(self):
        from apps.core.references import next_reference

        first = next_reference("KT")
        self.assertTrue(re.match(rf"^KT-{timezone.localdate().year}-000001$", first))
        self.assertTrue(next_reference("KT").endswith("000002"))
        self.assertTrue(next_reference("KX").endswith("000001"))  # per-prefix sequence
