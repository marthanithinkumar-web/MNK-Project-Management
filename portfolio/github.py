import json
import re
from dataclasses import dataclass
from time import time
from urllib.error import URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

import jwt
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone


REPOSITORY = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}")
PMS_REPOSITORY = "marthanithinkumar-web/MNK-Project-Management"
MAX_PAGE = 100


@dataclass(frozen=True)
class Repository:
    name: str
    installation_id: int | None = None
    repository_id: int | None = None


def valid_repository(name):
    return (isinstance(name, str) and REPOSITORY.fullmatch(name)
            and name.split("/")[1] not in {".", ".."})


def configured_repository(mapping):
    if valid_repository(mapping):
        return Repository(mapping)
    if isinstance(mapping, dict) and valid_repository(mapping.get("name")):
        installation_id = mapping.get("installation_id")
        repository_id = mapping.get("repository_id")
        if all(type(value) is int and value > 0 for value in (installation_id, repository_id)):
            return Repository(mapping["name"], installation_id, repository_id)
    return None


def activity_page(value):
    if value and re.fullmatch(r"[0-9]{1,3}", value):
        return min(MAX_PAGE, max(1, int(value)))
    return 1


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _request(path, *, token=None, payload=None):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "MNK-PMS",
        "X-GitHub-Api-Version": "2026-03-10",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = None
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = Request(f"https://api.github.com/{path}", data=body, headers=headers)
    with build_opener(NoRedirect).open(request, timeout=4) as response:
        return json.load(response), response.headers.get("Link", "")


def _installation_token(repository):
    client_id = settings.PMS_GITHUB_APP_CLIENT_ID
    private_key = settings.PMS_GITHUB_APP_PRIVATE_KEY
    if not client_id or not private_key:
        raise ValueError("GitHub App credentials are missing.")
    now = int(time())
    signed = jwt.encode({"iss": client_id, "iat": now - 60, "exp": now + 540},
                        private_key, algorithm="RS256")
    data, _ = _request(
        f"app/installations/{repository.installation_id}/access_tokens",
        token=signed,
        payload={
            "repository_ids": [repository.repository_id],
            "permissions": {"actions": "read", "pull_requests": "read"},
        },
    )
    token = data["token"]
    if not isinstance(token, str) or not token:
        raise ValueError("GitHub did not issue an installation token.")
    return token


def _pulls(repository, page, token):
    data, links = _request(
        f"repos/{repository}/pulls?state=open&sort=updated&direction=desc&per_page=10&page={page}",
        token=token,
    )
    return [{
        "title": row["title"],
        "url": f"https://github.com/{repository}/pull/{int(row['number'])}",
        "detail": "Draft" if row["draft"] else "Open",
    } for row in data], links


def _runs(repository, page, token):
    data, links = _request(
        f"repos/{repository}/actions/runs?per_page=10&page={page}", token=token,
    )
    return [{
        "title": row["name"],
        "url": f"https://github.com/{repository}/actions/runs/{int(row['id'])}",
        "detail": f"{row['head_branch'] or 'Unknown branch'} · {row['conclusion'] or row['status']}",
    } for row in data["workflow_runs"]], links


def repository_activity(repository, runs_page=1, pulls_page=1):
    if not valid_repository(repository.name):
        raise ValueError("Expected a GitHub owner/repository name.")
    sections = []
    token = None
    token_failed = False
    for name, key_name, fetch, page in (
        ("Recent workflow runs", "runs_page", _runs, runs_page),
        ("Open pull requests", "pulls_page", _pulls, pulls_page),
    ):
        key = (f"github:{key_name}:{page}:{repository.name.lower()}:"
               f"{repository.installation_id}:{repository.repository_id}")
        latest = cache.get(key)
        if latest is None:
            try:
                if repository.installation_id is not None and token is None:
                    if token_failed:
                        raise ValueError("GitHub App authentication failed.")
                    token_failed = True
                    token = _installation_token(repository)
                rows, links = fetch(repository.name, page, token)
                latest = {
                    "rows": rows,
                    "checked_at": timezone.now(),
                    "next_page": page + 1 if 'rel="next"' in links and page < MAX_PAGE else None,
                }
            except (URLError, OSError, jwt.PyJWTError, ValueError, TypeError, KeyError):
                latest = {"rows": [], "unavailable": True}
                cache.set(key, latest, 30)
            else:
                cache.set(key, latest, 120)
        sections.append({"name": name, "key": key_name, "page": page, **latest})
    return sections
