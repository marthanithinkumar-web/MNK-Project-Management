from unittest.mock import patch
from urllib.error import URLError

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings

from .models import Membership, Project


@override_settings(PMS_DEPLOYMENT_PROVIDERS={
    "posp": {
        "render": {"service_id": "srv-example", "token_env": "PMS_RENDER_TOKEN_TEST"},
        "vercel": {"project_id": "prj_example", "team_id": "team_example",
                   "token_env": "PMS_VERCEL_TOKEN_TEST"},
    },
})
class DeploymentTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.user = get_user_model().objects.create_user(username="deployment-reader")
        self.project = Project.objects.get(slug="posp")
        self.url = "/projects/posp/deployments/"

    def grant_access(self):
        Membership.objects.create(project=self.project, user=self.user, role="viewer")
        self.client.force_login(self.user)

    @patch("portfolio.deployments.fetch_json")
    def test_route_blocks_unauthorized_provider_requests(self, fetch):
        self.assertEqual(self.client.get(self.url).status_code, 302)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        fetch.assert_not_called()

    @patch.dict("os.environ", {"PMS_RENDER_TOKEN_TEST": "render", "PMS_VERCEL_TOKEN_TEST": "vercel"})
    @patch("portfolio.deployments.fetch_json")
    def test_renders_scoped_data_and_caches(self, fetch):
        self.grant_access()
        fetch.side_effect = [
            [{"deploy": {"id": "dep-abc", "status": "live", "createdAt": "2026-12-03T08:00:00Z"}}],
            {"deployments": [
                {"uid": "dpl_abc", "readyState": "READY", "target": "production",
                 "created": 1796284800000, "projectId": "prj_example"},
                {"uid": "dpl_elsewhere", "projectId": "prj_other"},
            ]},
        ]
        response = self.client.get(self.url)
        self.assertContains(response, "dep-abc")
        self.assertContains(response, "dpl_abc")
        self.assertNotContains(response, "dpl_elsewhere")
        self.assertIn("no-store", response.headers["Cache-Control"])
        self.assertContains(self.client.get(self.url), "dpl_abc")
        self.assertEqual(fetch.call_count, 2)
        fetch.assert_any_call("https://api.render.com/v1/services/srv-example/deploys?limit=5", "render")
        fetch.assert_any_call(
            "https://api.vercel.com/v7/deployments?projectId=prj_example&limit=5&teamId=team_example",
            "vercel",
        )

    @patch.dict("os.environ", {"PMS_RENDER_TOKEN_TEST": "render", "PMS_VERCEL_TOKEN_TEST": "vercel"})
    @patch("portfolio.deployments.fetch_json")
    def test_one_provider_failure_preserves_other_provider_results(self, fetch):
        self.grant_access()
        fetch.side_effect = [URLError("provider down"), {"deployments": []}]
        response = self.client.get(self.url)
        self.assertContains(response, "Deployment data is unavailable", count=1)
        self.assertContains(response, "No deployments returned", count=1)

    @override_settings(PMS_DEPLOYMENT_PROVIDERS={"posp": {
        "render": {"service_id": "srv-example", "token_env": "PMS_SECRET_KEY"},
    }})
    @patch("portfolio.deployments.fetch_json")
    def test_general_application_secrets_cannot_be_used_as_provider_tokens(self, fetch):
        self.grant_access()
        self.assertContains(self.client.get(self.url), "Deployment data is unavailable")
        fetch.assert_not_called()
