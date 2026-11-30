# 005 — Tasks

- [x] Inspect the checkout, instructions and requested template.
- [x] Record scope and technical plan.
- [x] Implement local settings and protected import.
- [x] Save the current VM snapshot and restore it into SQLite, checking data/media.
- [x] Implement the authorized Ninja session and dashboard API.
- [x] Implement the Nuxt/shadcn frontend connected to the local backend.
- [x] Test Python and frontend with 95% unit coverage in each scope.
- [x] Run integrations, regressions, type checking and build.
- [x] Check the interface in a browser and document commands and results.

## Evidence

Checks performed on 29/11/2026, with Python dependencies through uv and Node 24
obtained through npm exec, without changing the system Python/Node.

| Check                        | Result                                                                                                                                                        |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| VM copy, GET only            | 88 records: 1 child, 49 feedings, 16 changes, 4 sleeps, 3 weights, 1 height, 1 tummy time, 13 tags; photo validated by SHA-256                                |
| Local comparison             | Equivalent serialized values, relationships, tags, durations and dates; tag `last_used` restored after linking activities                                     |
| Python unit tests            | 22 passed; 100% line coverage, 239/239, in every measured file                                                                                                |
| API/integration + unit tests | 31 tests passed; after the tag-date adjustment, the 3 integration tests were rerun and passed                                                                 |
| Django regressions           | 578 tests passed in 124.444 s; includes the importer's 7 new unit tests                                                                                       |
| Frontend unit tests          | 16 passed; 99.61% line coverage, 259/260; lowest file: CareDashboard.vue, 99.46%; other executable files: 100%                                                |
| Frontend                     | Type checking and Nuxt build passed; npm audit found no known vulnerabilities in the checked lockfile                                                         |
| Django sandbox               | System checks found no issues; classic CSS/JS files served from the versioned directory                                                                       |
| pt-BR catalog                | msgfmt --check passed; warnings only about preexisting header metadata                                                                                        |
| Python formatting            | Black --check passed for the 9 new/changed files in this delivery                                                                                             |
| Documentation                | 25 documents and 150 local references validated; git diff --check passed                                                                                      |
| Browser                      | Login, summary, history (74 activities), note filtering/search, empty medication state, mobile menu and local link checked; 390 and 1440 px layouts inspected |

Local screenshots: `data/local-sandbox/dashboard-desktop.jpg` and
`data/local-sandbox/dashboard-mobile.jpg`. Fixed during inspection: mobile table
width, record-menu positioning, search padding and borders.

## Coverage scope

Python: `api_v2` excluding tests, `babybuddy.urls`, `dashboard.read_model`,
`babybuddy.local_snapshot`, `babybuddy.settings.sandbox` and
`babybuddy.management.commands.restore_local_snapshot`. `.coveragerc.unit`
includes unexecuted files. Measured only with SimpleTestCase, mocks at
ORM/filesystem boundaries and the lightweight Ninja client. ORM/CSRF/transaction
integration and the legacy suite ran separately and do not count toward coverage.

Frontend: all `.ts`/`.vue` files in `frontend/app/` and `frontend/nuxt.config.ts`,
including shadcn components included in the bundle. Vitest with Vue Test Utils,
mocks at fetch/composable boundaries and independent tests of the components and
the real composable. CSS is validated by the build and visual inspection.
Local reports: `data/local-sandbox/unit-coverage.json` and
`frontend/coverage/coverage-summary.json` (ignored by Git).

## Commands executed

At the root:

```bash
uv run --no-project --with-requirements requirements.txt --with coverage python -m coverage run --rcfile=.coveragerc.unit manage.py test api_v2.tests.test_unit api_v2.tests.test_dashboard_unit babybuddy.tests.test_local_snapshot_unit --settings=babybuddy.settings.test --verbosity=0
uv run --no-project --with-requirements requirements.txt --with coverage python -m coverage report --rcfile=.coveragerc.unit
uv run --no-project --with-requirements requirements.txt --with coverage python -m coverage json --rcfile=.coveragerc.unit -o data/local-sandbox/unit-coverage.json
uv run --no-project --with-requirements requirements.txt python manage.py test api_v2.tests babybuddy.tests.test_local_snapshot_unit --settings=babybuddy.settings.test --verbosity=0
uv run --no-project --with-requirements requirements.txt python manage.py test api_v2.tests.test_dashboard_integration --settings=babybuddy.settings.test --verbosity=0
uv run --no-project --with-requirements requirements.txt python manage.py test api babybuddy core dashboard reports webhooks --exclude-tag=isolate --settings=babybuddy.settings.test --verbosity=0
uv run --no-project --with-requirements requirements.txt python manage.py check --settings=babybuddy.settings.sandbox
uv run --no-project --with black black --check babybuddy/local_snapshot.py babybuddy/settings/sandbox.py babybuddy/management/commands/restore_local_snapshot.py babybuddy/tests/test_local_snapshot_unit.py dashboard/read_model.py api_v2/dashboard.py api_v2/tests/test_dashboard_unit.py api_v2/tests/test_dashboard_integration.py api_v2/tests/test_routing.py
msgfmt --check -o locale/pt_BR/LC_MESSAGES/django.mo locale/pt_BR/LC_MESSAGES/django.po
git diff --check
```

Inside `frontend/`:

```bash
uv run npm exec --yes --package=node@24 --package=npm@11 -- npm run test:coverage
uv run npm exec --yes --package=node@24 --package=npm@11 -- npm run typecheck
uv run npm exec --yes --package=node@24 --package=npm@11 -- npm run build
uv run npm exec --yes --package=node@24 --package=npm@11 -- npm audit --json
```

## Data and limitations

The raw snapshot, media, comparison and backups are stored in
`data/local-sandbox/exports/20261129T170839Z/`, with restricted local access.
The `verified-local.sqlite3` backup preserves the database after timestamp checks.
The importer refuses to overwrite existing data or use any other destination.
No VM writes, remote account imports or publication were performed.

The local dashboard is implemented; editing still uses local classic forms.
The limit of 500 records per category produces an incomplete-projection warning in the UI.
Features 002/003/004 remain planned. Full tooling migration to pyproject/uv.lock
and the CI coverage gate remain pending.
