from datetime import UTC, date, datetime
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

from .models import AuditEvent, Membership, Project, WorkItem
from .reports import generate_weekly_report


class WeeklyReportTests(TestCase):
    def setUp(self):
        self.project = Project.objects.get(slug="posp")
        self.project.weekly_reports_enabled = True
        self.project.save(update_fields=["weekly_reports_enabled"])
        self.other = Project.objects.get(slug="max")
        self.now = datetime(2026, 12, 3, 8, tzinfo=UTC)

    def test_weekly_command_is_idempotent_and_scoped(self):
        item = self.project.work_items.create(title="Task", kind="task", status="blocked",
                                              due_on=date(2026, 12, 2))
        self.project.work_items.create(title="Memory", kind="note", status="active")
        self.other.work_items.create(title="Other", kind="task", status="blocked")
        event = AuditEvent.objects.create(project=self.project, item=item, action="updated")
        AuditEvent.objects.filter(pk=event.pk).update(
            timestamp=datetime(2026, 11, 29, 23, 59, tzinfo=UTC),
        )
        current_week = AuditEvent.objects.create(project=self.project, item=item, action="updated")
        AuditEvent.objects.filter(pk=current_week.pk).update(
            timestamp=datetime(2026, 11, 30, tzinfo=UTC),
        )
        with patch("portfolio.management.commands.generate_weekly_reports.timezone.now",
                   return_value=self.now):
            call_command("generate_weekly_reports", stdout=StringIO())
            item.status = WorkItem.Status.DONE
            item.save()
            call_command("generate_weekly_reports", stdout=StringIO())
        report = self.project.weekly_reports.get()
        self.assertEqual(report.week_start, date(2026, 11, 30))
        self.assertEqual((report.active, report.blocked, report.done, report.overdue), (0, 1, 0, 1))
        self.assertEqual(report.activity_count, 1)
        self.assertFalse(self.other.weekly_reports.exists())
        self.assertTrue(generate_weekly_report(
            self.project.pk, datetime(2026, 12, 7, tzinfo=UTC),
        ))
        self.assertEqual(self.project.weekly_reports.count(), 2)

    def test_report_history_requires_project_membership(self):
        generate_weekly_report(self.project.pk, self.now)
        url = "/projects/posp/reports/"
        user = get_user_model().objects.create_user(username="reports-viewer")
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(user)
        self.assertEqual(self.client.get(url).status_code, 404)
        Membership.objects.create(project=self.project, user=user, role="viewer")
        self.assertContains(self.client.get(url), "Week of 30 Nov 2026")
