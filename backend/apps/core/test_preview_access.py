from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.contrib.sessions.middleware import SessionMiddleware
from django.http import HttpResponse
from django.test import RequestFactory, TestCase, override_settings

from .preview_access import LocalPreviewAdminMiddleware


@override_settings(DEBUG=True, LOCAL_PREVIEW_ADMIN=True, ALLOWED_HOSTS=["localhost", "example.com"])
class LocalPreviewAccessTests(TestCase):
    def request(self, path="/admin/", host="localhost", remote="127.0.0.1"):
        request = RequestFactory().get(path, HTTP_HOST=host, REMOTE_ADDR=remote)
        SessionMiddleware(lambda r: HttpResponse()).process_request(request)
        request.user = AnonymousUser()
        LocalPreviewAdminMiddleware(lambda r: HttpResponse())(request)
        return request

    def test_loopback_admin_opens_without_password(self):
        request = self.request()
        self.assertTrue(request.user.is_superuser)
        self.assertFalse(request.user.has_usable_password())
        self.request()
        self.assertEqual(get_user_model().objects.count(), 1)

    def test_remote_and_public_hosts_never_sign_in(self):
        self.assertFalse(self.request(remote="192.168.1.2").user.is_authenticated)
        self.assertFalse(self.request(host="example.com").user.is_authenticated)

    @override_settings(DEBUG=False)
    def test_production_never_signs_in(self):
        self.assertFalse(self.request().user.is_authenticated)

    @override_settings(LOCAL_PREVIEW_ADMIN=False)
    def test_disabled_preview_never_signs_in(self):
        self.assertFalse(self.request().user.is_authenticated)

    def test_customer_and_api_paths_never_sign_in(self):
        self.assertFalse(self.request(path="/api/settings/").user.is_authenticated)
