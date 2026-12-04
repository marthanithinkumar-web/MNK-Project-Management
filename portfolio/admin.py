from django.contrib import admin
from django.db import transaction

from .models import AccessAuditEvent, Membership, Project


class MembershipInline(admin.TabularInline):
    model = Membership
    extra = 0


def role_snapshot(project):
    return {
        member.user_id: (member.user.get_username(), member.role)
        for member in project.memberships.select_related("user")
    }


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "weekly_reports_enabled")
    inlines = [MembershipInline]
    prepopulated_fields = {"slug": ("name",)}

    def has_delete_permission(self, request, obj=None):
        return False

    def save_formset(self, request, form, formset, change):
        if formset.model is not Membership:
            return super().save_formset(request, form, formset, change)

        project = form.instance
        with transaction.atomic():
            Project.objects.select_for_update().get(pk=project.pk)
            before = role_snapshot(project)
            super().save_formset(request, form, formset, change)
            after = role_snapshot(project)
            events = []
            for user_id in sorted(before.keys() | after.keys()):
                previous = before.get(user_id)
                current = after.get(user_id)
                if previous == current:
                    continue
                events.append(AccessAuditEvent(
                    project=project, actor_label=request.user.get_username(),
                    target_user_id=user_id, target_label=(current or previous)[0],
                    previous_role=previous[1] if previous else "",
                    new_role=current[1] if current else "",
                ))
            AccessAuditEvent.objects.bulk_create(events)


@admin.register(AccessAuditEvent)
class AccessAuditEventAdmin(admin.ModelAdmin):
    list_display = ("timestamp", "project", "target_label", "previous_role", "new_role", "actor_label")
    list_filter = ("project",)
    search_fields = ("target_label", "actor_label")
    readonly_fields = ("timestamp", "project", "target_user_id", "target_label", "previous_role",
                       "new_role", "actor_label")
    actions = None

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
