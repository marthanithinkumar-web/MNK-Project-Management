from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError
from django.utils import timezone

from portfolio.models import Project
from portfolio.reports import generate_weekly_report


class Command(BaseCommand):
    help = "Store one weekly report per enabled project for the current UTC week."

    def handle(self, *args, **options):
        now = timezone.now()
        project_ids = list(Project.objects.filter(weekly_reports_enabled=True)
                           .values_list("pk", flat=True))
        created = 0
        failures = []
        for project_id in project_ids:
            try:
                created += generate_weekly_report(project_id, now)
            except Project.DoesNotExist:
                continue
            except DatabaseError:
                failures.append(str(project_id))

        self.stdout.write(f"Created {created} weekly reports.")
        if failures:
            raise CommandError(f"Weekly report generation failed for project IDs {', '.join(failures)}.")
