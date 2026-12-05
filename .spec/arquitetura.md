# Current Architecture

## Organization

The application is organized as a Django project with local apps, ORM persistence,
server-rendered pages, the existing Django REST Framework API and the new Django
Ninja API.

| Path                        | Responsibility                                                                     |
| --------------------------- | ---------------------------------------------------------------------------------- |
| [babybuddy/](../babybuddy/) | Configuration, main routes, accounts, preferences, middleware and shared interface |
| [core/](../core/)           | Domain models, forms, activities, measurements and timeline                        |
| [dashboard/](../dashboard/) | Tracking dashboard                                                                 |
| [reports/](../reports/)     | Reports and charts                                                                 |
| [api/](../api/)             | API routes, serializers, authentication and permissions                            |
| [api_v2/](../api_v2/)       | New Django Ninja API, schemas and routers under `/api/v2/`                         |
| [frontend/](../frontend/)   | Nuxt 4, Tailwind 4 and shadcn-vue dashboard; local SPA with a Django proxy         |
| [webhooks/](../webhooks/)   | Endpoints, events and notification delivery                                        |
| [locale/](../locale/)       | Translations                                                                       |
| [docs/](../docs/)           | Documentation published with MkDocs                                                |
| [static/](../static/)       | Static files collected for distribution                                            |

## Declared technologies

- Python and Django; `Pipfile` declares `django = "~=5.0"`.
- Django REST Framework for the existing API; Django Ninja for new endpoints.
- Django templates, Bootstrap, jQuery and Sass in the interface.
- Plotly for charts and Gulp for asset builds and development tasks.
- The checkout still contains Pipenv configuration for Python dependencies and
  npm for the frontend. The adopted convention is to use `uv`; the technical
  migration of the legacy workflow remains pending, per [AGENTS.md](../AGENTS.md).
- Gunicorn and WhiteNoise are available in the runtime configuration.

These versions are those declared in this checkout, not confirmation of the
installed environment. Sources: [Pipfile](../Pipfile), [requirements.txt](../requirements.txt),
[package.json](../package.json) and [Gulp](../gulpfile.js).

## Persistence and configuration

In [settings/base.py](../babybuddy/settings/base.py), the database uses
`DATABASE_URL` when supplied; otherwise it uses the `DB_*` variables. Without
these settings, it defaults to SQLite at `data/db.sqlite3`. Schema changes are
versioned in each app's migrations.

The default cache uses the database. Uploads use the filesystem by default,
with optional S3-compatible storage configuration. These options do not indicate
which infrastructure is active in this installation.

Environment settings live in [babybuddy/settings/](../babybuddy/settings/).
There are also site settings in [site_settings.py](../babybuddy/site_settings.py)
and per-user preferences in [models.py](../babybuddy/models.py).

The [sandbox](../babybuddy/settings/sandbox.py) environment fixes SQLite and
media under `data/local-sandbox/`, uses in-memory cache/email and runs on loopback.
The [local_snapshot](../babybuddy/local_snapshot.py) import restores an API export
only into an empty database, with hash validation and a transaction. The frontend
uses the authorized [read_model](../dashboard/read_model.py) projection through
Ninja handlers; Django forms remain responsible for record changes.

The [k3s test environment](../deploy/k3s/README.md) runs this copy on Jatobá:
precompiled Nuxt/Nginx and Gunicorn in one pod, an SQLite/media PVC, one replica
and Recreate. Access uses a loopback port-forward; no public route was created.
The [k3s_test](../babybuddy/settings/k3s_test.py) configuration maintains isolation,
disables DEBUG and requires its own key. Builds also run on the server.

## Core data

`Child` is the reference for routine records and measurements. `Timer` belongs
to a user and may exist without an associated child. `Tag` and `Tagged` organize
tags. `WeightPercentile` and `HeightPercentile` represent percentile data.

`AppData` stores JSON values identified by child, application and key. This data
is available through the API and administration, outside the notes timeline.
See [core/models.py](../core/models.py) for fields, relationships, constraints
and deletion rules; this summary does not replace the schema.

## External contracts

- Existing API under `/api/`, registered in [api/urls.py](../api/urls.py).
- Ninja API under `/api/v2/`, composed in [api_v2/api.py](../api_v2/api.py), with
  the `api-v2` namespace, documentation at `/api/v2/docs` and schema at
  `/api/v2/openapi.json`. The public `/api/v2/health/` endpoint returns only
  `{"status": "ok"}`.
- Session authentication is the default in the Ninja API; authorization must
  be defined per feature. Token authentication from the existing API was not migrated.
- In the existing API, session or token authentication and model permissions are
  configured in [settings/base.py](../babybuddy/settings/base.py) and
  [api/permissions.py](../api/permissions.py).
- Contract references in [docs/api.md](../docs/api.md) and
  [openapi-schema.yml](../openapi-schema.yml).
- Webhooks are queued by creation, update and deletion signals. Delivery runs
  through the `deliver_webhooks` command, separately from web requests.
  Source: [signals](../webhooks/signals.py) and [guide](../docs/configuration/webhooks.md).

Model changes can affect forms, API, imports, charts and webhooks at the same
time. Each improvement must identify which of these paths it affects.

## Activity Timelines (007)

The Ninja API for complete periods uses `dashboard.activity_charts` for an
authorized projection of existing sources. The frontend separates pure
calculations in `lib/activityCharts.ts`, HTTP access in the composable and
presentation in `components/charts/`. The four charts share components,
metadata, theme and icons. This composition guides the next screens in the
Nuxt migration. No schema or persistence changes. See
[Activity Timelines](features/007-activity-timelines/spec.md).

## Audit Trail (044)

O app `audit` mantém eventos com identidades históricas sem cascata. Comparação
pura de snapshots, contexto de execução, adapter ORM, sinais e consultas têm
responsabilidades separadas. A captura usa uma lista explícita de campos e
adapters para atualizações condicionais. A consulta administrativa fica em
`/api/v2/audit/` e na tela Nuxt `#/audit`. Contratos, limites e evidências:
[Audit Trail](features/044-audit-trail/spec.md).
