# Progress and resumption log

## 3 December 2026

- Started from an empty local workspace and GitHub repository.
- Added the Django portfolio baseline, project access grants, work item forms, text search, checkpoints and change history. Database migrations seed the six initial projects.
- Added verification for authentication boundaries, access grants, project isolation, CSRF, audit and rollback, search and dashboard counts.
- CI is configured for SQLite and PostgreSQL. Use the GitHub Actions results on the exact commit as CI evidence.
- Resume with private GitHub App integration and staging verification. Provider connections, AI, automated reporting and production deployment are tracked in the requirements register.
- Added read-only GitHub activity for MNK PMS and optional authorized public project mappings. Added a due-date ordered milestone view and regression tests for connector output, caching, provider failure and access boundaries.
- Added a downloadable work item handoff with the saved checkpoint, source path and scope reminders for manual use in Codex.

### GitHub activity increment

- Added independent pagination, bounded page numbers and cache isolation between public and App-backed activity.
- Added opt-in GitHub App authentication with a short-lived token confined to one repository. Automated tests verify signed JWTs and token scope. Live private verification requires an approved installation.

### Deployment monitoring increment

- Added project-scoped deployment views for Render and Vercel with explicit resource mappings, separate provider secret references, short-lived caching, and independent failure messages.
- Automated tests exercise resource filtering, the access boundary, caching, status rendering and provider failures. Live testing requires approved test resources and read credentials. No managed application or database was changed.

### Database status increment

- Added Neon compute state and Supabase database health via read-only management APIs, with project permissions, cached results and provider failure messages.
- Covered authorization, provider filtering, caching and failure handling with automated tests. Live acceptance and operational metrics remain open.

### Weekly reporting increment

- Added opt-in PostgreSQL/SQLite report storage, a repeatable scheduler command, and project-scoped report history.
- Verified opt-in, repeat runs, project isolation, overdue counts, UTC week boundaries and previous-week activity. Hosted scheduling and delivery remain pending.

### AI project briefs increment

- Added opt-in, editor-only advisory drafts from selected work metadata, with application-validated source links and no automatic writes.
- Automated tests cover project boundaries, CSRF, excluded source types, minimal provider payload, output validation and repeated requests. Live acceptance requires a dedicated API project and an approved model.
- The previous release passed an authenticated browser smoke check for project and report pages at 390 px and 1280 px.

## 4 December 2026

### Staging readiness increment

- Added separate liveness and database readiness paths, a supported WSGI server, and a dedicated staging procedure.
- Verified both probes through Waitress against the isolated checkout database. Production settings passed Django deployment checks with the optional HSTS directives explicitly enabled for the check. Hosted staging still requires dedicated infrastructure and domain policy.

### Project access audit increment

- Project administration now records membership grants, role changes and revocations in the transaction that updates access. Superusers can review the records through a read-only admin view.
- Tests cover the normal admin save flow, unchanged grants, rollback on audit failure and protection from deletion in the admin. Account-wide lifecycle auditing remains open.
