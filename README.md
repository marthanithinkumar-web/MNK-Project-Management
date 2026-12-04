# MNK Project Management System

MNK PMS is MNK Technologies’ independent development portfolio. This initial release includes an authenticated dashboard, project access grants, work items, searchable project memory, and work item history.

## Run locally

Use Python 3.13. From PowerShell in the repository root:

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
$env:PMS_DEBUG = '1'
.venv/Scripts/python manage.py migrate
.venv/Scripts/python manage.py createsuperuser
.venv/Scripts/python manage.py runserver
```

Open http://127.0.0.1:8000/ and sign in. The migration creates POSP, FileWeave, Max, MNK Cloud, MNK OS and RailConnect. In Administration, create users and grant Viewer or Editor access from each project's membership section. Superusers have portfolio-wide access.

Run `python manage.py test` with development settings active. SQLite is the local default. PostgreSQL support uses the dedicated PMS database specified by `PMS_DB_NAME`, `PMS_DB_USER`, `PMS_DB_PASSWORD`, `PMS_DB_HOST`, `PMS_DB_PORT`, and `PMS_DB_SSLMODE`. Leave `PMS_DEBUG` unset in production and supply `PMS_SECRET_KEY` and `PMS_ALLOWED_HOSTS`. Configure trusted proxy headers only when the hosting proxy strips and replaces the header.

This baseline is for development and verification. See the deployment acceptance criteria in the roadmap before publishing an instance.

- [Requirements register](docs/requirements.md)
- [Development roadmap](docs/roadmap.md)
- [Progress and resumption log](docs/progress.md)

## GitHub monitoring

The portfolio links to workflow runs and open pull requests for MNK PMS.
Each list has independent pagination and displays the last successful fetch time.
Public repositories use the unauthenticated GitHub API.

Set `PMS_GITHUB_REPOSITORIES` to a JSON object keyed by project slug. Preserve
existing public mappings such as `{"posp":"owner/repository"}`. For an approved
GitHub App installation, use a mapping such as
`{"posp":{"name":"owner/repository","installation_id":123,"repository_id":456}}`
with the numeric installation and repository IDs.

Configure the App with read access to Actions, Pull requests, and Metadata and
install it only on authorized repositories. Store the client ID and PEM-encoded
private key in the instance secrets as `PMS_GITHUB_APP_CLIENT_ID` and
`PMS_GITHUB_APP_PRIVATE_KEY`. Keep the original PEM line breaks. The service
requests a short-lived token restricted to the configured repository and read
permissions. Project activity requires membership or superuser access. Rotate
the key and restart the service to clear cached activity when revoking an
installation. The App authentication path requires a live acceptance check with
an authorized installation before enabling it in production.

## Resume a work item in Codex

Save the current checkpoint and download the handoff from the work item.
Use the file as project context in an authorized Codex session. The export
contains the saved description and checkpoint, so share it within the same
access scope as the work item.

## Deployment monitoring

Set `PMS_DEPLOYMENT_PROVIDERS` to a JSON object keyed by project slug. Each
provider entry identifies an approved resource and names the secret environment
variable that contains its token. For example:

```json
{
  "posp": {
    "render": {"service_id": "srv-example", "token_env": "PMS_RENDER_TOKEN_POSP"},
    "vercel": {
      "project_id": "prj_example",
      "team_id": "team_example",
      "token_env": "PMS_VERCEL_TOKEN_POSP"
    }
  }
}
```

Use dedicated credentials with the narrowest available deployment read access.
Omit `team_id` for personal Vercel projects. Project members can view up to five
deployments per configured provider. The application calls the list endpoints and
caches their results briefly. Verify each connection against an authorized test
resource before enabling it for a managed project.

## Database monitoring

Set `PMS_DATABASE_PROVIDERS` to a JSON object keyed by project slug.

```json
{
  "posp": {
    "neon": {
      "project_id": "example-project",
      "endpoint_id": "ep-example",
      "token_env": "PMS_NEON_TOKEN_POSP"
    },
    "supabase": {
      "project_ref": "exampleproject",
      "token_env": "PMS_SUPABASE_TOKEN_POSP"
    }
  }
}
```

Use management credentials with the narrowest resource and read scopes.
The Neon card shows the configured compute state. The Supabase card shows the
Management API health status for the database service. These views use HTTPS
management requests. Verify each with an approved test resource before enabling
it for a managed project.

## Weekly progress reports

Enable **Weekly reports** for each project in Administration. Run
`python manage.py generate_weekly_reports` with the same settings as the PMS
web service. Schedule that command daily in the hosting scheduler. It writes at
most one report per project for the current Monday-based UTC week. If a project
write fails, the command continues with other projects and exits with an error.
Retries within the week preserve reports already created.

Project members can read stored reports from the project page. Each report
records work counts at generation and audit activity during the previous UTC
week. The command does not backfill missed weeks or send external messages.

## AI project briefs

To enable briefs for approved projects, set `PMS_AI_PROJECTS` to a comma-separated
list of project slugs. Set `PMS_OPENAI_MODEL` to an approved model that supports
Structured Outputs on the Responses API, and keep `PMS_OPENAI_API_KEY` in instance
secrets. Leave the feature off until provider acceptance and project data-sharing
approval are complete.

Editors select up to 12 recent work items. Titles, record IDs, types, status and
due dates are sent to OpenAI. Security items, memory notes, descriptions and
checkpoints are excluded. Drafts cite selected records and are shown for review
without writing to those records. Requests use a short cooldown per editor, per
process. For multiworker deployments, configure a shared cache and an API
project budget or usage controls.

See [Dedicated MNK PMS staging](docs/staging.md) for the release and health-check procedure.
