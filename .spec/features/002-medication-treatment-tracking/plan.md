# 002 — Technical Plan

Reference: [Medication Treatment Tracking](spec.md).

## Evolution of the existing module

Keep `core.Medication` as the canonical administration record. Add treatment,
schedule revisions and scheduled occurrences to the existing domain. Reuse Baby
Buddy templates, navigation, Django permissions and reports. Do not create an
independent application with a separate medication history.

Suggested organization, to validate during implementation:

| Location                                    | Responsibility                                                   |
| ------------------------------------------- | ---------------------------------------------------------------- |
| `core/models.py` and migrations             | New ORM entities and link to `Medication`                        |
| `core/medications/domain/`                  | Pure schedule, state and progress calculations, without HTTP/ORM |
| `core/medications/application/`             | Use cases, authorization and transaction coordination            |
| `core/medications/infrastructure/`          | Queries, persistence, reminder queue and Web Push adapter        |
| `api_v2/medications.py` and schemas         | Typed Ninja routers calling the use cases                        |
| `core/forms.py`, views and templates        | Interface integrated into the existing module                    |
| `core/management/commands/`                 | Periodic generation and dispatch command                         |
| `babybuddy/static_src/` and collected files | Push subscription, service worker and interface interaction      |

Main dependency: presentation → application → domain rules. Infrastructure
implements the access points required by the use cases. Use Django ORM and
transactions where needed, without generic wrappers or interfaces with no practical
purpose. Do not perform network delivery in `save()` or model signals.

## Proposed data model

| Entity                         | Data and invariants                                                                                                                                                |
| ------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `MedicationTreatment`          | Child, status, creator and audit dates; stable treatment identity                                                                                                  |
| `MedicationScheduleRevision`   | Name, supplied dosage, decimal quantity/unit, route, instructions, frequency, times, start/end, time zone and effective period; preserve revisions used in history |
| `MedicationDose`               | Treatment/revision, scheduled time, explicit outcome and optional unique link to `Medication`; occurrence uniqueness                                               |
| `MedicationDoseEvent`          | Corrections and transitions with user, timestamp and previous/new values; audit history                                                                            |
| `PushSubscription`             | User, endpoint, public subscription keys, device and state; never expose another user's subscription                                                               |
| `MedicationReminderPreference` | Opt-in per user, treatment and device                                                                                                                              |
| `MedicationReminderDelivery`   | Occurrence, subscription, attempts, expiration, state and lease; logical uniqueness per dose/device/reminder type                                                  |

Reconcile `PushSubscription` and the transport/queue with the `notifications` app
proposed in [feature 003](../003-countdown-activities/plan.md). These are shared
components, not duplicate tables or service workers per feature. The medication
domain retains only its own schedule, preferences and rules.

Use `Decimal` in the schedule; legacy `Medication.dosage` is a `FloatField`.
Before implementation, define and test the representation bridge without silently
migrating the DRF contract. Do not expand the unit list or implicitly convert units.

To avoid two sources of truth, taken status is derived from the linked
administration. Without a link, an occurrence is pending or explicitly not taken.
Lateness is calculated from the clock and scheduled time, not persisted as a
state requiring continuous rewrites.

Legacy history remains without an associated treatment. Additive migrations do
not invent prescriptions, responsible users or future times for old records.

## Schedule

Implement a pure function receiving a revision, time window and time zone and
returning scheduled occurrences. The clock is an argument/injected dependency.
Validate frequency, window boundaries, finite duration and time list before persistence.

Use a configurable horizon and paginated queries to avoid materializing ongoing
use infinitely. Materialize the initial window in a transaction on registration;
a periodic command extends the horizon. Queries may reconcile gaps, but reminders
do not depend on somebody opening the page. Finite-treatment totals come from
the scheduling rule, not only the materialized window.

`UniqueConstraint` protects against repeated generation. Revisions apply at an
explicit future point, canceling only replaceable future occurrences and preserving
resolved ones. Distinguish the temporal end, manual termination and dose resolution.

## Administration and compatibility

The dose-confirmation use case checks permissions, occurrence revision and current
state inside `transaction.atomic()`. It writes `Medication`, links it to the dose
and records the action. Use idempotency and conditional updates compatible with
SQLite and PostgreSQL; do not rely only on `select_for_update()` in SQLite.

Repeated equivalent writes return the existing result; conflicting decisions
return 409 with the current state for refreshing the screen. Failure at any step
rolls back all changes. The frontend does not mark success before the response.

### Actual time and confirmation contract

`scheduled_at` remains on the occurrence; `taken_at` in reads is an alias for
`Medication.time`; `recorded_at` and actor belong to the action's audit event.
Add a unique `request_id` per user/action and an occurrence version to the use
case. Resolve “now” only once using an injected clock and persist the result in
the same transaction as the link. A retry with the same key and payload returns
the original result; a different payload or concurrent version returns 409.

The taken write schema distinguishes `time_mode=now` and `time_mode=explicit`.
`now` does not accept a supplied time; `explicit` requires an offset datetime and
rejects a future value. `not_taken` does not accept `taken_at`. Correcting an
outcome is an explicit action with a new key/version; never turn a retry into a
correction. Return administration ID, version and all persisted times to the UI.

When `taken_at < scheduled_at`, require explicit acknowledgment that the
administration corresponds to the selected future occurrence, validated in the
use case and API. This records the chosen association without recommending early dosing.

The calendar and Today call the same use case through the same outcome route.
Do not add a “mark event” endpoint that updates a second taken state.

Inventory and cover existing writes: forms, DRF, admin, import, bulk and cascade
deletions. Changes to a linked administration's `time`/`dosage` reflect the actual
record, never the prescription. Unlinking through deletion removes taken status
and produces an audit entry. Preserve integrity outside the new API as well.
Signals may record invalidation/auditing without recursive use cases or external
I/O. Restrict `QuerySet.update()` on linked data where it bypasses these invariants;
document and test import paths.

Update the medication card to get the next time from the schedule when a link
exists; standalone records retain the current calculation. Scheduled administration
creates only one existing medication event and appears once in reports. Any new
public webhook type needs its own contract and test.

## Proposed Ninja API

All routes below are new and live under `/api/v2/`. Names are contract proposals;
they have not been implemented.

| Method and relative path                        | Purpose                                                        |
| ----------------------------------------------- | -------------------------------------------------------------- |
| `POST medication-treatments/preview/`           | Validate and preview the schedule without persisting           |
| `GET/POST medication-treatments/`               | List by child and create a treatment                           |
| `GET medication-treatments/{id}/`               | Data, current revision and summary                             |
| `POST medication-treatments/{id}/revisions/`    | Change instructions/schedule with an explicit effective period |
| `POST medication-treatments/{id}/end/`          | End without deleting history                                   |
| `GET medication-doses/`                         | Paginated schedule by child, period and status                 |
| `GET medication-doses/{id}/`                    | Occurrence and historical instructions                         |
| `PUT medication-doses/{id}/outcome/`            | Record or correct taken/not taken, with version control        |
| `GET/PUT medication-treatments/{id}/reminders/` | Current user's preference for the treatment                    |
| `GET push/public-key/`                          | Public VAPID key for an authenticated user                     |
| `POST push/subscriptions/`                      | Subscribe the authenticated user's device                      |
| `DELETE push/subscriptions/{id}/`               | Revoke an owned subscription                                   |

Define separate read/write schemas; use ISO 8601 dates with offsets, field errors,
and documented 401/403, 404 and 409 responses. Limit query and subscription sizes.
Django session, CSRF and access expiry require effective tests; no clinical endpoint
will be public. The client does not choose the subscription owner.

Extend Ninja foundation schema tests: the current test expects only health.
Preserve its DRF independence checks when adding paths.

## Medication Calendar integration

[Feature 004](../004-medication-calendar/plan.md) presents this feature's occurrences
in month, week, day and agenda views. Scheduling and confirmation remain the
medication domain's responsibility; the calendar is not a second scheduler.

Expose a bounded-window query with child, treatment, status and display time zone.
Before responding, the application ensures idempotent materialization of the
window's occurrences using this feature's generator; this internal reconciliation
does not confirm doses or dispatch reminders. Calendar GET requires authorization
before materialization. Large queries are paginated/limited, never silently truncated.

The reminders' periodic horizon does not limit which month the user may query.
Ongoing use generates only the requested window, never all future doses. Keep
stable IDs for the same occurrence and explicitly cancel those replaced by
revisions. The query includes instruction snapshots used by each dose.

In reads, derive `taken_at` from the linked administration and `recorded_at` from
the current confirmation/correction event. Expose a version to detect simultaneous
changes. Removals or changes through legacy entry points invalidate this projection
immediately; do not use a calendar cache as the source of truth.

## Web Push and periodic process

Use standard Web Push with VAPID, a service worker and per-device subscription.
Select a compatible, maintained Python library during implementation; register
the dependency through uv. Store the private key in environment configuration,
never in the specification, bundle, HTTP response or repository.

The proposed command is `uv run python manage.py dispatch_medication_reminders`;
a continuous mode may add `--every`. It must generate required occurrences,
reconcile the queue and dispatch due reminders. Managing this process in the
deployment environment is part of operational delivery, not a browser timer.
Do not reuse the webhook queue as though it were already a dose scheduler.

Planned flow:

```mermaid
flowchart LR
    Treatment[Treatment and revision] --> Schedule[Generate occurrences]
    Schedule --> Queue[Persistent queue]
    Queue --> Worker[Delivery process]
    Worker --> Provider[Web Push service]
    Provider --> SW[Service worker]
    SW --> Notification[Device notification]
    Notification --> Dose[Dose screen with authentication]
```

Claim deliveries using leases/conditional updates with crash recovery compatible
with SQLite. Do not hold a transaction open during a network call. Revalidate
permissions, opt-in and state immediately before sending. A simultaneous
confirmation may occur after this check; the message is generic and opening it
always queries current state, without asserting that the dose is still pending.

Persist attempts and bounded backoff; handle provider 404/410 by deactivating the
subscription, and 429/5xx as temporary failures according to response and expiry.
Use a stable identifier/tag per occurrence to reduce visual duplication. A timeout
after provider acceptance may cause repetition; do not promise exactly-once delivery.

Suggested initial window for review: validity until the earlier of the next
scheduled time and `scheduled_at + 1 hour`. This controls only stale notifications,
never the deadline for taking medication. Do not enable periodic alert repetition
by default. Show failures and the process's last run, without clinical content in logs.

Serve the service worker at the correct installation scope, including `SUB_PATH`,
with the appropriate content type and controlled cache updates. Preserve the
existing manifest and do not cache authenticated responses offline. Validate
accepted push destinations to prevent calls to internal addresses or arbitrary
URLs, and do not follow delivery redirects.

## Browser compatibility

Detect available APIs and permission at runtime. Request consent through a button;
provide specific home-screen installation instructions on iOS/iPadOS when required.
Without support/permission, the schedule continues to work and states that
reminders for that device are inactive.

Technical sources consulted on 2026-11-29:

- [MDN — Push API](https://developer.mozilla.org/en-US/docs/Web/API/Push_API): service-worker receipt without an active page.
- [MDN — push event](https://developer.mozilla.org/en-US/docs/Web/API/ServiceWorkerGlobalScope/push_event): secure context and receipt event.
- [WebKit — Web Push](https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/): home-screen flow and request through user interaction.
- [MDN — applicationServerKey](https://developer.mozilla.org/en-US/docs/Web/API/PushSubscriptionOptions/applicationServerKey): application public key in the subscription.

These sources guide implementation; support on actual devices requires testing
with the page closed. Do not confuse a foreground notification API with
background Web Push delivery.

## Validation and coverage

Unit tests with a fixed clock, fake repositories/queue and mocked push transport:
interval and fixed-time schedules, midnight, exclusive end, time zones/DST,
states, progress, revision, authorization, idempotency, message construction and
retries. Test JavaScript with mocked `Notification`, `PushManager`, service worker
and network.

Cover “now” with an injected clock, earlier explicit time, future-time rejection,
retry after timeout without changing time, concurrent caregiver actions and
confirmation through the calendar. Check all three times and day/time-zone changes.

Measure unit coverage of at least 95% of new/changed code, including frontend
executable logic. Extend `.coveragerc.unit` for added Python modules and configure
separate JavaScript measurement. Include unexecuted files; do not use integration
results to fill the unit target.

Separate integrations verify migrations, constraints, transactions/concurrency,
linked records, real authorization/CSRF, legacy DRF, admin/import and queues.
Use a test database and fake push transport. Regressions cover dashboard, reports,
API and existing medication functionality.

Browser validation checks mobile/desktop, keyboard, translation, denied permission,
revoked subscription, closed page, click with an expired session and network
recovery. Use a controlled test environment and the devices defined for delivery.

## Implementation and operation sequence

1. Resolve operational definitions and prepare uv dependencies/commands.
2. Implement pure rules with tests, models and additive migrations.
3. Implement use cases and integration with existing administration.
4. Create the Ninja API and contract/permission tests.
5. Evolve existing screens and correct medication translations; deliver the
   query/confirmation contracts used by feature 004.
6. Implement subscriptions, service worker, outbox and reminder process.
7. Validate coverage, regressions, navigation and Web Push on an actual device.
8. Document variables, HTTPS, supervised process, recovery and limitations.

Before deployment, prepare a backup and a rollback strategy that preserves new
data. Turning off the worker and opt-in stops reminders without deleting
treatments or history. Do not use destructive migration rollback routinely.

The VM's current container has no uv, as reported by the user. Development and
test commands remain through uv; the image's operational guide must use
`python manage.py ...` with the service's Django/database environment, without
implicitly requiring uv installation on the VM.

## Update: Nuxt frontend

Migration 009 must design Medications around Today, Calendar, Treatments and
History, with reusable Vue components and Ninja contracts. This direction
supersedes the Django/Bootstrap template proposals above. Standalone recording
remains a secondary action; it will not be the only medication screen. The user
authorized starting medication evolution during the migration on 29/11/2026.

## Interval units — implementation

MedicationTreatmentForm exposes interval_value (decimal) and interval_unit
(radio), reusing FormField and frontend choice controls. The form converts to
interval_minutes before schedule validation and persistence. It requires positive
whole minutes within the IntegerField limit. The legacy field remains accepted
for earlier consumers but is hidden in the projection; new fields take precedence
when submitted. No model, scheduling API or executable frontend change.
The gettext catalog translates labels, options and errors. Tests isolate the ORM;
integration covers creation/editing, form reads, validation and persistence of hours/minutes.
