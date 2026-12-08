# 008 — Technical Plan

Reference: [specification](spec.md).

## Proposed solution

Extract the navigation definition from CareDashboard into a shared item/group
structure in the order specified. Separate selection of permitted items from
rendering. Reusable sidebar, group and item components must support desktop and
mobile; CareDashboard remains responsible for composing the screen.

Before implementation, map submenus, destinations and permissions in existing
routes. Record which destinations belong to Nuxt and which still need migration.
Do not confuse menu reorganization with delivery of the planned flows.

## Responsibilities and contracts

Presentation consumes metadata and permissions without incorporating care business
rules. Authorization is still required on the server: hiding an item does not
replace Django checks. If API metadata is missing, define a typed Django Ninja
contract under `/api/v2/` before implementing it. Preserve DRF routes and existing
models. No migration is planned for sidebar organization.

Source labels in English and translations in Django catalogs. Reuse icons,
theme tokens and components; avoid duplicate menus per device or theme.

## Future validation

Deterministic unit tests for order, permissions, empty groups, selection and
expansion. Measure all new/changed modules/components, including unexecuted code,
with at least 95% line coverage through `uv run`. Use mocks at HTTP/session
boundaries, keeping navigation logic real.

If a contract changes, add Django integration tests for authentication,
authorization and compatibility. Visually check all affected screens,
desktop/mobile, themes, focus, hover and active states. Record evidence in
[tasks.md](tasks.md). The initial stage validated documents; subsequent implementation
and verification are linked to 009.
