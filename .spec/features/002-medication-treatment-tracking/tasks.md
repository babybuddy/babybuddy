# 002 — Tasks

References: [specification](spec.md) and [plan](plan.md).

## Planning for this stage

- [x] Confirm that this stage covers specification and planning only.
- [x] Confirm Web Push with the page closed as the reminder channel.
- [x] Map existing medication registration, history, API, dashboard, and reports.
- [x] Define an evolution proposal that reuses `core.Medication`.
- [x] Record requirements, rules, proposed API, acceptance criteria, and testing strategy.
- [x] Identify pending pt-BR translations and current access through the Activities menu.
- [x] Detail confirmation with separate scheduled, administered, and recorded times.
- [x] Integrate requirements and responsibilities of the Medication Calendar feature.
- [ ] Confirm target devices, delivery infrastructure, and operational settings before deployment.

## Future implementation

- [ ] Prepare the environment and dependencies through uv, including Python/JavaScript coverage measurements.
- [ ] Implement scheduling, states, and progress with deterministic unit tests.
- [ ] Create additive models and migrations, preserving existing records.
- [ ] Implement taken/not taken, idempotency, concurrency, and auditable corrections.
- [ ] Implement “Given now”/“Given earlier”, the server clock, and retries with a stable time.
- [ ] Integrate editing/deletion through forms, DRF, admin, and imports with linked records.
- [ ] Implement permissions for treatments, doses, and push subscriptions.
- [ ] Create Ninja routers and schemas under `/api/v2/` and update OpenAPI tests.
- [ ] Integrate Today/Calendar/Treatments/History into existing medication navigation.
- [ ] Expose bounded occurrence queries, snapshots, and versions for feature 004.
- [ ] Fix translations, validate responsiveness/accessibility, and rebuild assets.
- [ ] Implement subscription, revocation, the service worker, and denied-permission handling.
- [ ] Implement a persistent queue, worker, leases, expiration, and Web Push retries.
- [ ] Validate a minimum of 95% unit coverage and run regressions separately through uv.
- [ ] Test notifications with the page closed on target devices.
- [ ] Document and validate worker operation in the deployment environment.

## Planned validation matrix

| Criteria            | Expected evidence                                                               | Status  |
| ------------------- | ------------------------------------------------------------------------------- | ------- |
| CA-01, CA-02        | Registration, frequency, repeated generation, bounds, and time zone tests       | Not run |
| CA-03, CA-05, CA-06 | Mocked clock: midnight, lateness, correction, end, and ongoing use              | Not run |
| CA-04, CA-07        | Use-case unit tests + transaction, concurrency, and legacy history integration  | Not run |
| CA-08, CA-09        | Mocked transport, worker/retries, and a real closed-page test                   | Not run |
| CA-10               | Permission matrix, CSRF, expired session, and revocation before delivery        | Not run |
| CA-11               | JS tests, mobile/desktop inspection, keyboard, and translations                 | Not run |
| CA-12               | Unit reports with explicit scope and separate regression execution              | Not run |
| CA-13, CA-14        | Single schedule, calendar confirmation, three timestamps, and “now” idempotency | Not run |

## Evidence for this stage

Only documentation was produced. Code inspection identified the existing
functionality; no new treatment or Web Push functionality was executed.
Document validation of the initial version ran with `uv run --no-project --no-config --offline python`:
local links, whitespace, and code blocks checked in 15 documents;
14 requirements, 12 acceptance criteria, and this feature's three files checked.
`git diff --check` also passed.

Review on 2026-11-29: added RF-15/16 and CA-13/14, the administration timestamp
contract, and integration with feature 004. Document validation for this review:
21 Markdown documents and 138 local links validated, with 16 requirements and 14
acceptance criteria checked in this feature. Command: `uv run --no-project python -`
(temporary validator through stdin for links, whitespace, fences, IDs, and index
references), followed by `git diff --check`; both passed. Functional test results
remain not run.

Do not reuse feature 001's 100% coverage as evidence for this feature.
Treatment and reminder coverage can only be reported after implementation.

## Future completion

- [ ] All criteria CA-01 through CA-14 met with evidence.
- [ ] Minimum unit coverage demonstrated, tests passing, and limitations recorded.
- [ ] Operational and usage documentation updated.
- [ ] Update the index and status to complete only after delivery.

## Implementation update — 2026-11-29

Implementation started with user authorization. Delivered the pure schedule
generator in `core/medications/domain/schedule.py`: elapsed intervals in UTC,
local daily times, exclusive end bound, a maximum window of 62 days,
frequency validation, and explicit rejection of ambiguous/nonexistent times.
No model, endpoint, screen, or push service was deployed at this stage.
Persistence, audited/idempotent confirmation, the Nuxt calendar, and push remain
pending; this foundation is not a usable medication system.

Validation: 6 unit tests without a database/network/real clock, 70/70 lines (100%)
including all modules in `core.medications`. Commands:

```bash
uv run --no-project --with coverage coverage run --source=core.medications --data-file=data/.coverage.medication -m unittest core.tests.test_medication_schedule
uv run --no-project --with coverage coverage report --data-file=data/.coverage.medication --fail-under=95
```

### Upcoming care — persistence increment

Added MedicationTreatment, a shared form, and a projection of upcoming times
in the Overview. The migration does not convert old standalone administrations.
Frequency is exclusively by interval in minutes or daily times; IANA time zone,
optional end, and termination. Delivery validation and evidence in
[004/tasks.md](../004-medication-calendar/tasks.md).
Persistent occurrences, confirmation with the actual time, auditing, revisions,
preview, and push remain pending; a forecast is not an administered dose.

### Interval units — 29/11/2026

- [x] Interval value and Minutes/Hours choice with reused buttons.
- [x] Server-side conversion, compatibility with interval_minutes and existing editing.
- [x] Quantity/unit, fractional hours, and exclusive daily-time validation.
- [x] pt-BR catalogs and translated projection tests.
- [x] Unit tests: 63 tests; 981/981 lines (100%) in the .coveragerc.unit scope.
- [x] careplans + api_v2 regression: 79 tests passed.
- [x] Record the final visual review and deployment result.

Commands:

    uv run --no-project --with-requirements requirements.txt --with coverage coverage run --rcfile=.coveragerc.unit manage.py test api_v2.tests.test_unit api_v2.tests.test_dashboard_unit api_v2.tests.test_activity_charts_unit api_v2.tests.test_workspace_unit api_v2.tests.test_workspace_parity_unit babybuddy.tests.test_local_snapshot_unit babybuddy.tests.test_k3s_settings_unit careplans.tests.test_unit --settings=babybuddy.settings.test --verbosity=0
    uv run --no-project --with coverage coverage report --rcfile=.coveragerc.unit
    uv run --no-project --with-requirements requirements.txt python manage.py test careplans api_v2 --settings=babybuddy.settings.test --verbosity=0
    docker --context jatoba-docker build --target backend -f deploy/k3s/Dockerfile -t 192.168.10.1:5000/babybuddy-test/backend:20261129-interval-units .

All new/changed production modules are in the unit scope, including
careplans.forms with 100%. No executable Vue/TypeScript code changed:
the form reuses existing components. Integration is excluded from the unit
measurement. Ignored logs in data/k3s-test/interval-unit.log and interval-regression.log.

Browser review: previous form inspected; new interval with 8 Hours
and 30 Minutes checked, including exclusive button selection, translation, and
the numeric field. Light desktop and 390x844 mobile light/dark verified. Test draft
discarded without saving a treatment; theme and viewport restored.
Backend 20261129-interval-units rollout completed in the babybuddy-test namespace;
existing frontend reused. No migration or data change required.
Manifest pinned by digest. Production and remote Git unchanged.

### Optional treatment instructions — 29/11/2026

- [x] Model and form accept empty instructions; projection reports required=false.
- [x] Migration 0003 records blank=True without data/column alteration SQL.
- [x] Test creation without the field, empty text, and editing with populated instructions.
- [x] Test the summary without instructions and without a trailing separator.
- [x] 64 unit tests; 981/981 lines (100%) in the .coveragerc.unit scope.
- [x] 81 careplans + api_v2 tests passed; integration separate from coverage.

Reran the unit/coverage and integration commands recorded in Interval units above,
with the same suites and full scope. Models, forms, and queries each have 100%.
Logs in
data/k3s-test/optional-instructions-unit.log and optional-instructions-regression.log.
No frontend code change: existing components consume required=false.

    uv run --no-project --with-requirements requirements.txt python manage.py sqlmigrate careplans 0003 --settings=babybuddy.settings.test
    docker --context jatoba-docker build --target backend -f deploy/k3s/Dockerfile -t 192.168.10.1:5000/babybuddy-test/backend:20261129-optional-instructions .

sqlmigrate returned no-op. The migration does not delete any existing content.

Rollout completed in babybuddy-test; migration 0003 applied successfully.
Validation in the deployed container confirmed required=false in the form projection
and acceptance of an empty value. No treatment writes during this verification.
Production unchanged; image pinned by digest in the test manifest.

### Calendar confirmation — increment

Implemented persistent confirmed occurrences, linkage to Medication,
scheduled/actual/recorded times, actor, retry by UUID, schedule signature, and
shared confirmation across Calendar/Overview/Medications. The interface
offers Given now or Given earlier. Recording a dose does not change future intervals.
Evidence and delivery limits in [004/tasks.md](../004-medication-calendar/tasks.md).
Push, Not given, correction auditing, and full revisions remain pending.
