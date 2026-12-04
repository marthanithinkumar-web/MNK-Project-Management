from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import AccessAuditEvent, Membership, Project


class AccessAuditTests(TestCase):
    def setUp(self):
        users = get_user_model().objects
        self.admin = users.create_superuser(username="owner")
        self.member = users.create_user(username="project-member")
        self.project = Project.objects.get(slug="posp")
        self.url = reverse("admin:portfolio_project_change", args=[self.project.pk])
        self.client.force_login(self.admin)

    def submit(self, role, membership=None, delete=False):
        payload = {
            "name": self.project.name, "slug": self.project.slug, "_save": "Save",
            "memberships-TOTAL_FORMS": 1,
            "memberships-INITIAL_FORMS": int(membership is not None),
            "memberships-MIN_NUM_FORMS": 0,
            "memberships-MAX_NUM_FORMS": 1000,
            "memberships-0-project": self.project.pk,
            "memberships-0-id": membership.pk if membership else "",
            "memberships-0-user": self.member.pk,
            "memberships-0-role": role,
        }
        if delete:
            payload["memberships-0-DELETE"] = "on"
        return self.client.post(self.url, payload)

    def test_admin_records_grant_change_and_revocation(self):
        self.assertEqual(self.submit("viewer").status_code, 302)
        membership = self.project.memberships.get(user=self.member)
        self.assertEqual(self.submit("editor", membership).status_code, 302)
        self.assertEqual(self.submit("editor", membership).status_code, 302)
        self.assertEqual(self.submit("editor", membership, delete=True).status_code, 302)
        self.assertFalse(Membership.objects.filter(pk=membership.pk).exists())
        self.assertEqual(list(AccessAuditEvent.objects.order_by("pk").values_list(
            "previous_role", "new_role", "actor_label", "target_label",
        )), [
            ("", "viewer", "owner", "project-member"),
            ("viewer", "editor", "owner", "project-member"),
            ("editor", "", "owner", "project-member"),
        ])
        log = reverse("admin:portfolio_accessauditevent_changelist")
        self.assertContains(self.client.get(log), "project-member")
        event = AccessAuditEvent.objects.first()
        delete = reverse("admin:portfolio_accessauditevent_delete", args=[event.pk])
        self.assertEqual(self.client.post(delete, {"post": "yes"}).status_code, 403)

    def test_failure_rolls_back_membership_change(self):
        with patch("portfolio.admin.AccessAuditEvent.objects.bulk_create", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.submit("viewer")
        self.assertFalse(self.project.memberships.exists())
        self.assertFalse(AccessAuditEvent.objects.exists())
