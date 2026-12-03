from datetime import UTC, datetime, time, timedelta

from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone

from .models import Project, WeeklyReport, WorkItem


def generate_weekly_report(project_id, now):
    day = now.astimezone(UTC).date()
    week_start = day - timedelta(days=day.weekday())
    activity_start = datetime.combine(week_start - timedelta(days=7), time.min, tzinfo=UTC)
    activity_end = datetime.combine(week_start, time.min, tzinfo=UTC)
    with transaction.atomic():
        project = Project.objects.select_for_update().get(pk=project_id)
        if not project.weekly_reports_enabled or project.weekly_reports.filter(
            week_start=week_start,
        ).exists():
            return False

        tracked = project.work_items.exclude(kind=WorkItem.Kind.NOTE)
        counts = tracked.aggregate(
            planned=Count("pk", filter=Q(status=WorkItem.Status.PLANNED)),
            active=Count("pk", filter=Q(status=WorkItem.Status.ACTIVE)),
            blocked=Count("pk", filter=Q(status=WorkItem.Status.BLOCKED)),
            done=Count("pk", filter=Q(status=WorkItem.Status.DONE)),
            overdue=Count("pk", filter=Q(due_on__lt=day) & ~Q(status=WorkItem.Status.DONE)),
        )
        activity_count = project.events.filter(
            timestamp__gte=activity_start, timestamp__lt=activity_end,
        ).exclude(item__kind=WorkItem.Kind.NOTE).count()

        _, created = WeeklyReport.objects.get_or_create(
            project=project,
            week_start=week_start,
            defaults={"generated_at": timezone.now(), "activity_count": activity_count, **counts},
        )
        return created
