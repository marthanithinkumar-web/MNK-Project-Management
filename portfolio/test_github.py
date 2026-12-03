from unittest.mock import patch
from urllib.error import URLError

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings

from .github import PMS_REPOSITORY, repository_activity
from .models import Membership, Project


class GitHubActivityTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.user = get_user_model().objects.create_user(username="reader")

    @patch("portfolio.github._read")
    def test_formats_and_caches_public_activity(self, read):
        read.side_effect = [
            {"workflow_runs": [{"id": 123, "name": "CI", "head_branch": "main",
                                "status": "completed", "conclusion": "success"}]},
            [{"number": 12, "title": "Improve roadmap", "draft": True}],
        ]
        runs, pulls = repository_activity(PMS_REPOSITORY)
        self.assertEqual(runs["rows"][0]["detail"], "main · success")
        self.assertEqual(pulls["rows"][0]["url"], f"https://github.com/{PMS_REPOSITORY}/pull/12")
        self.assertEqual(pulls["rows"][0]["detail"], "Draft")
        self.assertEqual(repository_activity(PMS_REPOSITORY), [runs, pulls])
        self.assertEqual(read.call_count, 2)

    @patch("portfolio.github._read")
    def test_partial_provider_failure_stays_visible(self, read):
        read.side_effect = [URLError("unavailable"), []]
        runs, pulls = repository_activity(PMS_REPOSITORY)
        self.assertTrue(runs["unavailable"])
        self.assertEqual(pulls["rows"], [])
        self.assertIn("checked_at", pulls)

    @override_settings(PMS_GITHUB_REPOSITORIES={"posp": "example/posp"})
    @patch("portfolio.views.repository_activity", return_value=[])
    def test_project_permissions_and_configuration(self, activity):
        self.assertEqual(self.client.get("/github/").status_code, 302)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get("/projects/posp/github/").status_code, 404)
        activity.assert_not_called()
        Membership.objects.create(project=Project.objects.get(slug="posp"), user=self.user,
                                  role=Membership.Role.VIEWER)
        self.assertContains(self.client.get("/projects/posp/github/"), "example/posp")
        activity.assert_called_once_with("example/posp")

    @override_settings(PMS_GITHUB_REPOSITORIES={"posp": "example/.."})
    @patch("portfolio.views.repository_activity")
    def test_invalid_repository_is_not_requested(self, activity):
        Membership.objects.create(project=Project.objects.get(slug="posp"), user=self.user,
                                  role=Membership.Role.VIEWER)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get("/projects/posp/github/").status_code, 404)
        activity.assert_not_called()
