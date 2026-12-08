# 002 — Medication Treatment Tracking

- Status: in implementation.
- Created: 2026-11-29.
- Updated: 2026-11-29.
- Priority: current focus alongside [Medication Calendar](../004-medication-calendar/spec.md); Countdown Activities remains planned.
- Dependency: `001-ninja-api-foundation`, technical foundation already created.
- Implementation authorized on 2026-11-29; earlier planning retained as history.

Documents: [technical plan](plan.md) and [tasks](tasks.md).

## Objective

Extend Baby Buddy's existing medication feature to register a treatment, generate
its scheduled doses, track administration on the calendar and send Web Push
reminders, including when the page is closed. Registration captures the medicine,
quantity/unit, administration instructions, frequency, start and end of treatment.
The calendar is specified in feature [004](../004-medication-calendar/spec.md).

The system organizes the instructions entered. It does not calculate prescriptions,
convert concentration into a dose, recommend making up doses or reschedule doses
because of delays. Changes to instructions require explicit action by an authorized user.

## Existing functionality

`core.Medication` represents an administration that has already occurred: child,
name, quantity (`dosage`), unit, time, optional interval and notes. The current
`next_dose_time` adds the interval to the actual recorded time; it does not
represent a complete treatment schedule.

A form, listing, DRF API, dashboard card, reports and import/export already exist.
The new feature must reuse these records, avoiding a second history of doses taken.

Local sources:

- [Existing model](../../../core/models.py), `Medication` class.
- [Form](../../../core/forms.py), `MedicationForm` class.
- [Views](../../../core/views.py) and [routes](../../../core/urls.py).
- [DRF serializer](../../../api/serializers.py), `MedicationSerializer` class.
- [Card](../../../dashboard/templates/cards/medication_last.html).
- [Reports](../../../reports/graphs/medication_frequency.py).
- [Caregiver permissions](../../../core/apps.py).

In the current interface, access is through **Activities → Medication**, at
`/medication/`, with creation at `/medication/add/`. Navigation depends on
permissions. The [pt-BR catalog](../../../locale/pt_BR/LC_MESSAGES/django.po)
contains incomplete medication translations or entries marked `fuzzy`; reviewing
these entries is part of this feature. Local code does not establish which
version is installed in the user's environment.

## Confirmed decisions

- Plan first; do not implement at this stage.
- Use existing medication functionality as the foundation, preserving history.
- Register medicine, frequency, end and administration instructions, and display
  doses on the calendar with individual confirmation and actual administration time.
- Send browser/mobile reminders through Web Push, even with the page closed.
- New endpoints use Django Ninja at `/api/v2/`; existing DRF remains.
- Code and feature names in English; interface translatable into pt-BR.
- Clean architecture with Django patterns, commands through uv and at least 95%
  unit coverage of new or changed code.

## Requirements

| ID    | Expected behavior                                                                                                                                              |
| ----- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| RF-01 | Associate the treatment with an existing child, retaining Baby Buddy's context.                                                                                |
| RF-02 | Register name, supplied dosage/concentration, quantity and unit per administration, form/route and instructions.                                               |
| RF-03 | Choose exactly one frequency: an interval in hours or specific daily times.                                                                                    |
| RF-04 | Specify the start date, time and treatment time zone.                                                                                                          |
| RF-05 | Choose a fixed duration with an explicit end, or ongoing use without an end date.                                                                              |
| RF-06 | Automatically generate the schedule and show a preview before saving.                                                                                          |
| RF-07 | Display today's doses, overdue doses still pending and the next scheduled time.                                                                                |
| RF-08 | Record each dose as taken or not taken, with user, recording time and actual time when taken.                                                                  |
| RF-09 | Identify lateness without treating absence of a record as confirmation of non-administration.                                                                  |
| RF-10 | Display progress, counts and remaining time for finite treatments; use period-based indicators for ongoing use.                                                |
| RF-11 | Send Web Push at scheduled times to subscribed, authorized users/devices.                                                                                      |
| RF-12 | Maintain a clean, responsive, accessible interface integrated into the existing medication menu.                                                               |
| RF-13 | Preserve history and original instructions when a dose is late, not taken or corrected.                                                                        |
| RF-14 | Reuse `Medication` for doses taken, without duplicates in reports or history.                                                                                  |
| RF-15 | Expose treatments and doses to Medication Calendar, retaining a single schedule and a single outcome per occurrence.                                           |
| RF-16 | When confirming “Give now”, record server time; allow “Already given” with an entered date/time, keeping scheduled, administered and recording times separate. |

## Registration and validation

- Prescribed dosage/concentration can be recorded as text, such as packaging
  information. Quantity per administration is a positive decimal with an explicit
  unit. These are distinct pieces of information, without automatic conversion.
- Quantity/unit must match the dose actually recorded. Do not assume units or
  convert between `mg`, `ml`, drops and tablets.
- Form/route and instructions are supplied by the user, without generated recommendations.
- Interval frequency accepts a positive number of hours with precision defined
  in minutes. The interface shows the effective interval before confirmation.
- Specific times are a nonempty list without duplicates, in the treatment time zone.
- Finite treatment requires `end_at > start_at`; ongoing treatment has no `end_at`.
- The initial proposal uses an explicit end date and time. A shortcut based on a
  number of days should only be included with the end rule visible in the preview.
- A start in the past is allowed, but does not mark retrospective doses as taken
  or trigger a sequence of old reminders when registration is completed.

## Schedule and dose states

The following rules are proposed behavior for implementation.

- Intervals: `start_at + n × interval`, using elapsed time in UTC. The first
  occurrence is the entered start; subsequent occurrences do not depend on the
  actual time of the previous dose.
- Specific times: generate the selected local times from the start, without
  inserting earlier doses. The end boundary is exclusive: `[start_at, end_at)`.
- The time zone is stored on the treatment. Changing user preferences or opening
  another device does not change the schedule. Display the time zone and date unambiguously.
- Local times that are ambiguous or nonexistent because of time-zone/daylight-saving
  changes require explicit resolution; do not silently shift a dose. The system
  must identify the occurrence requiring review.
- Generate occurrences idempotently, including after process restarts or repeated
  schedule queries. Ongoing treatments use a finite rolling window.
- `pending`: dose has no record yet; `taken`: a linked administration exists;
  `not_taken`: the user explicitly recorded that it was not taken.
- `overdue` is a calculated condition: a pending dose with `scheduled_at < now`.
  It does not mean `not_taken`. Canceled occurrences receive no reminders.
- Taking a late dose records the actual time, preserving the scheduled time and
  subsequent doses. Do not create compensation, an extra dose or an interval change.
- Not taken may have an optional reason. Corrections are explicit, authorized and
  audited. No optimistic update may hide a persistence error.
- Double taps, repeated requests or two simultaneous caregivers must not create
  two administrations for the same occurrence. Distinct conflicts are reported.
- Ending a treatment stops only future occurrences still pending; it does not
  delete doses taken or not taken.

## Confirmation and actual administration time

The scheduled time (`scheduled_at`) belongs to the schedule occurrence. The actual
time (`taken_at`) is the linked administration's `Medication.time`. The recording
time (`recorded_at`) is generated by the server in the audit trail; do not confuse
the three. Do not duplicate `taken_at` as an independently editable administration field.

Proposed confirmation flow, both in Today and on the calendar:

1. Open the dose and check child, medicine, quantity/unit, scheduled time and
   instructions from the corresponding revision.
2. **Give now:** following explicit confirmation, the server sets `Medication.time`
   to its current time. Opening the dialog or notification does not confirm the dose.
3. **Already given:** enter the actual date, time and time zone; reject a future,
   missing, ambiguous or nonexistent local time without resolution. Do not silently
   substitute the scheduled time for the actual time.
4. Save administration, link and audit atomically and return the time actually
   persisted. Update Today, calendar, history and next reminder.

Recording-only example: scheduled **14:00**, administered **14:12**, recorded
**14:15**. These values remain distinct; subsequent scheduled times remain as
registered. No recommendation to give a dose early, late or as compensation is
inferred. Early confirmation requires explicitly reviewing the selected occurrence;
the application records the supplied information without directing care.

“Give now” receives an action idempotency key: retrying after a timeout returns
the first record and its time, without recording another “now”. Two caregivers
with different actions receive the current state and a conflict when attempting
to resolve the same dose. Later correction requires permission, a version and
an audit trail.

**Not given** is an explicit choice, without `taken_at` or a fictional `Medication`.
Not confirming leaves the dose pending, potentially overdue. Recording a dose
as taken the next day preserves its original occurrence; store the full date,
not only the time.

## Progress and next scheduled time

For a finite treatment, display separately: taken, not-taken, pending and overdue
doses, plus the scheduled total. Administration progress is
`taken_count / planned_count × 100`; not-taken doses do not count as taken.
When the period ends, do not artificially fill progress to 100%. A schedule
without valid occurrences must be rejected for finite treatment registration.

Remaining time: show the end date/time and the positive difference until the end.
If shown in days, round 24-hour blocks upward and state this in the label/help;
on the last day, also show hours remaining. After the end, remaining time is zero.
Before the start, show “Not started”.

Ongoing use has no global percentage or remaining days: show “Ongoing use” and
counts for the selected period. “Next dose” is the first future pending occurrence;
overdue doses appear in their own section. If no future occurrence exists, show
“No future dose scheduled”, even if overdue doses remain.

## Existing history and changes

Marking an occurrence as taken creates exactly one linked `core.Medication`, in
the same transaction as confirmation. Existing history, card and reports therefore
continue to see the administration. Pending or not-taken doses do not create this record.

Older standalone records remain valid. Do not infer treatments from the medicine
name or automatically link old administrations. Do not populate `next_dose_interval`
with an inferred prescription: the next time for scheduled treatments comes from
the schedule, not `taken_at + interval`.

Editing or deleting a linked administration, including through a form, DRF, admin
or import, must keep the schedule consistent and record the correction. Changing
the administration does not change the prescription. Deleting the administration
removes confirmation that the dose was taken, leaving the occurrence pending
until a new explicit decision.

Changes to instructions/schedule create a revision with an explicit effective
period; historical occurrences and their instructions are preserved. The preview
identifies future occurrences that will be replaced. Never automatically recalculate the past.

## Proposed interface

Integrate the existing medication section with four areas: **Today**, **Calendar**,
**Treatments** and **History**. Calendar presentation and navigation belong to
[feature 004](../004-medication-calendar/spec.md). Keep access to standalone
recording and make “New treatment” visible.

Registration has three short steps: medicine and instructions; frequency and
duration; schedule preview and reminders. The current child may be preselected
but remains visible.

“Today” lists doses by time, with name, quantity/unit, route and status. Highlight
overdue doses with text and an icon as well as color. “Give now”, “Already given”
and “Not given” remain accessible on mobile, with dose review before saving.
After saving the treatment, offer “View on calendar”, opening its start while
retaining child and treatment filters.

Do not depend on hover or color to communicate state. Provide keyboard support,
screen readers, visible focus, field messages, empty lists, loading, conflicts
and connection failures. Use cards without horizontal scrolling on narrow screens.
Do not confirm offline doses as though they were saved on the server.

## Confirmed reminders: Web Push

The user opts into reminders per treatment and device. Browser permission is
requested after an explicit action, with clear authorized, denied, unavailable
or expired-subscription states. Do not send to all caregivers by default.

A server process schedules delivery; the service worker receives and displays the
notification independently of an open page. Production requires HTTPS. On iPhone/iPad,
the flow must explain home-screen installation when required by the environment.
Sources: [Push API](https://developer.mozilla.org/en-US/docs/Web/API/Push_API) and
[WebKit](https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/).

Notifications use generic text by default, without the child name, medicine or
dosage on the lock screen. Tapping opens the dose in the system and requires a
valid session. Do not record “taken” upon notification receipt, opening or delivery.

Revalidate the pending dose, active treatment, consent and user access before
sending. Stop sending to inactive or expired accounts. Resolved doses and
superseded occurrences must not remain queued.

Temporary failures may cause bounded retries. Avoid duplicates per dose/device;
do not promise exactly-once delivery. A validity window prevents old notifications
from appearing as though they were timely. Overdue doses remain visible in the
system even after their reminder expires.

Exact display time on the device cannot be guaranteed: connectivity, permissions
and operating-system policies interfere. The implementation must measure scheduler
lateness and distinguish provider acceptance from display/read events.

## Proposed permissions

Retain the current instance-wide scope for children without inventing family
isolation. Read-only accounts only query authorized data. Caregivers may view
treatments and record doses according to permissions, but do not automatically
receive permission to change instructions or end treatments. Administrators manage
those permissions. Each user manages only their own push subscriptions.

## Acceptance criteria

- [ ] CA-01: valid registration persists all fields and shows a consistent preview; invalid data does not create a partial treatment.
- [ ] CA-02: intervals and fixed times generate correct occurrences without duplicates, respecting start, end and time zone.
- [ ] CA-03: Today, overdue doses and next dose remain consistent across midnight.
- [ ] CA-04: taken creates one `Medication` record; not taken creates no administration; retries and concurrency do not duplicate records.
- [ ] CA-05: recording lateness or not taken leaves subsequent times and all instructions intact.
- [ ] CA-06: finite progress and ongoing use follow their rules, including after the end and corrections.
- [ ] CA-07: editing/deleting a linked record through existing paths does not leave a conflicting schedule confirmation.
- [ ] CA-08: a compatible authorized browser receives Web Push with the page closed; denying permission does not prevent tracking.
- [ ] CA-09: restart, temporary failure, expired subscription and two worker instances do not cause uncontrolled delivery or false confirmations.
- [ ] CA-10: read-only, caregiver, administrative and expired-account permissions are respected in the UI, API and delivery.
- [ ] CA-11: the interface works on mobile and desktop, with keyboard support, clear messages and corrected medication translations.
- [ ] CA-12: unit tests with mocks/fakes cover at least 95% of new/changed code; integration and regression tests pass separately through uv.
- [ ] CA-13 (RF-15): registering a treatment makes its doses available to the calendar
      without creating another schedule; confirmation on any screen updates the same record.
- [ ] CA-14 (RF-16): scheduled 14:00, administered 14:12 and recorded 14:15 remain
      distinct; repeated “Give now” retains the original time, and an entered future
      time is rejected without partial persistence.

## Outside initial scope

Automatic prescriptions, drug interactions, clinical dose calculation, inventory,
digital prescriptions, WhatsApp/SMS/email, a native application and automatic
offline administration. Pauses, tapering and variable-dose schedules require their own specification.

## Items to confirm before deployment

- Actual browsers/devices and the installation's HTTPS address.
- How to run the scheduler continuously and store VAPID keys.
- Reminder validity/retry window and operational delivery-latency target.
- Final permission matrix and units beyond those already supported.

These points do not prevent planning, but must be resolved before implementation
and operational delivery can be considered complete.

## Outcome of this stage

Specification and plan recorded. No functional code, migration, notification
service or interface change was implemented at this stage.

## Interval units — 29/11/2026

During creation and editing, enter the interval value and choose **Minutes** or
**Hours** using radio buttons. Hours is the initial choice for new treatments.
Accept fractional hours when they equal whole minutes (1.5 h = 90 min).
Existing intervals divisible by 60 are displayed in hours; others remain in
minutes. Changing the unit applies the new unit to the entered value.
Persistence and generation continue using interval_minutes; no data migration.
Daily times remain an alternative to intervals, with both disallowed together.

## Optional treatment instructions — 29/11/2026

Usage instructions are optional during creation and editing. Missing or empty
text does not prevent saving a valid treatment. Existing instructions are preserved.
The dose summary does not include an empty separator when instructions are absent.
