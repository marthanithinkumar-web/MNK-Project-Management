import re
from datetime import UTC, datetime
from urllib.parse import urlencode

from django.conf import settings
from django.utils.dateparse import parse_datetime

from .provider_http import fetch_json, provider_sections


def _render(config, token):
    service_id = config["service_id"]
    if not re.fullmatch(r"(?:srv|crn|wrk)-[A-Za-z0-9]{1,80}", service_id):
        raise ValueError("Invalid Render service ID.")
    items = fetch_json(f"https://api.render.com/v1/services/{service_id}/deploys?limit=5", token)
    return [{
        "id": deploy["id"],
        "status": deploy.get("status") or "Unknown",
        "created_at": parse_datetime(deploy["createdAt"]) if deploy.get("createdAt") else None,
    } for deploy in (item["deploy"] for item in items[:5])]


def _vercel(config, token):
    project_id = config["project_id"]
    if not re.fullmatch(r"prj_[A-Za-z0-9]{1,80}", project_id):
        raise ValueError("Invalid Vercel project ID.")
    filters = {"projectId": project_id, "limit": 5}
    if team_id := config.get("team_id"):
        if not re.fullmatch(r"team_[A-Za-z0-9]{1,80}", team_id):
            raise ValueError("Invalid Vercel team ID.")
        filters["teamId"] = team_id
    data = fetch_json(f"https://api.vercel.com/v7/deployments?{urlencode(filters)}", token)
    return [{
        "id": item["uid"],
        "status": item.get("readyState") or item.get("state") or "Unknown",
        "created_at": datetime.fromtimestamp(item["created"] / 1000, UTC),
        "environment": item.get("target"),
    } for item in data["deployments"][:5] if item.get("projectId") == project_id]


def project_deployments(project):
    return provider_sections(
        "deployments", project.pk, settings.PMS_DEPLOYMENT_PROVIDERS.get(project.slug),
        (("Render", _render), ("Vercel", _vercel)),
    )
