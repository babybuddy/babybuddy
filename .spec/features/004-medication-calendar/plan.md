# 004 — Technical Plan

Reference: [Medication Calendar](spec.md).

## Solution and responsibilities

The calendar presents and queries the medication domain from
[feature 002](../002-medication-treatment-tracking/plan.md). Do not persist copies of doses or their states in a calendar model.
User-created events use a separate entity as described in the extension below. A read
projection assembles events from `MedicationDose` and standalone administrations.

| Layer                                       | Proposed responsibility                                                                    |
| ------------------------------------------- | ------------------------------------------------------------------------------------------ |
| `core/medications/domain/`                  | Schedule and outcome rules already in plan 002; testable windows and instant conversions   |
| `core/medications/application/`             | Authorized queries, bounded materialization and shared confirmation                        |
| `core/medications/infrastructure/`          | ORM queries, filters, pagination, joins and exclusion of already-linked standalone records |
| `api_v2/medication_calendar.py` and schemas | Typed calendar projection under `/api/v2/`                                                 |
| Medication views/templates                  | Protected page, filters, details and forms                                                 |
| `core/static_src/`                          | Calendar/agenda rendering, navigation and outcome submission                               |

Dependencies: views/routers → use cases → rules; ORM and clock adapters
at explicit boundaries. The visual library, if used, only receives events and
returns intentions; it does not calculate prescriptions or determine the saved time.

## Queries and consistency

Accept window `[from, to)`, IANA display time zone, child, treatment, status
and cursor. Propose an initial limit of 62 days per request to cover monthly grids;
validate the limit before querying/generating and allow navigation without limiting the total
treatment duration. Reject inverted windows, invalid time zones and unauthorized filters.

Convert local day boundaries to UTC instants separately; a day is not
necessarily a 24-hour block. Sort stably by instant and
event identity. Do not consider only the day number or time without date/time zone.

Ensure idempotent materialization of occurrences in the window through 002 after
authorizing access. The internal operation uses the shared generator and constraints;
it does not record administration or send push notifications when someone browses. If unavailable, return
a clear error; do not return an empty month as if the schedule did not exist. Reads must
reflect a coherent revision; concurrent changes require controlled refresh/retry.

Project each dose by its scheduled time. Include treatment/revision snapshots,
derived status, actual time of the linked administration, audit and version.
Standalone projections have a distinct type and ID and only the actual time. Exclude every
`Medication` already linked to an occurrence from standalone queries, even if the
actual time falls in another window. Existing history remains the complete view
by administration date; the calendar organizes doses by their scheduled time.

Paginate without silent truncation. A month may load daily summaries and fetch
a day's list when opened; explicitly indicate pagination and completeness. Totals
must use the same filters and status criteria, without hiding unloaded
records. If the set changes during pagination, restart the read instead of
mixing revisions as though they were a consistent snapshot. Do not use cache as the source of truth.

## Proposed Ninja contract

Composition in `api_v2/api.py`, `/api/v2/` prefix, `api-v2` namespace and Django session.
All data endpoints require authentication, medication read permission
and unexpired access. Preserve DRF routes under `/api/`.

| Method and relative path             | Responsibility                                                        |
| ------------------------------------ | --------------------------------------------------------------------- |
| `GET medication-calendar/`           | Window events and counts, filters, cursor, time zone and `server_now` |
| `GET medication-doses/{id}/`         | Occurrence detail, reused from 002                                    |
| `PUT medication-doses/{id}/outcome/` | Confirm/correct outcome, reused from 002                              |

Proposed read event: typed `id` (`dose:<id>` or `administration:<id>`),
`kind`, child, treatment/revision when present, `scheduled_at`, `taken_at`,
`recorded_at`, name, amount/unit, form/route, instructions, status, responsible person,
version and allowed actions. Expose only what is necessary; actual authorization stays
in the backend, even if the UI hides actions. Do not return credentials or push data.

Respond with ISO 8601 dates and offsets; the client does not supply the actor or `recorded_at`.
Errors 401/403/404/409/422 follow the domain. Canceling an occurrence through a treatment
revision differs from marking it not given; keep the operations separate.

## Confirm without duplication

When opening details, fetch current state and version. For **Given now**, send
`outcome=taken`, `time_mode=now`, idempotency key and version; no browser-clock
time determines the record. **Given earlier** sends
`time_mode=explicit` and a datetime with an offset. Confirmation of association with a future
occurrence, when applicable, must be explicit and also validated in the use case.

Use the same confirmation service as 002: one transaction creates `Medication`,
links the occurrence and records the audit. A retry with the same key returns the original
time. Different concurrent actions require reassessing the current version, without
silently overwriting another caregiver's time.

The frontend retains the key on retry while the result is unknown. Only the
persisted response updates the event to given. A 409 reloads the detail; a
network error offers lookup/retry, without offline confirmation. Never automatically repeat
“Given now” with another key after a timeout. Do not change subsequent doses.

Updates through Today, legacy/admin/import and calendar must follow the
consistency defined in 002. Reload the window and detail after mutation; on returning
to focus and through moderate polling, fetch current versions. Handle old responses
with cancellation/query identifiers, preserving current filters.

## UI, integration and library

Add a web route and Calendar entry in the medication section. Integrate the
View in calendar button with treatment creation. Preserve the standalone form and its
route; do not require converting old history to use the calendar.

Choose a library only after checking JS/Bootstrap compatibility,
license, month/week/day, keyboard, mobile and i18n support. A simple agenda
alternative must work even when the grid is unsuitable. Do not select
a paid dependency or install a package during this documentation stage.

The visual component consumes typed timestamps and translated labels; all
source text in English, with pt-BR in catalogs. Status messages do not
depend on color alone. Focus returns to the event when closing details; confirmation and errors
are announced without turning the entire grid into a noisy live region. Disable dragging
and resizing to avoid accidentally rescheduling treatments.

Respect `SUB_PATH`, use Django-resolved URLs and retain CSRF for mutations.
Do not store medication responses in public/service-worker cache. Reminders
remain under 002 and infrastructure shared with 003; browsing the calendar
does not create another worker or notification mechanism.

## Impact and sequence

1. Deliver treatment, occurrence and confirmation contracts from 002, with all three
   times and idempotency; preserve current records.
2. Implement calendar query/projection and unit tests with repository/clock fakes.
3. Create a Ninja endpoint and authentication/permission/contract tests.
4. Implement navigation, views, filters and detail, with deterministic JS tests.
5. Integrate shared confirmation/correction and concurrent scenarios.
6. Localize, validate mobile/keyboard, rebuild static files and run regressions.

There is no new events table in this proposal. Additional indexes/queries must
be justified and migrated if necessary. Legacy history, reports and exports
continue reading `Medication`; the projection does not create new exports or
webhooks. Disabling the page allows reverting presentation without deleting treatments.

## Validation and coverage

Python unit tests: actual generator with a fixed clock, fakes at database boundaries;
boundaries/time zones, filters, pagination, snapshots, status, projected joins and deduplication
of standalone/linked records. Test lightweight routers/schemas, authorization and error mapping
without replacing the rules under test. Tests with the real ORM belong in the integration suite.

JS unit tests: DOM, network, clock and visual library replaced at boundaries;
validate navigation, filters, local window, summary/full listing, three times,
submission and retry with the same key, conflict, offline, out-of-order responses and focus.
Explicitly cover the form that rejects future times and now mode without client time.

Expand `.coveragerc.unit` and JS scope: all new files and changed lines,
including code not imported by tests. Python and JS must each reach 95%
unit line coverage. Record actual commands through `uv run`,
percentages, files and exclusions in `tasks.md`; do not use integration/E2E tests
or Ninja foundation coverage to meet this feature's target.

Integration: confirmation transaction/constraints, multiple caregivers, UTC/local,
schedule revisions, window generation, Django session/CSRF/expired access and no
duplication in `Medication`. Test SQLite and PostgreSQL across 002/004.
Regressions: legacy form/DRF, dashboard, reports, timeline and Ninja foundation.

Manual/E2E validation: treatment in a test environment, view month/week/day/agenda,
confirm now and record a past administration, check actual time in
history, switch time zones, regain focus and test keyboard/mobile. No new
push transport is required to finish presentation, but the complete treatment
workflow retains the push criteria from 002.

## Risks and outstanding items

- 002 is still in planning: do not present the calendar as usable before
  delivering schedule and confirmation contracts.
- Validate library choice and license during implementation.
- Confirm query limits, maximum volume and background refresh.
- Test actual-time information across different days and time zones.
- Do not implement clinical frequency changes based on recorded lateness.

## Update: Nuxt frontend

Migration 009 must design Medications around Today, Calendar, Treatments and
History, with reusable Vue components and Ninja contracts. This direction
supersedes the Django/Bootstrap template proposals above. Standalone recording is
preserved as a secondary action; it will not be the only medication screen. The user
authorized starting medication improvements during the migration on 2026-11-29.

## Calendar event integration

Add `CalendarEvent` for user-created appointments: child, title, start,
optional end, IANA time zone, location, notes, cancellation, creator, audit dates
and edit version. Additive migration, without converting old records. Constraint
requiring end after start; field/time-zone validation in the use case.

HTTP/ORM-independent rules in the domain; use cases coordinate authorization,
validation and transactional writes. Use version to reject concurrent edits
with 409. Django ORM persists events; typed Ninja routers under `/api/v2/calendar-events/`
expose list/create, detail/edit and cancellation with session/CSRF. Legacy
endpoints remain intact. Dedicated permissions and unexpired access are required.

The combined calendar projection merges three sources with discriminated IDs:
`dose:<id>`, `administration:<id>` and `event:<id>`. Each source retains its own
use cases and permissions. Event queries consider interval intersection
with the window and treat a start without an end as a point. Apply filters and pagination
without hiding results; never expose doses based only on event permission.

Reuse period navigation, cards, detail and date/time fields in Nuxt;
separate the appointment form from dose confirmation. Data sources are
adapted to a typed presentation union. Canceling an event does not call the service
that ends treatments. Do not implement drag-and-drop without a specific definition.

Test validation, intersection, filters, discrimination, authorization and
concurrency units with mocked boundaries, plus ORM/constraints/CSRF integration and
desktop/mobile light/dark interfaces. Require >=95% line coverage for all new
Python/TypeScript code; record uv run commands and evidence when implemented.

## Incremental Upcoming care implementation

The additive Django app `careplans` stores CalendarEvent and MedicationTreatment.
The shared catalog provides forms and authenticated Ninja CRUD at
`/api/v2/workspace/resources/events/` and `treatments/`. Requires dedicated permissions
for each action and child reading. Does not modify DRF endpoints or old tables.

`careplans.queries.upcoming` applies a 72-hour window, authorization and filters;
reuses the pure schedule generator in `core.medications.domain.schedule`.
Reading doses also requires core.view_medication. Cancellations are filtered out.
Schedule/time-zone errors return translated validation, without inventing times.
`GET /api/v2/upcoming/` has a typed Ninja schema and Django session.
`UpcomingCare.vue` reuses AsyncState, useResource, useAutoRefresh and ActivityIcon;
CareOverview integrates the component without coupling rendering to schedule rules.
New migrations are additive; deployment only to babybuddy-test after backup.

## Calendar and dose confirmation — implementation

careplans.queries reuses the authorized projection to assemble 42 days in the active
Django time zone; GET /api/v2/calendar/ accepts year/month/child. GET /upcoming/ retains
events within 72h and limits doses to the local day; dose_days=3 serves the Medications page.
Confirmed doses are projected from Medication, regardless of the current revision
or treatment termination.

DoseAdministration is an additive table with a unique scheduled occurrence per
treatment/time, unique UUID key, protected link to Medication, actor and
recording instant. confirm_dose is transactional, locks the treatment, validates
permissions, prescription signature, schedule membership and actual time,
creates Medication and the link together. The signature normalizes amount; changes
to child, dose, instructions or schedule invalidate the old projection. A retry
with the same key/actor/mode/time returns the original record. Conflicts return
409; validation returns 422. POST /treatments/{id}/confirm/ uses Ninja, session and CSRF.

Nuxt: CalendarWorkspace coordinates the query; CalendarMonthGrid renders days;
AgendaEntry and DoseConfirmation are reused across all three surfaces. Dates,
permissions and state come from the backend. Mutation retains the UUID during retry, does not
confirm offline; polling pauses while the form is open. MedicationWorkspace separates
agenda and history without new standalone record creation. ChildSelector and ChildIdentity
share photo/name/birth date and use native disclosure/button controls,
Escape, outside click and returning focus. Styles use semantic tokens.

SQLite validates local integration; transactional guarantees and constraints are exercised
with the ORM, while unit tests isolate boundaries. Do not claim concurrent testing
on PostgreSQL: that platform was not run in this round.
