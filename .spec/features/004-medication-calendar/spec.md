# 004 — Medication Calendar and Events

- Status: in implementation; monthly calendar, daily agenda and confirmation available.
- Created on: 2026-11-29.
- Updated on: 2026-11-29.
- Priority: current focus alongside Medication Treatment Tracking.
- Dependencies: [001](../001-ninja-api-foundation/spec.md) for the Ninja API and
  [002](../002-medication-treatment-tracking/spec.md) for treatments, doses and confirmation.
- Implementation authorized; user-created events added to scope on 2026-11-29.
- Consulted baseline: `master`, commit `1638cfb02e2681c5a0c2f24fdf8d20048fda995a`,
  with preexisting local changes.

Related documents: [technical plan](plan.md) and [tasks](tasks.md).

## Problem and objective

The user wants to register a medication, how to administer it, when to give it and until when,
view doses in the calendar and mark which were given, storing the actual
time. The current standalone administration listing does not represent this planning.

This feature adds a calendar to existing medication functionality. Feature 002 owns
the treatment and schedule; the calendar presents and allows acting on the same
doses. There will not be two medication registries or two independent confirmations.

## Expected workflow

1. In **New treatment**, choose the child, enter medication, amount and
   unit, how to administer, frequency/times, start and end or continuous use.
2. Check the dose preview and save. Use **View in calendar** to open the
   corresponding period with child and treatment selected.
3. Open an occurrence and check the scheduled time and instructions.
4. Select **Given now** and confirm, or **Given earlier** and enter date/time.
5. After the server saves, the occurrence becomes **Given**, displaying the actual time.
   Medication history and the Today screen reflect the same update.

Example record, without recommending an administration time:

| Field                  | Illustrative value                   |
| ---------------------- | ------------------------------------ |
| Scheduled              | 11/29, 14:00                         |
| Administered           | 11/29, 14:12                         |
| Recorded in the system | 11/29, 14:15                         |
| Occurrence display     | Given at 14:12 · scheduled for 14:00 |

When using **Given now**, the server fills in the time at confirmation.
If already given, the user enters when it occurred; do not assume the click time
or scheduled time is the actual time of a past administration.

## Current behavior and sources

- [Medication](../../../core/models.py) records a standalone administration in `time`,
  with name, amount/unit, optional interval and notes.
- [MedicationForm](../../../core/forms.py) allows recording the actual time, but
  does not register a treatment with future occurrences and an end date.
- [Listing](../../../core/templates/core/medication_list.html),
  [views](../../../core/views.py) and [card](../../../dashboard/templates/cards/medication_last.html)
  show existing records and the next calculated interval.
- [Feature 002](../002-medication-treatment-tracking/spec.md) plans the treatment,
  dose and reminder domain, not yet implemented.
- [Ninja API](../../../api_v2/api.py) is the planned composition point for new routes.

Inspection of the relevant code did not identify a treatment-dose
calendar. Available calendar icons do not constitute that functionality.

## Confirmed decisions and proposals

Confirmed by the user: improve medication using the existing plan, register
medication/frequency/end/administration method, provide a calendar and mark doses
given with the actual time. Preserve planning before implementation.

Interface proposals: **Month**, **Week**, **Day** and **Agenda** views, starting
with the daily agenda on mobile; child, treatment and status filters;
**Today** and **New treatment** shortcuts. The visual library choice is left for
implementation, without assuming a commercial dependency.

## Requirements

| ID    | Expected behavior                                                                                                                |
| ----- | -------------------------------------------------------------------------------------------------------------------------------- |
| RF-01 | Show occurrences of registered treatments, respecting start, end, frequency and revisions from feature 002.                      |
| RF-02 | Navigate by month, week, day and agenda list; move forward/backward through periods and return to Today.                         |
| RF-03 | Filter by child, treatment and status, retaining filters when opening details and returning.                                     |
| RF-04 | Distinguish scheduled/pending, overdue without confirmation, given, not given and canceled, with text/icon in addition to color. |
| RF-05 | Open details with child, medication, amount/unit, form/route, instructions and occurrence times.                                 |
| RF-06 | Confirm “Given now” using the server clock or “Given earlier” with explicit date/time, using the medication use case.            |
| RF-07 | Show actual time and responsible person after confirmation, preserving scheduled time and recording instant.                     |
| RF-08 | Explicitly record “Not given”, without creating a fictional administration; allow authorized and audited corrections.            |
| RF-09 | Reflect changes made in Today, history or by another caregiver; conflicts must not duplicate doses or silently overwrite data.   |
| RF-10 | Open the calendar from a newly created treatment; retain access to existing standalone records.                                  |
| RF-11 | Respect permissions, session, CSRF, access expiration, time zones and mobile/keyboard use.                                       |
| RF-12 | Query finite windows with pagination, distinguishing loading, error, empty result and incomplete set.                            |

## Source of truth and times

Each dose event corresponds to a `MedicationDose`; confirmation creates/links
a single `Medication`. `taken_at` in API/reads comes from `Medication.time`,
`scheduled_at` from the occurrence and `recorded_at` from the current audit event.
The calendar does not persist an independent “given” boolean.

The event remains anchored to its **scheduled** time, even after late
administration. Details always show both times with full dates when
they fall on different days. Administration history remains sorted by
actual time. This does not generate two calendar events for the same dose.

Old standalone records may appear as **Standalone administration**, at the actual
time, without an invented scheduled time or presumed treatment identification.
A linked administration is represented only by its corresponding dose,
avoiding duplication. Standalone records use the existing editing screen according to
permission; they do not receive actions to confirm again.

The display time zone must be visible and follow the user's preference. The schedule
retains the time zone originally registered in the treatment; changing the view does not
alter planning. Details also show the treatment time zone if different.
The treatment end boundary follows rule 002, `[start_at, end_at)`: the preview
shows the last occurrence to make clear how long doses continue.

## States and interaction

- **Pending:** no outcome; time has not passed yet.
- **Overdue, without confirmation:** pending with scheduled time before the server's
  now. Does not imply the user failed to administer it.
- **Given:** a linked administration exists, with actual date/time.
- **Not given:** explicit user decision, with recording actor/date and optional reason.
- **Canceled:** occurrence removed by treatment revision/termination,
  preserved for consultation, without a confirmation button or pending reminder.

Proposal: the default calendar hides canceled occurrences, with a filter to show them.
Other statuses appear by default; counts respect filters and the window.
Read-only users see details without write actions. Caregivers confirm according to
permission; treatment changes require specific authorization.

Opening an event does not mark it given. Confirmation requires reviewing the child and
selected dose. For a past record, the form requires date/time with
time-zone resolution; rejects future times. Selecting a future occurrence for an
administration already performed requires explicit confirmation of that association, without
suggesting the dose should be given early. The API also validates this acknowledgment.

Disable buttons during submission, reuse the idempotency key after timeout and
show **Given** only after the persisted response. Connection failure retains the
pending-synchronization state and instructs reloading, without claiming offline success.
On conflict, load the current record and indicate who confirmed it and when.

Corrections use version and a new audited action; unchecking a checkbox is not enough to
erase history. The actual time can be corrected without shifting the future schedule.
Receiving or opening a notification does not confirm administration either.

## Navigation and accessibility

Integrate **Today / Calendar / Treatments / History** in the medication section.
In month view, show a daily summary and access to the full list; do not hide excess
doses without indicating “View all”. Week/day show readable times; agenda
provides a simple alternative on mobile and for keyboard navigation.

Do not depend on dragging events, hover or color. Do not offer dragging to change
times, as that would alter the schedule. Allow operation through buttons, retain focus when
closing details and announce confirmation/errors without reading the entire grid again.
Source strings in English and translations in the pt-BR catalog.

Switching periods quickly must discard old query responses. On regaining
focus, reload data and server time. A concurrent update
on another screen must not allow a stale confirmation to overwrite the saved state.

## Acceptance criteria

- [ ] CA-01 (RF-01/10): creating a treatment with frequency and end shows exactly
      its occurrences in the calendar; no dose is created after the end boundary.
- [ ] CA-02 (RF-02/03/12): switching periods/views preserves filters; all doses
      in the window are accessible, including days with many occurrences.
- [ ] CA-03 (RF-04/05): overdue pending differs from not given; details show
      instructions from the correct revision and opening never confirms automatically.
- [ ] CA-04 (RF-06/07): “Given now” saves server time; “Given earlier” retains
      14:00 scheduled, 14:12 administered and 14:15 recorded, without changing subsequent doses.
- [ ] CA-05 (RF-08/09): repeating requests or confirming in two tabs/by two caregivers
      does not duplicate `Medication`; correction is audited and conflict shows current state.
- [ ] CA-06 (RF-01/07/10): next-day confirmation preserves the original occurrence;
      standalone administrations appear without duplicating linked ones.
- [ ] CA-07 (RF-11): different time zones, midnight and local-time transitions
      produce correct windows/times; future administration date/time is rejected.
- [ ] CA-08 (RF-09/11/12): no network, expired session, denied permission and out-of-order
      responses do not show false confirmation or data from another query.
- [ ] CA-09 (RF-02/11): calendar/agenda work on mobile, keyboard and in pt-BR;
      filters, legends and actions have accessible names.
- [ ] CA-10: unit tests cover at least 95% of new/changed Python and JS lines,
      separately from integration/E2E; medication/Ninja/DRF regressions pass through uv.

## Outside initial scope

Google Calendar/Outlook
synchronization, iCalendar export, prescription drag-and-drop, bulk administration,
automatic offline confirmation, clinical recommendations and creating another reminder
schedule. Feature 003 countdowns remain in their own section.

## Decisions and outstanding items

| Date       | Item                                                                                   | Status                                            |
| ---------- | -------------------------------------------------------------------------------------- | ------------------------------------------------- |
| 2026-11-29 | Medication, frequency, until when, how to administer and confirmation with actual time | Requested by the user                             |
| 2026-11-29 | Share schedule and confirmation from feature 002                                       | Technical decision to preserve consistency        |
| 2026-11-29 | Month/week/day/agenda, filters and standalone records                                  | Interface proposal detailed in this specification |
| 2026-11-29 | Visual library, operational window limit and pagination                                | Define during implementation                      |

## Outcome of this stage

Feature specified and medication plan updated. No calendar, model,
migration, endpoint or dose confirmation was implemented or deployed.

## Calendar events — extension requested on 2026-11-29

The calendar also includes user-created events: medical appointments,
tests, follow-ups or other appointments. Appointment type is unrestricted; do not limit
creation to medical events. This extension supersedes the previous exclusion of
appointments from scope and keeps medication implementation in progress.

### Proposed creation and use

- **New event** button accessible in the calendar, next to New treatment.
- Child, required title, start with date/time and time zone; optional end,
  after start. Optional location and notes.
- Example: Pediatric appointment, selected child, December 5 at 14:00, location and notes.
- Create, view, edit, reschedule and cancel events. Cancellation does not erase
  history and is identified; canceled events may be hidden by a filter.
- View events and doses in the same month/week/day/agenda views, with an
  **All / Doses / Events** filter, in addition to the child filter.
- Simultaneous events remain accessible; events crossing midnight
  appear on the corresponding days, retaining a single identity.
- An event without an end appears as a point-in-time appointment, without invented duration.
- Appointment details show location, time and notes and offer Edit/Cancel.
  Medication actions (Given now/Not given) appear only for doses.
- Creating an appointment does not create a `Medication` administration, treatment or dose.
  Rescheduling/canceling an appointment does not modify the medication schedule.
- Reusable Nuxt components, semantic icons and all text translated,
  including validation, filters, accessible labels and empty states.

Title, location and notes are user data and are not automatically translated.
The API requires event view/create/change permissions and child lookup;
dose visibility continues using medication permissions. Do not automatically
grant new privileges to existing users.

### Additional criteria

- [ ] CA-11: creating a medical appointment and another event type shows both in the correct
      period and child, without creating `Medication` or `MedicationDose`.
- [ ] CA-12: editing/rescheduling/canceling an event changes only the appointment;
      preserve doses, medication history and simultaneous events.
- [ ] CA-13: type/child filters and navigation preserve context; optional
      end, midnight and time zones are handled without event duplication.
- [ ] CA-14: permissions, edit conflicts, validation, translations and mobile layout
      are verified, with at least 95% unit coverage of changed code.

Recurrence, all-day events and appointment-specific reminders have not yet
been defined. Web Push already planned for doses remains in medication
scope; do not assume automatic subscription to appointment notifications.

## Upcoming care — incremental delivery

Request dated 2026-11-29: Overview shows events and doses for the next three
days. Adopted window: [now, now + 72 hours), calculated on the server. The child
selector filters both lists; without a selection, it includes accessible children.
Items sorted by time, with name, child, localized date/time and details.
Refresh on child change, dashboard refresh, regaining focus and every minute.
History remains separate: standalone records do not become treatments.

Implemented: event creation/editing/cancellation (title, child, start,
optional end, location and notes), treatment creation/editing/termination
(name, amount/unit, instructions, start/end, interval OR daily times
and time zone), menus and quick add in the Nuxt interface. Forms reuse
existing child, date/time and choice-button controls.

The listing shows calculated forecasts, not confirmation of administration. Administration
confirmation, outcome persistence/audit, preview before saving, push
notifications and monthly/weekly/daily grids still belong to pending stages of 002/004.
Event creation in this increment uses the shared editor and dedicated permissions
plus core.view_child; concurrent version control has not yet been delivered.
Do not mark the feature complete based on the 72-hour summary.

## Calendar and dose confirmation — current decisions as of 2026-11-29

- Calendar is immediately after Overview in the sidebar, with a six-week monthly
  grid, previous/next/Today navigation and a complete agenda for the selected day.
  Shows actual events and treatment doses; neighboring days outside the month are also loaded.
- An event with duration appears on every day it spans, with an exclusive end.
  Child filter, dates in the active time zone and permissions are applied server-side.
- Overview: events remain within the next 72h; medications now show
  only the current local day, including earlier doses not yet recorded.
- Medications: upcoming three-local-day agenda, New treatment, access to
  treatments and History tab. Remove the old standalone-record block/shortcut;
  keep old records in history and preserve legacy endpoints.
- Each dose shows Given now / Given earlier, both in the calendar and in
  medication lists and Overview. Confirmation saves actual time in Medication,
  links it to the scheduled occurrence, records responsible person/instant and shows Given.
- Early administration is identified in the confirmation form and requires
  explicit intent in the contract; never accept a future actual time. Confirming a
  dose does not reschedule subsequent doses. After timeout, retry reuses the same key.
- Duplicate confirmation or changed treatment causes a conflict; does not overwrite
  the record. Ending/editing treatment does not remove existing confirmations
  from the calendar projection. Deletion of linked records is protected.
- Photo, name and birth date move to the shared child selector at the top;
  remove the duplicate Overview card. Retain access to the profile in the selector.

This delivery includes month and daily agenda, not a weekly grid, Not given outcome,
audited outcome corrections, complete prescription revision or push.
These items remain pending in the specifications; they are not an implicit requirement
for considering the interface changes requested in this round fulfilled.
