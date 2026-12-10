import re

from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from .password_change import MAX_ATTEMPTS, SESSION_KEY

NEW = "Walnut-Desk-2026!"


@override_settings(
    LOCAL_PREVIEW_ADMIN=False, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"
)
class PasswordChangeTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_superuser("owner", "owner@example.com", "Old-Pass-2026!")
        self.client.force_login(self.user)
        self.url = reverse("admin:password_change")

    def start(self, old="Old-Pass-2026!", new=NEW):
        return self.client.post(
            self.url,
            {"action": "start", "old_password": old, "new_password1": new, "new_password2": new},
        )

    def code(self):
        return re.search(r"\b(\d{6})\b", mail.outbox[0].body).group(1)

    def test_code_is_emailed_and_password_changes_only_after_it(self):
        self.start()
        self.assertEqual(mail.outbox[0].to, ["owner@example.com"])
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Old-Pass-2026!"))  # not yet
        response = self.client.post(self.url, {"action": "verify", "code": self.code()})
        self.assertRedirects(response, reverse("admin:index"), fetch_redirect_response=False)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(NEW))
        self.assertNotIn(SESSION_KEY, self.client.session)
        self.assertEqual(len(mail.outbox), 2)  # the "password changed" notice

    def test_wrong_current_password_sends_nothing(self):
        response = self.start(old="nope")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(mail.outbox, [])

    def test_weak_password_is_refused(self):
        self.start(new="admin")
        self.assertEqual(mail.outbox, [])

    def test_too_many_wrong_codes_cancel(self):
        self.start()
        wrong = "000000" if self.code() != "000000" else "111111"
        for _ in range(MAX_ATTEMPTS):
            self.client.post(self.url, {"action": "verify", "code": wrong})
        self.assertNotIn(SESSION_KEY, self.client.session)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Old-Pass-2026!"))

    def test_account_without_email_is_told_to_add_one(self):
        self.user.email = ""
        self.user.save()
        response = self.client.get(self.url)
        self.assertContains(response, reverse("admin:auth_user_change", args=[self.user.pk]))

    def test_needs_staff_login(self):
        self.client.logout()
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertIn("login", response["Location"])
