# Development roadmap

1. Establish the authenticated portfolio, project data model, initial project inventory, audit history, and repeatable verification.
2. Add read-only GitHub integration with least-privilege authorization, pagination, freshness and error visibility. Extend work items with milestone planning and Codex handoffs.
3. Add authorized Render, Vercel, Neon and Supabase monitoring and provider usage ingestion. Verify each provider against an authorized account or isolated test resource.
4. Add durable progress reports and schedules, followed by an AI project manager with project-scoped retrieval, source links, and approvals for side effects.
5. Complete release verification on dedicated PMS infrastructure. Verify PostgreSQL migrations and backups, restore, TLS, rate limiting and identity controls, access revocation, audit retention, mobile accessibility, and operational health. Run smoke tests on staging before approving production.

Preserve requirement IDs and update the progress log with evidence, blockers and resumption points. Read-only integration authorization is scoped per project. Production writes or application deployments for any managed project require its own authorization.
