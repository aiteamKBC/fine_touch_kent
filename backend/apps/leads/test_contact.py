from unittest.mock import patch

from django.contrib.auth.models import Group, User
from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.module_loading import import_string

from apps.core.models import SiteSettings
from apps.core.roles import ADMIN_GROUP, SALES_GROUP

from .models import ContactMessage, LeadStatus


def run_task_now(func_path, *args, **kwargs):
    return import_string(func_path)(*args)


@override_settings(
    SALES_EMAIL="", SITE_URL="https://kent.example", BACKEND_URL="https://kent.example"
)
class ContactApiTests(TestCase):
    url = reverse("leads:contact-create")

    @classmethod
    def setUpTestData(cls):
        site = SiteSettings.get_solo()
        site.company_name_ar = "شركة كنت"
        site.sales_email = "sales@kent.example"
        site.save()

    def setUp(self):
        cache.clear()
        patcher = patch("apps.notifications.tasks.async_task", side_effect=run_task_now)
        patcher.start()
        self.addCleanup(patcher.stop)

    def post(self, data, lang="en", **extra):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(
                f"{self.url}?lang={lang}", data, content_type="application/json", **extra
            )

    def test_home_form_name_email_message(self):
        response = self.post(
            {"name": " Mona ", "email": "mona@example.com", "message": "Hello", "website": ""}
        )
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json(), {"ok": True})
        message = ContactMessage.objects.get()
        self.assertEqual(message.name, "Mona")
        self.assertEqual(message.subject, "general")
        self.assertEqual(message.status, LeadStatus.NEW)
        self.assertEqual(message.language, "en")

        self.assertEqual(len(mail.outbox), 1)
        sales = mail.outbox[0]
        self.assertEqual(sales.to, ["sales@kent.example"])
        self.assertEqual(sales.reply_to, ["mona@example.com"])
        self.assertIn("رسالة تواصل جديدة", sales.subject)
        self.assertIn("Hello", sales.body)
        self.assertIn(
            f"https://kent.example/admin/leads/contactmessage/{message.pk}/change/", sales.body
        )

    def test_full_contact_page_payload(self):
        response = self.post(
            {
                "name": "Omar",
                "phone": "+20 100 123 4567",
                "subject": "after_sales",
                "message": "My order",
                "utm": {"utm_source": "fb", "x": "y"},
            }
        )
        self.assertEqual(response.status_code, 201)
        message = ContactMessage.objects.get()
        self.assertEqual(message.subject, "after_sales")
        self.assertEqual(message.utm, {"utm_source": "fb"})
        self.assertEqual(mail.outbox[0].reply_to, [])

    def test_requires_email_or_phone_localized(self):
        ar = self.post({"name": "A", "message": "x"}, lang="ar")
        self.assertEqual(ar.status_code, 400)
        self.assertEqual(ar.json()["email"], ["يرجى إدخال البريد الإلكتروني أو رقم الموبايل."])
        en = self.post({"name": "A", "message": "x"}, lang="en").json()
        self.assertEqual(en["email"], ["Please enter an email address or a mobile number."])

    def test_required_fields_and_bad_subject(self):
        errors = self.post({}, lang="ar").json()
        self.assertTrue({"name", "message"} <= set(errors))
        bad = self.post({"name": "A", "email": "a@b.co", "message": "x", "subject": "spam"})
        self.assertIn("subject", bad.json())
        self.assertFalse(ContactMessage.objects.exists())

    def test_honeypot_origin_and_rate_limit(self):
        data = {"name": "A", "email": "a@b.co", "message": "x"}
        spam = self.post({**data, "website": "http://spam"})
        self.assertEqual(spam.json(), {"ok": True})
        self.assertFalse(ContactMessage.objects.exists())
        self.assertEqual(self.post(data, HTTP_ORIGIN="https://evil.example").status_code, 403)
        codes = [self.post(data).status_code for _ in range(4)]
        self.assertEqual(codes, [201, 201, 201, 429])


class ContactAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user("boss", password="x" * 12, is_staff=True)
        cls.admin.groups.add(Group.objects.get(name=ADMIN_GROUP))
        cls.sales = User.objects.create_user("sales", password="x" * 12, is_staff=True)
        cls.sales.groups.add(Group.objects.get(name=SALES_GROUP))
        cls.message = ContactMessage.objects.create(name="=cmd", email="a@b.co", message="hello")

    def test_sales_changes_status_and_notes_only(self):
        self.client.force_login(self.sales)
        url = reverse("admin:leads_contactmessage_change", args=[self.message.pk])
        form = self.client.get(url).context["adminform"].form
        self.assertEqual(set(form.fields), {"status", "internal_notes"})
        self.client.post(url, {"status": "CONTACTED", "internal_notes": "ok", "name": "X"})
        self.message.refresh_from_db()
        self.assertEqual((self.message.status, self.message.name), ("CONTACTED", "=cmd"))
        delete = reverse("admin:leads_contactmessage_delete", args=[self.message.pk])
        self.assertEqual(self.client.get(delete).status_code, 403)

    def test_csv_export(self):
        self.client.force_login(self.sales)
        response = self.client.post(
            reverse("admin:leads_contactmessage_changelist"),
            {"action": "export_csv", "_selected_action": [self.message.pk]},
        )
        self.assertEqual(response.status_code, 200)
        body = response.content.decode("utf-8")
        self.assertIn("'=cmd", body)
        self.assertIn("hello", body)
