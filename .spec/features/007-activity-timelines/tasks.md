# 007 — Tasks

References: [spec](spec.md), [plan](plan.md).

## Visual and translation revision — pending

- [x] Preserve the supplied reference and describe the expected composition.
- [x] Record complete localization in AGENTS.md and the chart/menu specs.
- [ ] Align daily/weekly views with the reference using shared components.
- [ ] Define palette and ordering through metadata without inventing types or records.
- [ ] Audit and fix frontend strings, units, plurals and hard-coded locales.
- [ ] Validate pt-BR and English, >=95% coverage and time-related regressions.
- [ ] Review all screens/states in the available themes on desktop/mobile.
- [ ] Record new evidence before considering the revision complete.

This revision includes only documentation and a copy of the reference image.
Links and document structure validated; code, data and deployment were not changed.
The results below are historical evidence from the initial delivery. They do not
establish acceptance of the new reference or full visual theme support: the user
identified text without consistent support in the initial version.

## Initial delivery

- [x] Define the contract, components and temporal rules.
- [x] Implement projection/API with metadata and unit coverage.
- [x] Implement pure processing, four charts and shared components.
- [x] Integrate navigation, theme and diaper icon into the dashboard.
- [x] Validate >=95% unit coverage, integration, type checking and remote build.
- [x] Deploy to k3s while preserving the PVC; check data and desktop/mobile UI.
- [x] Document contracts, results and limitations.

## Evidence on 29/11/2026

- 28 Python unit tests passed, isolating ORM, clock and infrastructure.
  Full `.coveragerc.unit` scope: 316/316 lines, 100%.
  New modules `dashboard.activity_charts` (44/44) and
  `api_v2.activity_charts` (21/21): 100% each.
  Exclusions inspected: only two preexisting media-URL lines in DEBUG,
  no exclusions added.
- 32 Vitest unit tests passed; scope includes all TS/Vue files in `app/`
  and `nuxt.config.ts`, including unexecuted files. 474/475 lines, 99.78%.
  Each new component, composable and processing module: 100%;
  changed `CareDashboard.vue`: 155/156, 99.35%. Type-only/reexport files
  have no executable lines. CSS does not count toward JavaScript coverage.
- Separate integration: 8 period/route tests passed. Expanded regression
  `api_v2.tests`: 31 tests passed. None of these results was used to
  increase the unit measurement.
- Tests cover permissions, authentication, invalid periods, nonexistent children,
  more than 500 records, timestamps/date-only, midnight, points, active timers,
  overlaps including within the same type, gaps, 23/25h DST, per-day weekly
  scale during clock changes, out-of-order responses, error/retry, themes,
  touch/click/keyboard and navigation.
- Static build and type checking passed on Jatobá's remote Docker. Translations
  compiled/validated with msgfmt (preexisting header warnings).
- Images published to the private registry and pinned by digest in
  `deploy/k3s/kustomization.yaml`; dry-run and rollout in namespace
  `babybuddy-test` passed, pod 2/2 Ready.
- Online SQLite backup and media copy before deployment in
  `data/k3s-test/charts-backup/`. All `core_*` table hashes/counts and all
  media hashes are identical before/after. PVC preserved.
- Browser check with real data: four charts, date switching, tooltip,
  forward/backward week navigation, empty period, light/dark/system themes.
  390px mobile layout without horizontal page overflow; timelines have
  internal horizontal scrolling. Console without errors.
- Diaper icon confirmed in summary, history and legends (five instances).
- Point-in-time measurement after deployment: backend 94Mi/5m CPU, frontend 13Mi/1m CPU.
- No changes to the production VM; no migration, synchronization or
  data reimport performed.

### Commands

```bash
uv run --no-project --with-requirements requirements.txt --with coverage python -m coverage run --rcfile=.coveragerc.unit manage.py test api_v2.tests.test_unit api_v2.tests.test_dashboard_unit api_v2.tests.test_activity_charts_unit babybuddy.tests.test_local_snapshot_unit babybuddy.tests.test_k3s_settings_unit --settings=babybuddy.settings.test --verbosity=0
uv run --no-project --with coverage coverage json --rcfile=.coveragerc.unit -o data/k3s-test/charts-unit-coverage.json
uv run --no-project --with-requirements requirements.txt python manage.py test api_v2.tests.test_activity_charts_integration api_v2.tests.test_routing --settings=babybuddy.settings.test --verbosity=0
uv run --no-project --with-requirements requirements.txt python manage.py test api_v2.tests --settings=babybuddy.settings.test --verbosity=0
docker --context jatoba-docker build --target frontend-check -f deploy/k3s/Dockerfile -t babybuddy-frontend-check:007 .
docker --context jatoba-docker build --target backend -f deploy/k3s/Dockerfile -t 192.168.10.1:5000/babybuddy-test/backend:20261129-007 .
docker --context jatoba-docker build --target frontend -f deploy/k3s/Dockerfile -t 192.168.10.1:5000/babybuddy-test/frontend:20261129-007 .
kubectl --context default apply --dry-run=server -k deploy/k3s
kubectl --context default apply -k deploy/k3s
kubectl --context default -n babybuddy-test rollout status deployment/babybuddy --timeout=60s
msgfmt --check locale/pt_BR/LC_MESSAGES/django.po -o /tmp/babybuddy-charts.mo
git diff --check
```

The `frontend-check` target runs `uv run --no-project npm run test:coverage` and
`uv run --no-project npm run typecheck`. Report copied from the image:
`data/k3s-test/charts-frontend-coverage.json`. Build/test/push logs and screenshot
`data/k3s-test/activity-timelines.jpg` are local artifacts ignored by Git.
Temporary push credentials were removed after publication.

## Limits and continuation

General history retains its existing limit of 500 per type; charts use the
complete period contract. The data copy does not synchronize with the VM.
Timers update every minute. Legacy forms still open Django; full migration to
the new frontend remains the direction for subsequent features, reusing the
components from this delivery.
