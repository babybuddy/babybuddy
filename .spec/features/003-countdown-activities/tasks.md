# Countdown Activities — Tasks

Status: implemented in `babybuddy-test`; acceptance of actual Android push delivery pending.
Validation on 2026-11-29. References: [spec](spec.md), [plan](plan.md).

## Delivered implementation

- [x] Pure rules for duration, snapshots, deadlines and transitions.
- [x] Reusable presets; edit/archive without changing previous runs.
- [x] Runs per child, idempotent start, atomic completion and cancellation.
- [x] Paginated history, filters and subsequent notes with version control.
- [x] Additive migrations, constraints and readonly/caregiver/admin permissions.
- [x] Ninja API with sessions, CSRF and explicit authorization.
- [x] Reusable Nuxt components, synchronized clock and polling without interrupting editing.
- [x] Overview and history in the new interface; classic timer preserved.
- [x] Web Push subscriptions, queue, leases, retries, TTL and session/access-based revocation.
- [x] Service worker without authenticated caching; explicit consent per device.
- [x] gettext/pt-BR translations, semantic icons, themes and mobile layout.
- [x] k3s worker with persistent VAPID in a Secret; complete dependencies in the image.
- [x] Usage, configuration, backup and rollback documentation.
- [x] Local commit; no Git publication or production changes.

## Automated evidence

### Python unit tests

Full scope in `.coveragerc.unit`: `countdowns`, `notifications`, `api_v2`,
`dashboard.workspace` and other existing modules listed in the configuration,
including `babybuddy.settings.base`. Migrations are checked by integration tests;
tests are not part of the denominator. No new executable modules were excluded.
ORM, clock, push provider and network mocked in unit tests.

```sh
uv run --no-project --with-requirements requirements.txt --with coverage coverage run --rcfile=.coveragerc.unit manage.py test countdowns.tests.test_unit countdowns.tests.test_api_unit notifications.tests.test_unit api_v2.tests.test_unit api_v2.tests.test_dashboard_unit api_v2.tests.test_activity_charts_unit api_v2.tests.test_workspace_unit api_v2.tests.test_workspace_parity_unit babybuddy.tests.test_local_snapshot_unit babybuddy.tests.test_k3s_settings_unit careplans.tests.test_unit careplans.tests.test_calendar_unit --settings=babybuddy.settings.test --verbosity=0
uv run --no-project --with coverage coverage report --rcfile=.coveragerc.unit
```

Result: **89 tests passed; 1,647/1,648 lines, 99.94%**. All changed modules
reach 95%; notifications.services has 100/101 lines (99.01%).
Local log: `data/k3s-test/countdown-unit.log`.

### Frontend unit tests

`frontend/vitest.config.ts` measures components/composables/libs and the new service
worker, including unexecuted files. Legacy screen integration uses a stub of the
new component; its own suite tests the actual implementation separately.

```sh
docker --context jatoba-docker build -f deploy/k3s/Dockerfile --target frontend-check -t babybuddy-frontend-check:countdowns .
# The target runs:
uv run --no-project npm run test:coverage
uv run --no-project npm run typecheck
```

Result: **79 tests, 10 files; 99.28% line coverage**. Every new/changed executable
module reaches at least 95%; the lowest new module is CountdownPresetEditor (95%).
Clock, push and service worker reach 100%. Typecheck and Nuxt generation passed.
Log: `data/k3s-test/countdown-frontend.log`. Configurations/reexports without
executable lines appear as zero in the report; they are not presented as covered code.

### Integration and regression (separate from coverage)

```sh
uv run --no-project --with-requirements requirements.txt python manage.py test countdowns notifications careplans api_v2 --settings=babybuddy.settings.test --verbosity=0
```

**113 tests passed** on SQLite, including constraints, routes, authorization,
a unique outbox and logout preventing delivery. Log: `data/k3s-test/countdown-regression.log`.

Disposable PostgreSQL 17 on remote Docker: migrations passed; four concurrent
starts with the same UUID produced one run; four finalizers produced one
completion; notes persisted. Test container/network removed.
This does not represent execution of the entire PostgreSQL suite or validation
of every possible race condition. Log: `data/k3s-test/countdown-postgres.log`.

## Test environment verification

- [x] Prior SQLite and media backup in `data/k3s-test/countdown-backup/`.
- [x] Backend, frontend and countdown-worker rollout; images pinned by digest.
- [x] Comparison of pre-existing core/careplans rows and media hashes found no
      changes; evidence in `data/k3s-test/countdown-preservation.json`.
- [x] Disposable one-minute run through the UI, with the tab closed before the deadline.
      The worker completed it 1.868681 s after the deadline, recording exactly 60 s.
      Reopening displayed history; notes saved without changing duration/times.
- [x] QA child, preset and run removed; actual **Arroto / 20 minutes** preset
      retained, without starting a run for the real child.
- [x] Visual comparison of the classic timer; legacy workflow preserved.
- [x] 390 × 844 light/dark layout and desktop; child selection and consent
      legible. Screenshot: `data/k3s-test/countdown-final.jpg`.
- [x] VAPID key loadable in the image; dispatch with an empty queue returns zero.

## Pending acceptance and limitations

- [ ] Receive actual push on **Android with Chrome**, with all pages closed,
      and tap to open the correct run.
- [ ] Validate the same workflow with an expired session on the actual device.
- [ ] Operational rehearsal of stopping/restarting the worker during a run.

The mobile validation above covers the viewport, not a physical Android device.
The loopback test address is not accessible on a phone; an actual rehearsal requires
HTTPS accessible to the device. There was no actual subscription or delivery to a
push provider in this test. Retry, TTL, revocation and recovery are covered by
deterministic tests, without claiming exactly-once delivery by the provider.
The backend completes without a browser; push delivery depends on the device,
permissions, network and push service.

Nuxt history displays countdowns in a separate section; the old Django timeline
was not modified. The shared infrastructure does not automatically send medication
reminders in this delivery. There was no production deployment.

## LAN HTTP Start regression — 2026-11-29

When accessing `http://192.168.10.1:18766`, Chrome does not provide `crypto.randomUUID`.
The button generated the identifier outside error handling and failed before the POST.
Replaced with UUID v4 using `crypto.getRandomValues`, available in this context,
preserving the key across retries. Generation is now inside `useMutation`,
to display an error and release the button if it fails.

The test reproduced the previous failure (`crypto.randomUUID is not a function`).
After the fix, 80 tests passed; frontend coverage 99.28%, countdowns.ts helper
100%, CountdownWorkspace above 95%; typecheck and Nuxt generation passed.
Command: `docker --context jatoba-docker build -f deploy/k3s/Dockerfile --target frontend-check -t babybuddy-frontend-check:http-start .`, using `uv run` inside the image.
Local logs: `data/k3s-test/countdown-http-before.log` and `countdown-http-check.log`.
The fix allows starting over HTTP; push notifications still require HTTPS.
Rollout completed in `babybuddy-test`; HTTP 200 through the LAN gateway and the
served bundle contains the corrected generator. No new activity record was
created to validate publication, and no user data was changed.
