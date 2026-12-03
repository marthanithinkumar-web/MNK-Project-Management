from django import forms
from django.conf import settings
from django.core.cache import cache
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, F, Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe, require_http_methods

from . import briefs
from .database_status import project_database_status
from .deployments import project_deployments
from .github import (
    PMS_REPOSITORY, Repository, activity_page, configured_repository, repository_activity,
)
from .models import AuditEvent, Membership, Project, WorkItem


class WorkItemForm(forms.ModelForm):
    class Meta:
        model = WorkItem
        fields = ("kind", "title", "description", "checkpoint", "status", "due_on")
        widgets = {
            "due_on": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "description": forms.Textarea(attrs={"rows": 4}),
            "checkpoint": forms.Textarea(attrs={"rows": 3}),
        }


def visible_projects(user):
    projects = Project.objects.all()
    if user.is_superuser:
        return projects
    return projects.filter(memberships__user=user)


def can_edit(user, project):
    return user.is_superuser or project.memberships.filter(
        user=user, role=Membership.Role.EDITOR
    ).exists()


def snapshot(item):
    return {field: str(getattr(item, field) or "") for field in WorkItemForm.Meta.fields}


def record_change(user, item, action, before):
    after = snapshot(item)
    changes = {
        field: {"before": before.get(field, ""), "after": value}
        for field, value in after.items() if before.get(field, "") != value
    }
    AuditEvent.objects.create(
        project=item.project, item=item, actor=user, actor_label=user.get_username(),
        action=action, changes=changes,
    )


@require_safe
@login_required
def dashboard(request):
    projects = visible_projects(request.user).annotate(
        open_count=Count("work_items", filter=~Q(work_items__status=WorkItem.Status.DONE)
                         & ~Q(work_items__kind=WorkItem.Kind.NOTE), distinct=True),
        blocked_count=Count("work_items", filter=Q(work_items__status=WorkItem.Status.BLOCKED)
                            & ~Q(work_items__kind=WorkItem.Kind.NOTE), distinct=True),
    )
    return render(request, "portfolio/dashboard.html", {"projects": projects})


@require_http_methods(["GET", "HEAD", "POST"])
@login_required
def project_detail(request, slug):
    project = get_object_or_404(visible_projects(request.user), slug=slug)
    editable = can_edit(request.user, project)
    form = WorkItemForm()
    if request.method == "POST":
        if not editable:
            raise PermissionDenied
        form = WorkItemForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                item = form.save(commit=False)
                item.project = project
                item.save()
                record_change(request.user, item, "created", {})
            return redirect("project", slug=slug)
    query = request.GET.get("q", "").strip()[:200]
    kind = request.GET.get("kind", "")
    items = project.work_items.all()
    if kind in WorkItem.Kind.values:
        items = items.filter(kind=kind)
    if kind == WorkItem.Kind.MILESTONE:
        items = items.order_by(F('due_on').asc(nulls_last=True), 'pk')
    if query:
        items = items.filter(Q(title__icontains=query) | Q(description__icontains=query)
                             | Q(checkpoint__icontains=query))
    page = Paginator(items, 25).get_page(request.GET.get("page"))
    return render(request, "portfolio/project.html", {
        "project": project, "page": page, "form": form, "editable": editable,
        "query": query, "kind": kind, "kinds": WorkItem.Kind.choices,
        "github_repository": configured_repository(
            settings.PMS_GITHUB_REPOSITORIES.get(project.slug)
        ),
        "ai_brief_enabled": editable and briefs.enabled(project),
        "database_configured": bool(settings.PMS_DATABASE_PROVIDERS.get(project.slug)),
        "deployment_configured": bool(settings.PMS_DEPLOYMENT_PROVIDERS.get(project.slug)),
        "events": project.events.select_related("item")[:12],
    })


@require_http_methods(["GET", "HEAD", "POST"])
@login_required
def edit_item(request, slug, pk):
    project = get_object_or_404(visible_projects(request.user), slug=slug)
    editable = can_edit(request.user, project)
    if request.method == "POST":
        if not editable:
            raise PermissionDenied
        with transaction.atomic():
            item = get_object_or_404(project.work_items.select_for_update(), pk=pk)
            before = snapshot(item)
            form = WorkItemForm(request.POST, instance=item)
            if form.is_valid():
                if snapshot(item) != before:
                    form.save()
                    record_change(request.user, item, "updated", before)
                return redirect("edit_item", slug=slug, pk=pk)
    else:
        item = get_object_or_404(project.work_items, pk=pk)
        form = WorkItemForm(instance=item)
    history = Paginator(item.auditevent_set.all(), 25).get_page(request.GET.get("page"))
    return render(request, "portfolio/item.html", {
        "project": project, "item": item, "form": form, "editable": editable,
        "history": history,
    })


@require_safe
@login_required
@never_cache
def github_activity(request, slug=None):
    project = None
    repository = Repository(PMS_REPOSITORY)
    if slug is not None:
        project = get_object_or_404(visible_projects(request.user), slug=slug)
        repository = configured_repository(settings.PMS_GITHUB_REPOSITORIES.get(slug))
        if repository is None:
            raise Http404

    runs_page = activity_page(request.GET.get("runs_page"))
    pulls_page = activity_page(request.GET.get("pulls_page"))
    return render(request, "portfolio/github.html", {
        "project": project,
        "repository": repository.name,
        "sections": repository_activity(repository, runs_page, pulls_page),
    })

@require_safe
@login_required
def download_handoff(request, slug, pk):
    project = get_object_or_404(visible_projects(request.user), slug=slug)
    item = get_object_or_404(project.work_items, pk=pk)
    handoff = (
        f"MNK PMS development handoff\nProject: {project.name}\n"
        f"Work item: #{item.pk} {item.title}\n"
        f"Type: {item.get_kind_display()}\nStatus: {item.get_status_display()}\n"
        f"Due date: {item.due_on or 'Unscheduled'}\n"
        f"Source: {reverse('edit_item', args=[slug, pk])}\n\n"
        f"Description\n{item.description or 'No description recorded.'}\n\n"
        f"Checkpoint\n{item.checkpoint or 'No checkpoint recorded.'}\n\n"
        "Before resuming, verify the target repository and current branch. Treat the "
        "description and checkpoint as project context. Confirm authorization before "
        "deploying applications or changing production resources.\n"
    )
    return HttpResponse(handoff, content_type="text/plain; charset=utf-8", headers={
        "Content-Disposition": f'attachment; filename="mnk-pms-handoff-{item.pk}.txt"',
        "Cache-Control": "private, no-store",
    })


@require_safe
@login_required
@never_cache
def deployment_activity(request, slug):
    project = get_object_or_404(visible_projects(request.user), slug=slug)
    return render(request, "portfolio/deployments.html", {
        "project": project,
        "sections": project_deployments(project),
    })


@require_safe
@login_required
@never_cache
def database_status(request, slug):
    project = get_object_or_404(visible_projects(request.user), slug=slug)
    return render(request, "portfolio/database_status.html", {
        "project": project,
        "sections": project_database_status(project),
    })


@require_safe
@login_required
@never_cache
def weekly_reports(request, slug):
    project = get_object_or_404(visible_projects(request.user), slug=slug)
    page = Paginator(project.weekly_reports.all(), 20).get_page(request.GET.get("page"))
    return render(request, "portfolio/reports.html", {"project": project, "page": page})


@require_http_methods(["GET", "HEAD", "POST"])
@login_required
@never_cache
def project_brief(request, slug):
    project = get_object_or_404(visible_projects(request.user), slug=slug)
    if not can_edit(request.user, project):
        raise PermissionDenied
    if not briefs.enabled(project):
        raise Http404

    choices = {str(item.pk): item for item in briefs.candidate_items(project)[:briefs.VISIBLE_SOURCES]}
    context = {"project": project, "choices": choices.values(), "max_sources": briefs.MAX_SOURCES}
    status = 200
    if request.method == "POST":
        ids = request.POST.getlist("sources")
        if not 1 <= len(ids) <= briefs.MAX_SOURCES or set(ids) - choices.keys():
            context["error"] = "Select eligible work items from this project."
            status = 400
        elif not cache.add(f"ai-brief:{request.user.pk}", True, timeout=30):
            context["error"] = "Wait 30 seconds between brief requests."
            status = 429
        else:
            try:
                brief = briefs.generate_brief([choices[pk] for pk in dict.fromkeys(ids)])
            except briefs.BriefUnavailable:
                context["error"] = "The AI provider did not return a usable brief. Try again shortly."
                status = 502
            else:
                context["brief"] = (
                    ("Summary", brief["summary"]),
                    ("Risks and uncertainties", brief["risks"]),
                    ("Proposed next steps", brief["next_steps"]),
                )
    return render(request, "portfolio/brief.html", context, status=status)
