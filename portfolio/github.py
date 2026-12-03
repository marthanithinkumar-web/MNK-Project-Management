import json
import re
from urllib.error import URLError
from urllib.request import Request, urlopen

from django.core.cache import cache
from django.utils import timezone


REPOSITORY = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}")
PMS_REPOSITORY = "marthanithinkumar-web/MNK-Project-Management"


def valid_repository(name):
    return (isinstance(name, str) and REPOSITORY.fullmatch(name)
            and name.split("/")[1] not in {".", ".."})


def _read(path):
    request = Request(f"https://api.github.com/repos/{path}", headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "MNK-PMS",
        "X-GitHub-Api-Version": "2026-03-10",
    })
    with urlopen(request, timeout=4) as response:
        return json.load(response)


def _pulls(repository):
    data = _read(f"{repository}/pulls?state=open&sort=updated&direction=desc&per_page=10")
    return [{
        "title": row["title"],
        "url": f"https://github.com/{repository}/pull/{int(row['number'])}",
        "detail": "Draft" if row["draft"] else "Open",
    } for row in data]


def _runs(repository):
    data = _read(f"{repository}/actions/runs?per_page=10")
    return [{
        "title": row["name"],
        "url": f"https://github.com/{repository}/actions/runs/{int(row['id'])}",
        "detail": f"{row['head_branch'] or 'Unknown branch'} · {row['conclusion'] or row['status']}",
    } for row in data["workflow_runs"]]


def repository_activity(repository):
    if not valid_repository(repository):
        raise ValueError("Expected a GitHub owner/repository name.")
    sections = []
    for name, fetch in (("Recent workflow runs", _runs), ("Open pull requests", _pulls)):
        key = f"github:{fetch.__name__}:{repository.lower()}"
        latest = cache.get(key)
        if latest is None:
            try:
                latest = {"rows": fetch(repository), "checked_at": timezone.now()}
            except (URLError, OSError, ValueError, TypeError, KeyError):
                # Briefly hold failures so repeated requests do not hammer the API.
                latest = {"rows": [], "unavailable": True}
                cache.set(key, latest, 30)
            else:
                cache.set(key, latest, 120)
        sections.append({"name": name, **latest})
    return sections
