import re

from django.conf import settings

from .provider_http import fetch_json, provider_sections


def _neon(config, token):
    project_id = config["project_id"]
    endpoint_id = config["endpoint_id"]
    if not re.fullmatch(r"[A-Za-z0-9-]{1,100}", project_id):
        raise ValueError("Invalid Neon project ID.")
    if not re.fullmatch(r"ep-[A-Za-z0-9-]{1,100}", endpoint_id):
        raise ValueError("Invalid Neon endpoint ID.")
    response = fetch_json(
        f"https://console.neon.tech/api/v2/projects/{project_id}/endpoints/{endpoint_id}",
        token,
    )
    endpoint = response["endpoint"]
    if endpoint["id"] != endpoint_id:
        raise ValueError("Unexpected Neon endpoint.")
    return {
        "status": endpoint["current_state"],
        "pending": endpoint.get("pending_state"),
    }


def _supabase(config, token):
    ref = config["project_ref"]
    if not re.fullmatch(r"[a-z0-9]{1,64}", ref):
        raise ValueError("Invalid Supabase project reference.")
    response = fetch_json(f"https://api.supabase.com/v1/projects/{ref}/health?services=db", token)
    for service in response:
        if service["name"] == "db":
            return {"status": service["status"]}
    raise ValueError("Supabase returned no database status.")


def project_database_status(project):
    return provider_sections(
        "database-status", project.pk, settings.PMS_DATABASE_PROVIDERS.get(project.slug),
        (("Neon", _neon), ("Supabase", _supabase)),
    )
