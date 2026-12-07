from unittest.mock import patch

from django.db import OperationalError
from django.test import TestCase
from django.urls import reverse


class HealthEndpointTests(TestCase):
    def test_available_database_returns_success(self):
        response = self.client.get(reverse("core:health"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"ok": True, "db": "up"})

    def test_database_outage_returns_service_unavailable(self):
        with patch(
            "apps.core.views.connection.cursor",
            side_effect=OperationalError("Database unavailable"),
        ):
            response = self.client.get(reverse("core:health"))

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"ok": False, "db": "down"})
        self.assertNotContains(response, "Database unavailable", status_code=503)

    def test_write_requests_are_rejected(self):
        response = self.client.post(reverse("core:health"))

        self.assertEqual(response.status_code, 405)
