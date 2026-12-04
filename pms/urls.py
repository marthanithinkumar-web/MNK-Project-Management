from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path

from portfolio import views

from . import health

urlpatterns = [
    path("health/live/", health.live, name="health_live"),
    path("health/ready/", health.ready, name="health_ready"),
    path("", views.dashboard, name="dashboard"),
    path("github/", views.github_activity, name="github"),
    path("projects/<slug:slug>/github/", views.github_activity, name="project_github"),
    path("projects/<slug:slug>/database-status/", views.database_status, name="database_status"),
    path("projects/<slug:slug>/deployments/", views.deployment_activity, name="deployments"),
    path("projects/<slug:slug>/ai-brief/", views.project_brief, name="project_brief"),
    path("projects/<slug:slug>/reports/", views.weekly_reports, name="weekly_reports"),
    path("projects/<slug:slug>/", views.project_detail, name="project"),
    path("projects/<slug:slug>/work/<int:pk>/", views.edit_item, name="edit_item"),
    path("projects/<slug:slug>/work/<int:pk>/handoff/", views.download_handoff,
         name="download_handoff"),
    path("accounts/login/", auth_views.LoginView.as_view(), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("admin/", admin.site.urls),
]
