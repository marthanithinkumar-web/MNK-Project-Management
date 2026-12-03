from unittest.mock import patch
from urllib.error import URLError

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings

from .models import Membership, Project


@override_settings(PMS_DATABASE_PROVIDERS={"posp": {
    "neon": {"project_id": "pms-db", "endpoint_id": "ep-test", "token_env": "PMS_NEON_TOKEN_TEST"},
    "supabase": {"project_ref": "example", "token_env": "PMS_SUPABASE_TOKEN_TEST"},
}})
class DatabaseStatusTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.user = get_user_model().objects.create_user(username="database-reader")
        self.url = "/projects/posp/database-status/"

    def grant_access(self):
        Membership.objects.create(project=Project.objects.get(slug="posp"), user=self.user,
                                  role="viewer")
        self.client.force_login(self.user)

    @patch("portfolio.database_status.fetch_json")
    def test_outsider_cannot_trigger_provider_calls(self, fetch):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        fetch.assert_not_called()

    @patch.dict("os.environ", {"PMS_NEON_TOKEN_TEST": "neon", "PMS_SUPABASE_TOKEN_TEST": "supabase"})
    @patch("portfolio.database_status.fetch_json")
    def test_provider_states_are_cached_and_only_safe_fields_are_rendered(self, fetch):
        self.grant_access()
        fetch.side_effect = [
            {"endpoint": {"id": "ep-test", "current_state": "idle", "pending_state": "active",
                          "host": "private.example"}},
            [{"name": "db", "status": "ACTIVE_HEALTHY", "error": "private diagnostics"}],
        ]
        response = self.client.get(self.url)
        self.assertContains(response, "ACTIVE_HEALTHY")
        self.assertContains(response, "Pending state active")
        self.assertNotContains(response, "private.example")
        self.assertNotContains(response, "private diagnostics")
        self.assertIn("no-store", response.headers["Cache-Control"])
        self.assertContains(self.client.get(self.url), "ACTIVE_HEALTHY")
        self.assertEqual(fetch.call_count, 2)
        fetch.assert_any_call(
            "https://console.neon.tech/api/v2/projects/pms-db/endpoints/ep-test", "neon",
        )
        fetch.assert_any_call("https://api.supabase.com/v1/projects/example/health?services=db", "supabase")

    @patch.dict("os.environ", {"PMS_NEON_TOKEN_TEST": "neon", "PMS_SUPABASE_TOKEN_TEST": "supabase"})
    @patch("portfolio.database_status.fetch_json")
    def test_failure_and_missing_database_state_do_not_show_success(self, fetch):
        self.grant_access()
        fetch.side_effect = [URLError("offline"), [{"name": "auth", "status": "ACTIVE_HEALTHY"}]]
        response = self.client.get(self.url)
        self.assertContains(response, "Database status is unavailable", count=2)
        self.assertNotContains(response, "ACTIVE_HEALTHY")
