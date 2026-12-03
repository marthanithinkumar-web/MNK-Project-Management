from unittest.mock import patch
from urllib.error import URLError

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings

from .github import PMS_REPOSITORY, Repository, repository_activity
from .models import Membership, Project


class GitHubActivityTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.user = get_user_model().objects.create_user(username="reader")
        self.project = Project.objects.get(slug="posp")
        self.public = Repository(PMS_REPOSITORY)
        self.private = Repository("example/posp", 42, 123)

    @patch("portfolio.github._request")
    def test_formats_and_caches_public_activity_by_page(self, request):
        request.side_effect = [
            ({"workflow_runs": [{"id": 123, "name": "CI", "head_branch": "main",
                                 "status": "completed", "conclusion": "success"}]},
             '<https://other.example/>; rel="next"'),
            ([{"number": 12, "title": "Improve roadmap", "draft": True}], ""),
            ({"workflow_runs": []}, ""),
        ]
        runs, pulls = repository_activity(self.public)
        self.assertEqual(runs["rows"][0]["detail"], "main · success")
        self.assertEqual(runs["next_page"], 2)
        self.assertEqual(pulls["rows"][0]["url"], f"https://github.com/{PMS_REPOSITORY}/pull/12")
        self.assertEqual(pulls["rows"][0]["detail"], "Draft")
        self.assertEqual(repository_activity(self.public), [runs, pulls])
        self.assertEqual(request.call_count, 2)
        next_runs, same_pulls = repository_activity(self.public, runs_page=2)
        self.assertEqual(next_runs["rows"], [])
        self.assertEqual(same_pulls, pulls)
        request.assert_called_with(
            f"repos/{PMS_REPOSITORY}/actions/runs?per_page=10&page=2", token=None,
        )

    @patch("portfolio.github._request")
    def test_partial_provider_failure_stays_visible(self, request):
        request.side_effect = [URLError("unavailable"), ([], "")]
        runs, pulls = repository_activity(self.public)
        self.assertTrue(runs["unavailable"])
        self.assertEqual(pulls["rows"], [])
        self.assertIn("checked_at", pulls)

    @override_settings(PMS_GITHUB_REPOSITORIES={"posp": "example/posp"})
    @patch("portfolio.views.repository_activity")
    def test_project_access_and_independent_pagination(self, activity):
        activity.return_value = [
            {"name": "Workflow runs", "key": "runs_page", "page": 2, "next_page": 3},
            {"name": "Open PRs", "key": "pulls_page", "page": 100},
        ]
        url = "/projects/posp/github/?runs_page=2&pulls_page=999"
        self.assertEqual(self.client.get("/github/").status_code, 302)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(url).status_code, 404)
        activity.assert_not_called()
        Membership.objects.create(project=self.project, user=self.user, role=Membership.Role.VIEWER)
        response = self.client.get(url)
        self.assertContains(response, "example/posp")
        self.assertContains(response, "runs_page=3&amp;pulls_page=999")
        self.assertIn("no-store", response.headers["Cache-Control"])
        activity.assert_called_once_with(Repository("example/posp"), 2, 100)

    @override_settings(PMS_GITHUB_REPOSITORIES={"posp": {"name": "example/posp", "installation_id": 42}})
    @patch("portfolio.views.repository_activity")
    def test_incomplete_private_mapping_is_not_treated_as_public(self, activity):
        Membership.objects.create(project=self.project, user=self.user, role=Membership.Role.VIEWER)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get("/projects/posp/github/").status_code, 404)
        activity.assert_not_called()

    @override_settings(PMS_GITHUB_APP_CLIENT_ID="", PMS_GITHUB_APP_PRIVATE_KEY="")
    @patch("portfolio.github._request")
    def test_private_config_does_not_fall_back_to_public_or_reuse_public_cache(self, request):
        request.side_effect = [({"workflow_runs": []}, ""), ([], "")]
        repository_activity(Repository(self.private.name))
        results = repository_activity(self.private)
        self.assertTrue(all(section["unavailable"] for section in results))
        self.assertEqual(request.call_count, 2)

    @patch("portfolio.github._request")
    def test_app_jwt_and_single_repository_token(self, request):
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                serialization.NoEncryption()).decode("ascii")
        request.side_effect = [
            ({"token": "test-installation-token"}, ""),
            ({"workflow_runs": []}, ""),
            ([], ""),
        ]
        with override_settings(PMS_GITHUB_APP_CLIENT_ID="test-client", PMS_GITHUB_APP_PRIVATE_KEY=pem):
            results = repository_activity(self.private)
        self.assertTrue(all("checked_at" in section for section in results))
        exchange, runs, pulls = request.call_args_list
        self.assertEqual(exchange.args[0], "app/installations/42/access_tokens")
        self.assertEqual(exchange.kwargs["payload"], {
            "repository_ids": [123],
            "permissions": {"actions": "read", "pull_requests": "read"},
        })
        claims = jwt.decode(exchange.kwargs["token"], key.public_key(), algorithms=["RS256"])
        self.assertEqual(claims["iss"], "test-client")
        self.assertEqual(claims["exp"] - claims["iat"], 600)
        self.assertEqual(runs.kwargs["token"], "test-installation-token")
        self.assertEqual(pulls.kwargs["token"], "test-installation-token")
