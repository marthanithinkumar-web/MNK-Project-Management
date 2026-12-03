from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from .models import AuditEvent, Membership, Project, WorkItem


class PortfolioTests(TestCase):
    def setUp(self):
        users = get_user_model().objects
        self.editor = users.create_user(username="editor")
        self.viewer = users.create_user(username="viewer")
        self.outsider = users.create_user(username="outsider")
        self.project = Project.objects.get(slug="posp")
        self.other = Project.objects.get(slug="max")
        self.url = reverse("project", args=[self.project.slug])
        Membership.objects.create(project=self.project, user=self.editor, role="editor")
        Membership.objects.create(project=self.project, user=self.viewer, role="viewer")
        self.payload = {
            "title": "Release checkpoint", "kind": "note", "status": "active",
            "description": "Decided to split imports.", "checkpoint": "Resume at delta sync",
            "due_on": "2026-12-20",
        }

    def test_seed_and_authentication_boundary(self):
        self.assertEqual(set(Project.objects.values_list("name", flat=True)), {
            "POSP", "FileWeave", "Max", "MNK Cloud", "MNK OS", "RailConnect",
        })
        self.assertRedirects(self.client.get("/"), "/accounts/login/?next=/")
        self.client.force_login(self.outsider)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.client.post(self.url, self.payload).status_code, 404)

    def test_dashboard_visibility_and_counts(self):
        WorkItem.objects.create(project=self.project, title="Open", kind="task", status="blocked")
        WorkItem.objects.create(project=self.project, title="Note", kind="note", status="blocked")
        WorkItem.objects.create(project=self.project, title="Done", kind="task", status="done")
        self.client.force_login(self.viewer)
        response = self.client.get("/")
        self.assertContains(response, "POSP")
        self.assertNotContains(response, "Max")
        project = response.context["projects"].get()
        self.assertEqual((project.open_count, project.blocked_count), (1, 1))

    def test_editor_create_update_search_and_audit(self):
        self.client.force_login(self.editor)
        self.assertRedirects(self.client.post(self.url, self.payload), self.url)
        item = self.project.work_items.get()
        item_url = reverse("edit_item", args=[self.project.slug, item.pk])
        self.assertContains(self.client.get(self.url, {"q": "delta", "kind": "note"}), item.title)
        self.assertContains(self.client.get(self.url, {"q": "delta", "kind": "task"}), "No matching work items.")
        self.assertRedirects(
            self.client.post(item_url, {**self.payload, "status": "done"}), item_url
        )
        item.refresh_from_db()
        self.assertEqual(item.status, "done")
        self.assertEqual(AuditEvent.objects.count(), 2)
        self.assertEqual(AuditEvent.objects.first().changes, {
            "status": {"before": "active", "after": "done"},
        })
        self.assertContains(self.client.get(item_url), "Development history")

    def test_viewer_cannot_write_and_items_are_project_scoped(self):
        item = self.project.work_items.create(title="Current", kind="task")
        other_item = self.other.work_items.create(title="Other project", kind="task")
        item_url = reverse("edit_item", args=[self.project.slug, item.pk])
        other_url = reverse("edit_item", args=[self.project.slug, other_item.pk])
        self.client.force_login(self.viewer)
        self.assertContains(self.client.get(item_url), "Current")
        self.assertEqual(self.client.post(self.url, self.payload).status_code, 403)
        self.assertEqual(self.client.post(item_url, self.payload).status_code, 403)
        self.client.force_login(self.editor)
        self.assertEqual(self.client.get(other_url).status_code, 404)
        self.assertEqual(self.client.post(other_url, self.payload).status_code, 404)
        self.assertFalse(AuditEvent.objects.exists())

    def test_invalid_form_and_csrf_leave_data_unchanged(self):
        self.client.force_login(self.editor)
        response = self.client.post(self.url, {**self.payload, "kind": "unknown"})
        self.assertContains(response, "Select a valid choice")
        strict_client = Client(enforce_csrf_checks=True)
        strict_client.force_login(self.editor)
        self.assertEqual(strict_client.post(self.url, self.payload).status_code, 403)
        self.assertFalse(WorkItem.objects.exists())
        self.assertFalse(AuditEvent.objects.exists())

    def test_audit_failure_rolls_back_creation(self):
        from unittest.mock import patch

        self.client.force_login(self.editor)
        with patch("portfolio.views.record_change", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.client.post(self.url, self.payload)
        self.assertFalse(WorkItem.objects.exists())

    def test_handoff_exports_saved_context_and_requires_project_access(self):
        item = self.project.work_items.create(
            title="Resume import", kind="task", description="Confirm source schema",
            checkpoint="Begin at the delta import",
        )
        url = reverse("download_handoff", args=[self.project.slug, item.pk])
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.outsider)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.viewer)
        response = self.client.get(url)
        self.assertContains(response, "Begin at the delta import")
        self.assertEqual(response.headers["Cache-Control"], "private, no-store")
        self.assertIn("attachment", response.headers["Content-Disposition"])
        self.assertEqual(self.client.post(url).status_code, 405)
