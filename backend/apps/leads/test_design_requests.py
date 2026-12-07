import json
from datetime import timedelta
from io import BytesIO
from unittest.mock import patch

from django.contrib import admin
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from apps.core.roles import sync_roles
from apps.notifications.tasks import queue_quote_emails, send_sales_new_quote

from .admin import QuoteAttachmentInline, QuoteRequestAdmin
from .models import QuoteAttachment, QuoteRequest


@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "private": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
)
class DesignRequestTests(TestCase):
    def setUp(self):
        cache.clear()
        patcher = patch("apps.leads.views.queue_quote_emails")
        patcher.start()
        self.addCleanup(patcher.stop)

    def payload(self, kind="personalization"):
        return {
            "name": "Test Customer",
            "phone": "+201001234567",
            "email": "test@example.com",
            "country": "EG",
            "organization": "Test Organization",
            "request_kind": kind,
            "privacy_consent": True,
            "request_details": (
                {
                    "line1": "Test Name",
                    "line2": "Director",
                    "style": "classic",
                    "base_finish": "walnut",
                }
                if kind == "personalization"
                else {
                    "job_title": "Director",
                    "city": "Cairo",
                    "offices": 4,
                    "customization": "logo",
                    "required_date": (timezone.localdate() + timedelta(days=7)).isoformat(),
                }
            ),
        }

    def post(self, data):
        return self.client.post(
            reverse("leads:quote-create"), data, content_type="application/json"
        )

    def image(self):
        stream = BytesIO()
        Image.new("RGB", (3, 3)).save(stream, format="PNG")
        return SimpleUploadedFile("logo.png", stream.getvalue(), content_type="image/png")

    def test_personalization_is_persisted_with_reference(self):
        response = self.post(self.payload())
        self.assertEqual(response.status_code, 201, response.content)
        quote = QuoteRequest.objects.get(reference=response.json()["reference"])
        self.assertEqual(quote.personalization["line1"], "Test Name")
        self.assertEqual(quote.request_details, quote.personalization)

    def test_consent_and_valid_design_are_required(self):
        data = self.payload()
        data["privacy_consent"] = False
        self.assertEqual(self.post(data).status_code, 400)
        data["privacy_consent"] = True
        data["request_details"]["line1"] = " "
        self.assertEqual(self.post(data).status_code, 400)
        self.assertFalse(QuoteRequest.objects.exists())

    def test_lettering_finish_slug_and_file_only_modes(self):
        data = self.payload()
        data["request_details"].update(
            style="ruqaa", style_name="رقعة", base_finish="walnut-black", notes="Gold"
        )
        response = self.post(data)
        self.assertEqual(response.status_code, 201, response.content)
        details = QuoteRequest.objects.get().request_details
        self.assertEqual(
            (details["style"], details["style_name"], details["base_finish"], details["notes"]),
            ("ruqaa", "رقعة", "walnut-black", "Gold"),
        )
        logo = self.payload()
        logo["request_details"] = {"mode": "logo", "line1": "", "notes": "Our emblem"}
        self.assertEqual(self.post(logo).status_code, 201)
        unknown = self.payload()
        unknown["request_details"]["style"] = "comic-sans"
        self.assertEqual(self.post(unknown).status_code, 400)

    def test_corporate_date_and_contact_requirements(self):
        data = self.payload("corporate")
        data["request_details"]["required_date"] = timezone.localdate().isoformat()
        self.assertEqual(self.post(data).status_code, 400)
        data = self.payload("corporate")
        data["email"] = ""
        self.assertEqual(self.post(data).status_code, 400)
        data = self.payload("corporate")
        response = self.post(data)
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(QuoteRequest.objects.get().request_details["offices"], 4)

    def test_multipart_keeps_details_and_private_file(self):
        data = self.payload()
        data["request_details"] = json.dumps(data["request_details"])
        data["files"] = [self.image()]
        response = self.client.post(reverse("leads:quote-create"), data)
        self.assertEqual(response.status_code, 201, response.content)
        attachment = QuoteAttachment.objects.get()
        self.assertEqual(attachment.original_name, "logo.png")
        self.assertEqual(attachment.quote.request_details["style"], "classic")
        self.assertTrue(attachment.file.storage.exists(attachment.file.name))
        self.assertEqual(
            self.client.get(reverse("leads:attachment-download", args=[attachment.pk])).status_code,
            302,
        )

    def test_fake_image_and_excess_files_are_rejected(self):
        for files in [
            [SimpleUploadedFile("fake.png", b"not an image", content_type="image/png")],
            [self.image() for _ in range(4)],
        ]:
            with self.subTest(count=len(files)):
                data = self.payload()
                data["request_details"] = json.dumps(data["request_details"])
                data["files"] = files
                self.assertEqual(
                    self.client.post(reverse("leads:quote-create"), data).status_code, 400
                )
        self.assertFalse(QuoteRequest.objects.exists())

    def test_svg_accepts_artwork_but_rejects_entity_declarations(self):
        for content, expected in [
            (b'<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0"/></svg>', 201),
            ('<!DOCTYPE svg [<!ENTITY x "unsafe">]><svg>&x;</svg>'.encode("utf-16"), 400),
        ]:
            with self.subTest(expected=expected):
                data = self.payload()
                data["request_details"] = json.dumps(data["request_details"])
                data["files"] = [
                    SimpleUploadedFile("logo.svg", content, content_type="image/svg+xml")
                ]
                response = self.client.post(reverse("leads:quote-create"), data)
                self.assertEqual(response.status_code, expected, response.content)

    def test_confidential_request_and_download_are_admin_only(self):
        admin_group, sales_group = sync_roles()
        sales = User.objects.create_user("sales-design", is_staff=True)
        sales.groups.add(sales_group)
        manager = User.objects.create_user("manager-design", is_staff=True)
        manager.groups.add(admin_group)
        data = self.payload("corporate")
        data["confidential"] = True
        self.assertEqual(self.post(data).status_code, 201)
        quote = QuoteRequest.objects.get()
        attachment = QuoteAttachment.objects.create(
            quote=quote, file=self.image(), original_name="logo.png"
        )
        url = reverse("leads:attachment-download", args=[attachment.pk])
        request = RequestFactory().get("/")
        model_admin = QuoteRequestAdmin(QuoteRequest, admin.site)
        inline = QuoteAttachmentInline(QuoteRequest, admin.site)
        request.user = sales
        self.assertFalse(model_admin.get_queryset(request).exists())
        self.assertFalse(inline.has_view_permission(request, quote))
        self.client.force_login(sales)
        self.assertEqual(self.client.get(url).status_code, 403)
        request.user = manager
        self.assertTrue(model_admin.get_queryset(request).exists())
        self.client.force_login(manager)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response["Content-Disposition"])
        self.assertEqual(response["Cache-Control"], "private, no-store")
        # Consume through the test client, which closes the file without dropping the
        # test transaction's DB connection (a bare response.close() would).
        self.assertTrue(b"".join(response.streaming_content))
        quote.confidential = False
        quote.save()
        request.user = sales
        self.assertTrue(inline.has_view_permission(request, quote))
        self.client.force_login(sales)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(b"".join(response.streaming_content))

    def test_confidential_request_never_queues_sales_email(self):
        data = self.payload("corporate")
        data["confidential"] = True
        self.post(data)
        quote = QuoteRequest.objects.get()
        with patch("apps.notifications.tasks.async_task") as enqueue:
            with self.captureOnCommitCallbacks(execute=True):
                queue_quote_emails(quote)
            self.assertEqual(enqueue.call_count, 1)
            self.assertEqual(
                enqueue.call_args.args[0], "apps.notifications.tasks.send_quote_received"
            )
        with patch("apps.notifications.tasks.send_templated") as send:
            self.assertEqual(send_sales_new_quote(quote.pk), 0)
            send.assert_not_called()
