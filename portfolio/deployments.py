import json
import os
import re
from datetime import UTC, datetime
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, build_opener

from django.conf import settings
from django.core.cache import cache
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from .provider_http import NoRedirect


def _fetch(url, token):
    request = Request(url, headers={
        "Accept": "application/json",
        "Authorization": f"Bearer {token}",
        "User-Agent": "MNK-PMS",
    })
    with build_opener(NoRedirect).open(request, timeout=4) as response:
        return json.load(response)


def _render(config, token):
    service_id = config["service_id"]
    if not re.fullmatch(r"(?:srv|crn|wrk)-[A-Za-z0-9]{1,80}", service_id):
        raise ValueError("Invalid Render service ID.")
    items = _fetch(f"https://api.render.com/v1/services/{service_id}/deploys?limit=5", token)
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
    data = _fetch(f"https://api.vercel.com/v7/deployments?{urlencode(filters)}", token)
    return [{
        "id": item["uid"],
        "status": item.get("readyState") or item.get("state") or "Unknown",
        "created_at": datetime.fromtimestamp(item["created"] / 1000, UTC),
        "environment": item.get("target"),
    } for item in data["deployments"][:5] if item.get("projectId") == project_id]


def project_deployments(project):
    config = settings.PMS_DEPLOYMENT_PROVIDERS.get(project.slug, {})
    if not isinstance(config, dict):
        return []
    sections = []
    for label, fetch in (("Render", _render), ("Vercel", _vercel)):
        provider = label.lower()
        if provider not in config:
            continue
        key = f"deployments:{project.pk}:{provider}"
        latest = cache.get(key)
        if latest is None:
            values = config[provider]
            try:
                token_name = values["token_env"]
                if not re.fullmatch(rf"PMS_{label.upper()}_TOKEN_[A-Z0-9_]+", token_name):
                    raise ValueError("Invalid provider secret reference.")
                rows = fetch(values, os.environ[token_name])
                latest = {"rows": rows, "checked_at": timezone.now()}
            except (URLError, OSError, ValueError, TypeError, KeyError, OverflowError):
                latest = {"unavailable": True}
                cache.set(key, latest, 30)
            else:
                cache.set(key, latest, 120)
        sections.append({"name": label, **latest})
    return sections
