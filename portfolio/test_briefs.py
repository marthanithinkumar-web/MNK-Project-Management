import json
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import Client, TestCase, override_settings

from .models import Membership, Project, WorkItem


@override_settings(PMS_OPENAI_API_KEY="test-key", PMS_OPENAI_MODEL="test-model",
                   PMS_AI_PROJECTS={"posp"})
class ProjectBriefTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.user = get_user_model().objects.create_user(username="brief-editor")
        self.project = Project.objects.get(slug="posp")
        self.membership = Membership.objects.create(project=self.project, user=self.user, role="editor")
        self.item = self.project.work_items.create(
            kind="task", title="Ship release", description="private description", checkpoint="secret",
        )
        self.client.force_login(self.user)
        self.url = "/projects/posp/ai-brief/"

    def provider_result(self, source):
        return {"status": "completed", "output": [{
            "type": "message",
            "content": [{"type": "output_text", "text": json.dumps({
                "summary": [{"text": "<script>alert(1)</script>", "source_ids": [source]}],
                "risks": [], "next_steps": [],
            })}],
        }]}

    @patch("portfolio.briefs._request")
    def test_sends_only_selected_metadata_and_links_validated_sources(self, request):
        request.return_value = self.provider_result(self.item.pk)
        response = self.client.post(self.url, {"sources": self.item.pk})
        self.assertContains(response, "Draft for review")
        self.assertContains(response, f"/projects/posp/work/{self.item.pk}/")
        self.assertContains(response, "&lt;script&gt;")
        self.assertIn("no-store", response.headers["Cache-Control"])
        payload = request.call_args.args[0]
        self.assertFalse(payload["store"])
        self.assertEqual(json.loads(payload["input"]), [{
            "id": self.item.pk, "title": self.item.title, "kind": "Task",
            "status": "Planned", "due_on": None,
        }])
        self.assertNotIn("tools", payload)
        self.assertEqual(self.client.post(self.url, {"sources": self.item.pk}).status_code, 429)
        request.assert_called_once()
        self.assertEqual(WorkItem.objects.count(), 1)

    @patch("portfolio.briefs._request")
    def test_rejects_unselected_cross_project_and_sensitive_sources(self, request):
        other = Project.objects.get(slug="max").work_items.create(kind="task", title="Other")
        for kind in ("note", "security"):
            private = self.project.work_items.create(kind=kind, title=f"Private {kind}")
            self.assertEqual(self.client.post(self.url, {"sources": private.pk}).status_code, 400)
        self.assertEqual(self.client.post(self.url, {"sources": other.pk}).status_code, 400)
        request.assert_not_called()

    @patch("portfolio.briefs._request")
    def test_rejects_fabricated_source_and_viewer_access(self, request):
        self.membership.role = "viewer"
        self.membership.save()
        self.assertEqual(self.client.post(self.url, {"sources": self.item.pk}).status_code, 403)
        request.assert_not_called()
        self.membership.role = "editor"
        self.membership.save()
        request.return_value = self.provider_result(self.item.pk + 100)
        self.assertContains(self.client.post(self.url, {"sources": self.item.pk}),
                            "did not return a usable brief", status_code=502)

    @override_settings(PMS_AI_PROJECTS=set())
    @patch("portfolio.briefs._request")
    def test_disabled_projects_and_missing_csrf_never_call_provider(self, request):
        self.assertEqual(self.client.post(self.url, {"sources": self.item.pk}).status_code, 404)
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.user)
        self.assertEqual(strict.post(self.url, {"sources": self.item.pk}).status_code, 403)
        request.assert_not_called()
