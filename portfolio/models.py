from django.conf import settings
from django.db import models


class Project(models.Model):
    name = models.CharField(max_length=120)
    slug = models.SlugField(unique=True)
    weekly_reports_enabled = models.BooleanField(default=False)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Membership(models.Model):
    class Role(models.TextChoices):
        VIEWER = "viewer", "Viewer"
        EDITOR = "editor", "Editor"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    role = models.CharField(max_length=10, choices=Role.choices)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["project", "user"], name="unique_project_member")
        ]


class WorkItem(models.Model):
    class Kind(models.TextChoices):
        REQUIREMENT = "requirement", "Requirement"
        TASK = "task", "Task"
        MILESTONE = "milestone", "Milestone"
        BUG = "bug", "Bug"
        SECURITY = "security", "Security"
        NOTE = "note", "Project memory"

    class Status(models.TextChoices):
        PLANNED = "planned", "Planned"
        ACTIVE = "active", "In progress"
        BLOCKED = "blocked", "Blocked"
        DONE = "done", "Done"

    project = models.ForeignKey(Project, on_delete=models.PROTECT, related_name="work_items")
    kind = models.CharField(max_length=16, choices=Kind.choices)
    title = models.CharField(max_length=180)
    description = models.TextField(max_length=12000, blank=True)
    checkpoint = models.TextField(max_length=4000, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PLANNED)
    due_on = models.DateField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at", "-pk"]


class AuditEvent(models.Model):
    project = models.ForeignKey(Project, on_delete=models.PROTECT, related_name="events")
    item = models.ForeignKey(WorkItem, on_delete=models.PROTECT)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    actor_label = models.CharField(max_length=150)
    action = models.CharField(max_length=12)
    changes = models.JSONField(default=dict)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-timestamp", "-pk"]


class WeeklyReport(models.Model):
    project = models.ForeignKey(Project, on_delete=models.PROTECT, related_name="weekly_reports")
    week_start = models.DateField()
    generated_at = models.DateTimeField()
    planned = models.PositiveIntegerField()
    active = models.PositiveIntegerField()
    blocked = models.PositiveIntegerField()
    done = models.PositiveIntegerField()
    overdue = models.PositiveIntegerField()
    activity_count = models.PositiveIntegerField()

    class Meta:
        ordering = ["-week_start"]
        constraints = [
            models.UniqueConstraint(fields=["project", "week_start"], name="unique_project_report_week")
        ]


class AccessAuditEvent(models.Model):
    project = models.ForeignKey(Project, on_delete=models.PROTECT, related_name="access_events")
    actor_label = models.CharField(max_length=150)
    target_user_id = models.PositiveBigIntegerField()
    target_label = models.CharField(max_length=150)
    previous_role = models.CharField(max_length=10, choices=Membership.Role.choices, blank=True)
    new_role = models.CharField(max_length=10, choices=Membership.Role.choices, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-timestamp", "-pk"]
