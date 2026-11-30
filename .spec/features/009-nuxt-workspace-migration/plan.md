# 009 — Technical Plan

References: [spec](spec.md), [tasks](tasks.md).

Create an explicit catalog of resources and application services in the dashboard app.
Reuse existing Django ModelForms for validation, invariants, tags,
transactional timer consumption and permissions. The presentation layer projects fields,
values, options, errors and details; typed Ninja routers only validate transport,
session/CSRF, call services and assemble responses. No new schema or migrations.

Frontend: shared components for sidebar/groups, form/field,
list/detail, confirmation, pagination, timers and account. Internal routes
preserve back/forward navigation. Session and API transport in composables,
independent and translated formatting. Semantic tokens for all themes.

Reports remain outside this delivery and retain their current routes. Account/admin
follow existing policies, without expanding privileges. Keys do not appear in
logs, lists or unsolicited responses.

Test units with ORM/network/clock replaced at boundaries, plus integration
with a temporary database for CRUD, transactions, CSRF and actual rules. Separate coverage

> =95%, including unexecuted code. Node builds and tests in Docker on Jatobá;
> backup before rollout, data comparison and visual review across all workflows.

## Projection and reusable controls

ModelForm projection respects `fieldsets`, `layout=choices` and
`layout=advanced`, without inferring presentation solely from the model type.
`ChoiceButtons`, `ToggleChoice`, `DateTimeField` and `TagPicker` centralize the
controls used by `DataForm`/`FormField`. The API provides limits and translations;
the UI preserves accessible native controls, grouping, order and values.

`useTimer` separates clock/synchronization from presentation; `useQuickTimer` is
shared by the add menu and timers page. `ActivityIcon` centralizes the
semantic mapping. Visual review compares classic and new screens, with
evidence recorded separately from unit and integration tests.
