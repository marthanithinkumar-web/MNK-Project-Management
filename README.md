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

The portfolio links to recent workflow runs and open pull requests for MNK PMS.
An operator can map approved public repositories to project slugs via
`PMS_GITHUB_REPOSITORIES`, a JSON object such as `{"posp":"owner/repository"}`.
Project activity requires project membership or superuser access. Results are
limited to ten per section. Requests use GitHub's unauthenticated public API
and share a short per-process cache.

## Resume a work item in Codex

Save the current checkpoint and download the handoff from the work item.
Use the file as project context in an authorized Codex session. The export
contains the saved description and checkpoint, so share it within the same
access scope as the work item.
