# 008 — Tasks

References: [specification](spec.md) and [technical plan](plan.md).

## Specification

- [x] Record the requested order and Medications as its own menu.
- [x] Check current navigation and classic references.
- [x] Record reuse, permissions, themes and acceptance criteria.
- [x] Update the index and validate local document references.

## Implementation integrated with 009

- [x] Map destinations/submenus and document Nuxt migration status.
- [x] Implement a shared definition and reusable components.
- [x] Apply order, permissions and states on desktop and mobile.
- [x] Create tests and achieve >=95% unit line coverage of the changed scope.
- [ ] Validate affected contracts and visually review all themes and states.
- [ ] Record commands, results and evidence before completing the feature.

## Evidence from the initial stage (documentation)

Documentation only, on 29/11/2026. Order reviewed against the user's request;
local links and spec/plan/tasks structure validated. No code, database or runtime
environment changes. Application tests and coverage do not apply to this
documentation stage; they are mandatory for future implementation.

## Implementation update

Shared navigation in WorkspaceSidebar/WorkspaceShell, with seven groups in the
approved order, permission filtering and a separate account/administration area.
Tags stay outside Activities. Care, timer, history, child and account destinations
use Nuxt routes. Reports remain deferred. Test and visual-review evidence is in
[009](../009-nuxt-workspace-migration/tasks.md).

### Calendar navigation — 29/11/2026

Calendar moved immediately after Overview. Order validated by a unit test and
browser inspection; delivery evidence in ../004-medication-calendar/tasks.md.
