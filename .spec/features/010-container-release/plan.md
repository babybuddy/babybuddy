# Container Release — Plan

## Final architecture — 1.0.3

Final image `gcr.io/distroless/python3-debian13`, pinned by digest. Build
separated from runtime: `uv sync --frozen --no-dev` uses pyproject.toml/uv.lock and creates the virtualenv with Debian 13 Python and compiles
psycopg2 against libpq. A clean Debian stage resolves and downloads libpq5 and its
dependencies through APT; it extracts the packages and transfers only their libraries
to the runtime. There is no ldd discovery, whole-system copying or build tooling
in the final image. Node builds the frontend in its own stage.

The Python entrypoint preserves /config/.secretkey, prepares PUID/PGID permissions
(default 911), drops root and runs migrations/cache/collectstatic. Failures prevent
services from starting. A Python manager runs Gunicorn and the timer worker,
propagates shutdown and exits if a service fails. No shell,
runuser, Nginx or Supervisor calls. Separate modules for environment, processes,
WSGI and media; business rules and API contracts remain in the existing apps.

Application in /app/www/public; existing SQLite in /config/data/db.sqlite3,
media in /config/media and static files in /config/static. PostgreSQL configured through
DATABASE_URL or DB_* is preserved; no automatic conversion or creation of an empty
SQLite database when the old database is missing. WhiteNoise serves the frontend and static files;
Django streams media with resolved-path validation. HTTP on port 8000.

Compatibility based on the LinuxServer implementation, revision
adab7a49346d44dc7c25536923e33cdc2004264f, without inheriting its image. Persistent Nginx
files are retained but unused. TLS remains at the external proxy.

## Validation and publication

Unit tests mock subprocesses, filesystem, environment, signals and HTTP responses;
coverage measured separately per module, minimum 95%. Integration with isolated PostgreSQL
and a copy of the old SQLite volume; compare records, key, media and password
hashes. Inspect the absence of runtime tools, HTTP/frontend/API/media,
permissions and shutdown/restart. Tests do not modify the original database.

Publish through a Git tag using Actions/a temporary GITHUB_TOKEN. Verify the actual
workflow result and GHCR manifest. Do not automatically deploy to production.
