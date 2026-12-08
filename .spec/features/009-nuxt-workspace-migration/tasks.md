# 009 — Tasks

References: [spec](spec.md), [plan](plan.md).

- [x] Confirm scope including account and users, with reports deferred.
- [x] Inventory existing routes, forms and policies.
- [x] Implement Ninja contracts, services and resource/account permissions.
- [x] Implement CRUD, attachments, tags, timers and paginated history in Nuxt.
- [x] Implement settings, users and password recovery screens.
- [x] Integrate sidebar 008, Django catalogs and shared theme tokens.
- [x] Restore direct controls, grouping, order and classic shortcuts.
- [x] Unit tests >=95%, integration, typecheck and remote build.
- [ ] Complete browser review of all workflows, themes, languages and states.
- [ ] Evolve medication into treatments/calendar according to 002/004.

## Automated verification — 2026-11-29

Backend: **55 unit tests**, **841/841 lines (100%)** in the scope of
`.coveragerc.unit`: API v2, workspace services, dashboard/chart read models,
local snapshot and test settings. All measured files have 100%.
Mocks at ORM/network/clock boundaries; integration is not included in this measurement.

```bash
uv run --no-project --with-requirements requirements.txt --with coverage python -m coverage run --rcfile=.coveragerc.unit manage.py test api_v2.tests.test_unit api_v2.tests.test_dashboard_unit api_v2.tests.test_activity_charts_unit api_v2.tests.test_workspace_unit api_v2.tests.test_workspace_parity_unit babybuddy.tests.test_local_snapshot_unit babybuddy.tests.test_k3s_settings_unit --settings=babybuddy.settings.test --verbosity=0
uv run --no-project --with coverage coverage report --rcfile=.coveragerc.unit
uv run --no-project --with coverage coverage json --rcfile=.coveragerc.unit -o data/k3s-test/workspace-unit-coverage.json
uv run --no-project --with-requirements requirements.txt python manage.py test api_v2 --settings=babybuddy.settings.test --verbosity=0
```

The last call passed **69 API tests**, including integration/routes and units.
It verified CRUD, upload, permissions, CSRF, atomic timer consumption/authorship,
confirmation restricted to children, diaper grouping, translations and bottle field order.
This total is not a second unit-coverage measurement.

Frontend: **64 unit tests**, **914/919 lines (99.45%)**, including all
`.ts`/`.vue` files in `app` and `nuxt.config.ts`, including unexecuted files. No
file with executable lines fell below 95%. `DataForm`, `ToggleChoice`,
field projection and timer composables covered. Static build and typecheck pass.

```bash
docker --context jatoba-docker build --target frontend-check -f deploy/k3s/Dockerfile -t babybuddy-frontend-check:009-parity5 .
```

This target runs `uv run --no-project npm exec -- nuxt generate`,
`uv run --no-project npm run test:coverage` and `uv run --no-project npm run typecheck` on the server.
Local logs/reports ignored by Git: `data/k3s-test/workspace-unit*`,
`workspace-api-regression.log`, `workspace-frontend-check.log` and
`workspace-frontend-coverage.json`. Nuxt `css.devSourcemap` deprecation warning,
without a compilation failure.

## Comparison with the classic interface

Screens opened in the browser before this final review: feeding, bottle feeding,
diaper, sleep, medication, pumping, tummy time, notes and weight. Additional source:
`core/forms.py`, widgets, templates and classic navigation. Verified comparisons:

| Workflow             | Preserved/corrected behavior                                                     |
| -------------------- | -------------------------------------------------------------------------------- |
| Feeding              | Child photo, visible types/methods, start/end, recent tags                       |
| Bottle feeding       | Child → type → start → amount; no method/end fields                              |
| Diaper               | Grouped content; independent Wet and Solid; eight colors without an empty option |
| Sleep                | Nap as a selectable button; start/end and advanced fields                        |
| Pumping / tummy time | Start/end, amount/goal; distinct icons                                           |
| Existing medication  | Administration, next dose, name, dose and units visible                          |
| Notes                | Text/attachment in the main form and accessible tags                             |
| Weight               | Child, value and date; advanced fields                                           |
| Timers               | Synchronized counter, author, four conversions, restart and simple deletion      |
| Overview             | Add, bottle feeding next to feeding, quick start; care before measurements       |

Shared components: `ChoiceButtons`, `ToggleChoice`, `DateTimeField`,
`TagPicker`, `DataForm`, `ActivityIcon`, `QuickAddMenu` and `TimerClock`.
`AGENTS.md` now requires inspecting the classic screen in the browser, not merely reading
fields, and explicitly comparing icons/interactions.

## Visual review in this round

- Desktop and mobile diaper screen **390 × 844**, light/dark: no horizontal overflow,
  simultaneous selection of both contents, translated colors and visible selection.
- Date: clicking the field body opened the native picker (accessibility tree).
- Advanced fields: expansion, preference retained between forms and adding a
  recent tag without saving records during inspection.
- Mobile feeding: types and methods as buttons, left-breast selection,
  advanced fields and accessible sticky Save; desktop also inspected earlier.
- Mobile timer: milk, droplet, moon and smile icons; counter, four conversions
  and Delete/Cancel without typing a name. Confirmation canceled, record preserved.
- Add menu: mobile review found clipping on the left; corrected through
  positioning relative to the bar, with frequent care actions first.
- Local captures in `data/k3s-test/visual-workspace/`. These inspections do not amount
  to visual approval of all system screens, themes, states and languages.

## Remaining limitations

The migration remains **in implementation**. Specific filters/columns of all
classic lists still require a full audit; history has search,
child, type and tag filters. Actual password-recovery email delivery was not validated
in the test environment. Treatments/calendar (002/004), countdowns (003) and visual
review of charts against the reference (007) are not declared complete by
this delivery. Reports were explicitly deferred.

## Final test deployment and preservation

Final update in the `babybuddy-test` namespace, with server dry-run and
rollout completed; pod `babybuddy-ddfcb9b98-cxjps` ready 2/2 and local HTTP 200.
Backend `20261129-009-parity3`, frontend `20261129-009-parity5`; digests pinned in
`deploy/k3s/kustomization.yaml`. No Git publication or production VM changes.

Online SQLite and media backup before rollout in `data/k3s-test/parity3-backup`.
Subsequent comparison in `workspace-preservation.json`: the 19 `core_*` tables
preserve all rows from the previous backup and the original copy; no original row
missing/changed, and media hashes preserved. New records created
by the user during testing remain, including a timer and a diaper change.
The visual review did not save or delete records.

Final width correction: removed the 1,100 px card and 1,440 px form-container
limits. In the browser at 1920 × 920, the card is 1600 px wide, with
36 px side margins in the main area; at 390 × 844, the card is 343 px wide with no horizontal
overflow. Light/dark verified. Capture: `diaper-desktop-full-width.jpg`.
Final Add menu at 390 px: edges x=16 and x=336, without clipping, with diaper,
feeding and bottle feeding first. Capture: `quick-add-mobile-final.jpg`.
Temporary viewport restored and auxiliary inspection server stopped.

### Calendar, medication workspace and child selector

The Medications page now opens the schedule, with New treatment and History,
preserving legacy history without offering standalone record creation as the main workflow.
Photo/name/birth date moved from Overview to the shared selector; the profile
remains accessible. Sidebar ordering includes Calendar after Overview.
Tests/inspection from this round are in [004/tasks.md](../004-medication-calendar/tasks.md).

## Complete Tag Quick Selection — 2026-11-30

Removed the limits of five buttons in TagPicker and 256 suggestions in form
projection. The shared component retains selection, removal, colors and the existing
flex-wrap layout. No new text was introduced.

Regressions: 12 tags in the frontend, selecting the last one, restoring options and
disabled state; 300 tags in the backend without truncation.

- `uv run coverage run --rcfile=.coveragerc.tags -m django test api_v2.tests.test_workspace_unit api_v2.tests.test_workspace_parity_unit --settings=babybuddy.settings.test --noinput`
- `uv run coverage report --rcfile=.coveragerc.tags`: 28 tests passed; form_projection.py 87/87 lines (100%), isolated measurement without data from previous runs.
- `uv run npm --prefix frontend run test:coverage -- tests/workspaceParity.test.ts --coverage.include=app/components/workspace/TagPicker.vue`: 18 tests passed; TagPicker.vue 23/23 lines (100%), branches 20/20 (100%).
- `uv run npm --prefix frontend run typecheck`: passed; the local environment issued a warning about Node 20 being outside the range supported by Nuxt.

Visual comparison attempted at https://babybuddy.gcl.app.br/feedings/add/: redirected
to login. An earlier screenshot supplied by the user shows tag shortcuts;
the classic code confirms five shortcuts and 256 suggestions. The current change explicitly
removes these limits at the user's request. Authenticated visual validation
and deployment of this fix were not performed in this turn.

## README showcase — 2026-11-30

- README updated with the new Nuxt interface, implemented features,
  a sample note-editor image and actual Flutter app widget previews.
- Fictional data only; classic images retained in an identified section.
- Frontend guide aligned with current features and uv run commands.
- Document validation: images inspected, relative targets checked,
  git diff --check. No executable changes; unit tests do not apply.
