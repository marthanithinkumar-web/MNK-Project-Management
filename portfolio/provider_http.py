import json
import os
import re
from urllib.error import URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from django.core.cache import cache
from django.utils import timezone


class NoRedirect(HTTPRedirectHandler):
    """Reject redirects so bearer credentials stay on the original host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch_json(url, token):
    if not token:
        raise ValueError("Provider token is empty.")
    request = Request(url, headers={
        "Accept": "application/json",
        "Authorization": f"Bearer {token}",
        "User-Agent": "MNK-PMS",
    })
    with build_opener(NoRedirect).open(request, timeout=4) as response:
        return json.load(response)


def provider_sections(namespace, project_id, config, providers):
    if not isinstance(config, dict):
        return []
    sections = []
    for label, fetch in providers:
        provider = label.lower()
        if provider not in config:
            continue
        key = f"{namespace}:{project_id}:{provider}"
        latest = cache.get(key)
        if latest is None:
            values = config[provider]
            try:
                token_name = values["token_env"]
                if not re.fullmatch(rf"PMS_{label.upper()}_TOKEN_[A-Z0-9_]+", token_name):
                    raise ValueError("Invalid provider secret reference.")
                data = fetch(values, os.environ[token_name])
                latest = {"data": data, "checked_at": timezone.now()}
            except (URLError, OSError, ValueError, TypeError, KeyError, OverflowError):
                latest = {"unavailable": True}
                cache.set(key, latest, 30)
            else:
                cache.set(key, latest, 120)
        sections.append({"name": label, **latest})
    return sections
