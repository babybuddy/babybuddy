# Container Release

- Status: completed; image 1.0.3 published and manifest verified on GHCR.
- Created on: 2026-11-29.

Image `ghcr.io/jairomr/babybuddy:1.0.3` with compiled Nuxt frontend, Django and
timer worker. Distroless runtime, without uv, Node, shell, package manager,
Nginx, Supervisor or compiler. uv is a build tool: pyproject.toml and uv.lock
are the dependency source, installed with uv sync --frozen.

Preserve /config, /app/www/public, the persistent key, media and existing database,
whether SQLite or PostgreSQL. Do not automatically convert or replace the database.
Run migrations at startup, before services, without root after preparing
permissions. Compile the psycopg2 driver against system libpq.
LinuxServer is a compatibility reference, without inheriting its image.

Validated acceptance: unit tests, 100% coverage in the five runtime modules,
image with cloned old SQLite and isolated PostgreSQL, persistence and restart,
HTTP/frontend/API/media, Git/tag push and GHCR publication. Production was not changed.
Previous version history and validation commands are in tasks.md.
