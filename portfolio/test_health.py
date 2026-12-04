from unittest.mock import patch

from django.db import OperationalError
from django.test import TestCase


class HealthTests(TestCase):
    def test_anonymous_health_endpoints_are_safe_and_not_cached(self):
        for path, status in (("/health/live/", "live"), ("/health/ready/", "ready")):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.json(), {"status": status})
                self.assertIn("no-store", response.headers["Cache-Control"])
                self.assertEqual(self.client.head(path).status_code, 200)
                self.assertEqual(self.client.post(path).status_code, 405)

    def test_database_failure_preserves_liveness_and_hides_diagnostics(self):
        with patch("pms.health.connection.cursor", side_effect=OperationalError("private connection details")):
            response = self.client.get("/health/ready/")
            self.assertEqual(response.status_code, 503)
            self.assertEqual(response.json(), {"status": "unavailable"})
            self.assertEqual(self.client.get("/health/live/").status_code, 200)
