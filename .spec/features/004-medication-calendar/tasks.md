# 004 — Tasks

References: [specification](spec.md) and [technical plan](plan.md).

## Planning

- [x] Record medication creation, frequency, until when and how to administer.
- [x] Define integration with treatments/doses from 002, without a duplicate schedule.
- [x] Detail confirmation with scheduled, administered and recorded times.
- [x] Define views, filters, states, standalone records and history access.
- [x] Plan boundaries, Ninja API, concurrency, permissions and validation.
- [x] Update medication plan, index and project vision.
- [x] Validate documents, links, requirements and consistency between 002/004.

## Future implementation

- [ ] Deliver dependencies from 002: treatments, doses, snapshots and confirmation.
- [ ] Implement window queries, filters, bounded materialization and pagination.
- [ ] Implement a single projection for doses and standalone administrations.
- [ ] Create Ninja router/schema and authorization/contract unit tests.
- [ ] Select a visual component and record dependencies/license.
- [ ] Implement month/week/day/agenda and JS unit tests.
- [ ] Implement details, “Given now”, “Given earlier” and “Not given”.
- [ ] Handle version, idempotent retry, conflict, offline and out-of-order responses.
- [ ] Integrate treatment → calendar and Today/history refresh.
- [ ] Localize pt-BR, test accessibility and rebuild static files.
- [ ] Reach 95% Python and JS unit coverage separately through uv.
- [ ] Run SQLite/PostgreSQL integration and relevant regressions.
- [ ] Verify the complete workflow on mobile and desktop, with different time zones.
- [ ] Document behavior and limitations actually delivered.

## Validation evidence

| Criterion     | Planned verification                                                                       | Result                                                                                                           |
| ------------- | ------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------- |
| Documentation | Links, fences, whitespace, requirement/acceptance IDs and cross-references between 002/004 | 21 documents and 138 local links validated; 12 requirements/10 criteria in this feature and 16/14 in 002 checked |
| Diff          | `git diff --check`; new files also checked by the validator                                | Passed                                                                                                           |
| CA-01/02      | Finite schedule, navigation, filters, window and pagination                                | Not run                                                                                                          |
| CA-03/04      | States, snapshots and three times; fake clock                                              | Not run                                                                                                          |
| CA-05/06      | Retries/concurrency, audit and no duplication                                              | Not run                                                                                                          |
| CA-07/08      | Time zones, validation, access, network and out-of-order responses                         | Not run                                                                                                          |
| CA-09         | JS tests and mobile/keyboard/translation verification                                      | Not run                                                                                                          |
| CA-10         | Separate unit coverage and regressions                                                     | Not run                                                                                                          |

Document validation on 2026-11-29: `uv run --no-project python -`, with a temporary
validator through stdin traversing `.spec/**/*.md`, followed by `git diff --check`.
Checked local link targets, final newline, trailing spaces, paired
fences, RF/CA sequence, spec/plan/tasks presence, statuses and index/project
references. No script or production code was added.

### Future unit coverage

No production code has been delivered in this feature yet. During implementation, record
an inventory of new/changed files and lines, unit suites, mocks/fakes,
complete commands through `uv run` and reports with at least 95% in each language.
Include unexecuted files and check coverage exclusions. Separate integration
and E2E results; do not reuse metrics from other features as evidence.

## Closure

- [ ] Record implementation and limitations in `spec.md`.
- [ ] Confirm acceptance criteria, passing tests and demonstrated coverage.
- [ ] Update index status only after delivery.

The initial stage was documentation-only; no production data was changed.

## Calendar events — expanded scope

- [x] Record medical and other appointments in the same calendar.
- [x] Update previous scope and separate user-created events from doses.
- [ ] Implement event model/migration, permissions and use cases.
- [ ] Implement Ninja API and combined projection with type/child filters.
- [ ] Create a reusable Nuxt form and edit/reschedule/cancel actions.
- [ ] Validate concurrency, time zones, midnight and no impact on doses.
- [ ] Deliver tests >=95% and visual review according to CA-11 through CA-14.

The initial update recorded requirements and plan; events were not yet available
in the system. Document validation through local links and git diff --check; no
executable change, migration or deployment in this update.

## Upcoming care — implementation and validation on 2026-11-29

- [x] Persistent events with creation, editing, cancellation and translated fields.
- [x] Persistent treatments with start/end, mutually exclusive frequency modes and instructions.
- [x] Next-3-day summary in Overview: rolling 72h window on the server.
- [x] Child filter, ordering, distinct permissions, empty/error/retry states.
- [x] Reused components, quick add, icons and new translations.
- [x] Tests, coverage, build, typecheck and deployment to test k3s.
- [ ] Complete calendar grid, dose confirmation and remaining criteria above.

### Automated evidence

Python: 61 unit tests without a real database, network or clock; **960/960 lines,
100%** in the expanded .coveragerc.unit scope. Includes all new production
modules (careplans.models, careplans.forms, careplans.queries, api_v2.upcoming)
and changed catalog, i18n and API composition modules.
Migrations are verified by ORM integration and application to test SQLite,
not used to increase unit coverage.

    uv run --no-project --with-requirements requirements.txt --with coverage coverage run --rcfile=.coveragerc.unit manage.py test api_v2.tests.test_unit api_v2.tests.test_dashboard_unit api_v2.tests.test_activity_charts_unit api_v2.tests.test_workspace_unit api_v2.tests.test_workspace_parity_unit babybuddy.tests.test_local_snapshot_unit babybuddy.tests.test_k3s_settings_unit careplans.tests.test_unit --settings=babybuddy.settings.test --verbosity=0
    uv run --no-project --with coverage coverage report --rcfile=.coveragerc.unit
    uv run --no-project --with-requirements requirements.txt python manage.py test careplans api_v2 --settings=babybuddy.settings.test --verbosity=0

Last command: 76 regression, unit and integration tests; no combined coverage
measurement. Exercises creation/editing/cancellation, future window, child,
session, contracts and the preexisting API suite. PostgreSQL not tested at this stage.

Frontend: **65 tests**, **926/931 lines (99.46%)**. UpcomingCare has 100%;
all measured executable files reach >=95%. Includes app files not
imported by tests. Tests for child switching, refresh, error/retry, dates,
content and empty states; shell regression with the new schedule call.

    docker --context jatoba-docker build --target frontend-check -f deploy/k3s/Dockerfile -t babybuddy-frontend-check:calendar1 .

The target ran uv run --no-project npm exec -- nuxt generate,
uv run --no-project npm run test:coverage and uv run --no-project npm run typecheck.
Build and typecheck passed. Reports ignored by Git in
data/k3s-test/calendar-unit.log, calendar-final-regression.log,
calendar-frontend-check.log and calendar-frontend-coverage.json.

### Visual review and data

Inspected the classic /medication/add/ form in the browser: child,
date/time, name, amount, unit buttons and advanced fields. Standalone
recording retained; the new treatment uses the shared editor and visible choices.

Verified: Overview with one event and three fictional doses (dates November 29,
November 30 and December 1), detail links, event form, treatment and labels;
light/dark desktop and 390x844 viewport. On mobile, stacked cards,
accessible save buttons and unit buttons. Empty state checked after
removing only QA fixtures. Previous theme and viewport restored.
Does not amount to reviewing all medication workflows/states.

Deployment restricted to the babybuddy-test namespace; no production changes.
Online SQLite and media backup in data/k3s-test/calendar-backup before migrations.
Subsequent comparison fully preserved the 19 core tables and media hashes;
evidence in data/k3s-test/calendar-preservation.json. No fixture was left registered.

Final images, pinned by digest in deploy/k3s/kustomization.yaml:

- Backend 20261129-calendar2: sha256:c50cf76b895d2a18cf9daf84c349a00d422409ad433cef22a15cbf4d11e10f96.
- Frontend 20261129-calendar1: sha256:b8b19cee4e1ae1e4c4c39819c62a5c9b3d4b02ec157b4c8eb76c3e5e125431fd.

Rollout completed and local access HTTP 200. No Git push occurred.

## Calendar and dose confirmation — 2026-11-29

- [x] 42-day monthly calendar after Overview, month navigation,
      daily agenda, events spanning dates and scheduled/confirmed doses.
- [x] Medications opens upcoming doses, New treatment and History tab; removed
      legacy standalone-creation shortcuts. Earlier history remains accessible.
- [x] Overview shows events in the next 72 hours and medications only today.
- [x] Given now / Given earlier reused across three screens; actual time,
      explicit early-administration confirmation, idempotent retry and protection against
      outdated prescriptions, duplication and deletion of linked records.
- [x] Photo, name and birth date moved to ChildSelector/ChildIdentity in the header,
      with selection, profile access, Escape, outside click and translation.
- [x] Additive migration 0004_doseadministration applied only to babybuddy-test.

### Automated verification

Python units: 71 tests; 1121/1121 lines (100%) in the scope of
.coveragerc.unit, including careplans.administrations and careplans.queries.
Every measured module reached 100%. Commands:

```sh
uv run --no-project --with-requirements requirements.txt --with coverage coverage run --rcfile=.coveragerc.unit manage.py test api_v2.tests.test_unit api_v2.tests.test_dashboard_unit api_v2.tests.test_activity_charts_unit api_v2.tests.test_workspace_unit api_v2.tests.test_workspace_parity_unit babybuddy.tests.test_local_snapshot_unit babybuddy.tests.test_k3s_settings_unit careplans.tests.test_unit careplans.tests.test_calendar_unit --settings=babybuddy.settings.test --verbosity=0
uv run --no-project --with coverage coverage report --rcfile=.coveragerc.unit
uv run --no-project --with-requirements requirements.txt python manage.py test careplans api_v2 --settings=babybuddy.settings.test --verbosity=0
docker --context jatoba-docker build --target frontend-check -f deploy/k3s/Dockerfile -t babybuddy-frontend-check:calendar-confirm .
```

Regression/integration: 90 tests passed, without using their coverage for the unit
gate. Includes atomic rollback, persisted snapshot, permissions and cancellation.
Frontend: 71 tests passed, 99.52% lines; all changed executable
files >=95%. New components and calendar.ts: 100%; WorkspaceShell 96.55%,
WorkspaceSidebar 95.45%, QuickAddMenu 96.55%. Nuxt build and typecheck passed.
Final CSS and gettext catalog changes checked through build and msgfmt --check;
no logic changes after these suites. Logs in data/k3s-test/calendar-confirm-*.

### Visual verification and preservation

Classic /medication/add/ comparison recorded in the previous delivery;
also inspected the previous Nuxt screen with its two shortcut cards before
replacing it. In the browser: selector with name/birth date, child selection,
agenda with fictional event and dose, November/December and Today navigation,
fictional dose confirmation with actual time visible and History tab showing the
created record. Overview checked with only today's doses and future events.
Calendar, overview and selector reviewed on 390x844 mobile, light/dark;
header adjusted to fit full name and birth date without fixed height.
Does not represent reviewing all old screens or concurrent PostgreSQL testing.

Isolated QA fixture created for validation; removed when finished. No dose for the
real child was confirmed. Previous backup in calendar-confirm-backup; subsequent
full comparison of the 19 core and two existing careplans tables and media
hashes passed. DoseAdministration was empty after QA cleanup. Evidence:
data/k3s-test/calendar-confirm-preservation.json. Production was not changed.

Images pushed only to the test registry; final digests pinned in
deploy/k3s/kustomization.yaml. No Git push. Push/notifications, audited prescription
revision, dose correction and other views remain pending as specified.

Final review: selector open on desktop with photo/name/birth date and View profile;
on mobile, the header fits the full identity without clipping. Light theme and original
viewport restored. Capture: data/k3s-test/child-selector-final.jpg.
Final rollout completed, two containers ready and HTTP 200 access.
