# Requirements register

Keep IDs stable. Update evidence and status in the PR that changes a requirement. Store private project notes, secrets, and provider identifiers in authorized systems.

| ID | Requirement | Current coverage and outstanding acceptance |
| --- | --- | --- |
| PMS-01 | Centralized multi-project dashboard | Initial portfolio and work counts. Seed POSP, FileWeave, Max, MNK Cloud, MNK OS and RailConnect. |
| PMS-02 | GitHub repositories and CI/CD | Paginated workflow runs and open pull requests for PMS and configured projects. Repository-scoped GitHub App authentication is implemented and covered by automated tests. Live verification against an authorized private installation remains pending. |
| PMS-03 | Codex-assisted development | Access-controlled work item handoff export for use in Codex. Session linking, automated resumption and approval records pending. |
| PMS-04 | Requirements, tasks, roadmaps and milestones | Typed records, status, due dates and filters in baseline. Milestone roadmap orders by due date. Dependencies pending. |
| PMS-05 | Persistent searchable memory | Project-scoped memory records with text search in baseline. Search performance and retention policy pending. |
| PMS-06 | Development history and resumable tasks | Checkpoints and work item change history in baseline. Integration timeline and execution resumption pending. |
| PMS-07 | Render and Vercel deployment monitoring | Opt-in, project-scoped Render and Vercel deployment views with freshness and provider failure handling. Live acceptance remains pending approved provider resources and credentials. |
| PMS-08 | Neon and Supabase database monitoring | Opt-in Neon compute state and Supabase database health from provider management APIs. Live acceptance, operational metrics and history pending. |
| PMS-09 | Bug tracking and security management | Typed bug and security work items in baseline. Confidential findings and triage workflows pending. |
| PMS-10 | Automated schedules and progress reports | Opt-in weekly snapshots with project-scoped history and an idempotent scheduler command. Hosted scheduler, delivery and operational retry verification pending. |
| PMS-11 | AI project manager | Opt-in, editor-only briefs and proposed next steps with source links restricted to selected project work. Live provider acceptance and approval workflows for actions pending. |
| PMS-12 | Infrastructure and API cost monitoring | Pending. Authorized provider usage, time periods, breakdowns and freshness. |
| PMS-13 | Responsive desktop and mobile | Project and report pages verified in browser at 390 px and 1280 px. Broader accessibility and browser coverage pending. |
| PMS-14 | Secure authentication, permissions and audit logs | Session login, project Viewer/Editor grants, CSRF and transactional work item history in baseline. Project-admin membership grants, role changes and revocations produce audit records. Identity hardening, account-wide lifecycle auditing and retention pending. |
| PMS-15 | Independent infrastructure and GitHub continuity | Dedicated PMS configuration, permanent GitHub documentation, WSGI launch instructions, liveness and database readiness checks. Hosted staging and recovery validation pending. |
