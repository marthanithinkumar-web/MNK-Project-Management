# Dedicated MNK PMS staging

Use a dedicated PostgreSQL database and credentials belonging to MNK PMS.
Use isolated staging data and a release commit that passed CI. Keep provider
and AI integrations disabled until their acceptance tests have approved
resources and credentials.

## Build and release

1. Set `PMS_SECRET_KEY`, `PMS_ALLOWED_HOSTS`, and the documented `PMS_DB_*`
   settings. Leave `PMS_DEBUG` unset. Keep the web process behind a TLS
   reverse proxy and restrict direct network access to it.
2. Install dependencies with `python -m pip install -r requirements.txt`.
   Run `python manage.py check --deploy --fail-level WARNING` with staging
   settings. Enable `PMS_HSTS_INCLUDE_SUBDOMAINS=1` and
   `PMS_HSTS_PRELOAD=1` only when the domain policy covers all subdomains and
   permits preloading. Enabling the response directive does not submit the
   domain for browser preloading. Document intentionally unused optional
   directives in the release record.
3. Take a backup of the dedicated database where applicable. Run
   `python manage.py migrate --noinput` as a release step before serving the
   new build. Run `python manage.py collectstatic --noinput` during build.
4. Start the WSGI app with
   `waitress-serve --listen=127.0.0.1:8080 --url-scheme=https pms.wsgi:application`
   for a same-host proxy that only forwards TLS requests. For a platform
   with a separate TLS proxy, bind to its private ingress and configure
   trusted proxy handling so incoming forwarding headers are stripped and
   replaced. Leave the worker inaccessible directly from the public Internet.

## Staging acceptance

- Check HTTPS and cookie settings through the public TLS endpoint. Confirm the
  HTTP redirect occurs at the TLS proxy before traffic reaches the worker.
- Check `/health/live/` for process liveness and `/health/ready/` for database
  reachability. Readiness does not verify that release migrations ran.
- Create staging accounts and verify sign-in, sign-out, access revocation,
  cross-project isolation, item history, static assets and the reporting command.
- Verify ingress protections for sign-in and confirm backups can be restored
  to a separate staging database. Review outstanding requirements before
  promoting the release.
