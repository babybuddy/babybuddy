# 005 — Technical Plan

## Architecture

`frontend/`: Nuxt 4, Tailwind 4 and shadcn-vue, with selected components from the
MIT template and preserved attribution. Nuxt forwards API/media requests exclusively
to local Django. No direct browser access to the VM. Use Node 24 and npm, invoked through uv.

Ninja API in `api_v2/`: sessions/CSRF and a read-only child/activity projection.
Queries and authorization live in a service separate from the handler. English
strings are translated by Django and delivered to Nuxt; pt-BR appears only in catalogs.

`babybuddy/settings/sandbox.py`: explicit local SQLite and media, in-memory cache,
local email and webhooks without imported destinations. Do not reuse S3 settings,
proxy authentication or production credentials. Listen on loopback only.

Import: JSON snapshot and files downloaded from the authorized source via GET,
without following authenticated redirects to other hosts. Immutable export before
writing; atomic ORM reconstruction in an empty database, preserving IDs,
relationships, tags and dates. Independent local user; do not copy accounts/tokens.

## Validation

Import and transport unit tests with mocked network/filesystem/persistence,
API tests with lightweight requests/clients, queries with mocked ORM. Also measure
new settings and commands. Separate integration tests for restoration, transactions,
login/CSRF and permissions. Frontend: Vitest/Vue Test Utils, mocks only at HTTP/Nuxt
boundaries, coverage of all application files and components included in the build.
Nuxt build and visual browser verification after local data is available.

Do not migrate all legacy tooling or implement features 002/003/004 in this delivery.
