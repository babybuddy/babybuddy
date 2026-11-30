# 003 — Technical Plan

Reference: [Countdown Activities](spec.md).

## Proposed solution

Extend the `core` domain with two concepts: `CountdownPreset`, a reusable preset,
and `CountdownActivity`, a run with its own history. Do not change the lifecycle
of the legacy `Timer`, whose conversion deletes the object. Avoid creating a
session and a second history record: the run is the canonical record from start
to completion.

Proposed organization, to be confirmed during implementation:

| Component                            | Responsibility                                                  |
| ------------------------------------ | --------------------------------------------------------------- |
| `core/models.py` and migrations      | Presets, runs, constraints and indexes                          |
| `core/countdowns/domain/`            | Validation, deadline/duration calculation and pure transitions  |
| `core/countdowns/application/`       | Preset management, start, cancellation, completion and notes    |
| `core/countdowns/infrastructure/`    | ORM and selection of overdue sessions                           |
| `api_v2/countdowns.py` and schemas   | Typed Ninja routers calling use cases                           |
| Forms, views and templates in `core` | Presentation integrated with Baby Buddy                         |
| `core/static_src/`                   | Visual countdown and interaction, with JS unit tests            |
| Django app `notifications`           | Reusable Web Push subscriptions, preferences and deliveries     |
| Management commands                  | Complete sessions and dispatch the queue independently of pages |

Direction: presentation → application → domain rules; persistence and transport
are explicit dependencies of use cases. Pure rules receive timestamps and
values, without requests, ORM or a global clock. Use the ORM directly where it
clarifies the operation; introduce interfaces only at boundaries needed for
testing and isolation.

The notification module is proposed infrastructure that does not yet exist.
It should serve this feature first and support future treatment use without
importing medication rules into countdowns. Feature 003 does not depend on
implementation of 002. Reconcile shared contracts when 002 is implemented.

## Data and invariants

`CountdownPreset`: reason, default duration in seconds, active flag, authorship
and creation/update timestamps. The interface accepts whole minutes; the domain
validates 60 to 86,400 seconds in multiples of 60. Archive/reactivate are explicit
changes.

`CountdownActivity`: preset, child, initiator, copies of the reason and duration,
`started_at`, `due_at`, `status`, `ended_at`, `finalized_at`, optional cancelling
user, notes, last-edit author/time, version and start idempotency key.

- Presets are protected from deletion while sessions exist; no public delete.
- Deleting a user may leave authorship null while preserving history. Define
  the child cascade consistently with existing `core` records.
- `duration_seconds > 0` and `due_at > started_at`; the use case guarantees the exact sum.
- `running`: no end/finalization/cancelling user; `completed`: end equals
  `due_at`; `cancelled`: `started_at <= ended_at < due_at`.
- `finalized_at >= ended_at` for terminal states; enum and combinations protected
  by constraints. Do not rely solely on `save()`, which does not call `full_clean()`.
- Indexes on `(status, due_at)` for the worker and `(child, started_at)` for history.
- Uniqueness of `(created_by, request_id)` for idempotent starts. A different
  payload under the same key returns 409. The key belongs to the action, not the preset.
- Optimistic versioning for notes and preset edits prevents silent overwrites.

Add additive migrations from the actual migration heads. The checkout has legacy
state differences in language/time zone/model options: compare against the
baseline before generating migrations and do not automatically include unrelated
changes. Preserve all legacy records. Do not apply a production migration at this stage.

## Use cases and transactions

1. **Manage preset:** authorize, validate, create/edit or archive/reactivate.
2. **Start:** authorize, select an existing child and active preset, copy
   parameters and persist the session atomically. Coordinate with concurrent
   editing/archiving so that the copy reflects a consistent preset version.
3. **Complete overdue sessions:** select bounded batches; conditionally transition
   `running → completed` only when the deadline is reached. Write the session and
   notification event in the same transaction. Retries return the existing result.
4. **Cancel:** serialize against completion; use the server clock. Before the
   deadline, cancel; after the deadline, perform idempotent completion and report a conflict.
5. **Edit notes:** authorize, require a terminal state and expected version;
   update only notes, authorship and version. Do not allow historical snapshot edits.
6. **Query:** paginated queries, validated filters, persisted state and server
   time. GET is not responsible for completion or notification generation.

Use `transaction.atomic()`, uniqueness and conditional updates; row locks may
complement these in PostgreSQL, but correctness must not depend exclusively on
`select_for_update()` in SQLite. Handle uniqueness conflicts with a savepoint
and a read of the existing result. Rollback must also undo event creation.

The worker completes sessions even when the initiator was deactivated or lost
access; only delivery depends on current consent and authorization. A provider
error does not undo completion. Never hold a transaction open during external
network operations.

## Shared Web Push

Propose `PushSubscription`, per-user/device/category preferences and
`NotificationDelivery`, with event/device uniqueness. In the first iteration,
the only functional category is `countdown_completed`.

A subscription belongs to the authenticated user. The client does not choose
its owner. Handle account switches on the same device without silently reusing
another person's subscription; revoke the association and record the current
account's consent. Logout and device management must allow this channel to be disabled.

Select a maintained Web Push library during implementation; register dependencies
with uv using the tooling workflow available at that point, without migrating the
entire project for convenience. The private VAPID key comes from secure, persistent
configuration; only the public key reaches the frontend. No data-migration keys
are included in documents.

Flow:

```mermaid
flowchart LR
    Preset[Preset: Burping / 20 min] --> Start[Start a new run]
    Start --> Session[Persisted run / UTC deadline]
    Session --> Screen[Browser countdown]
    Session --> Worker[Worker completes at deadline]
    Worker --> History[History and notes]
    Worker --> Queue[Persistent delivery]
    Queue --> Push[Web Push provider]
    Push --> SW[Service worker]
    SW --> Notice[Notification / open run]
```

Claim deliveries using a lease and conditional update, recover expired leases
after a crash and process finite batches. Revalidate access, subscription,
category and state before sending. Persist attempts, next-send time and
expiration. Responses 404/410 disable the subscription; 429/5xx and timeouts
allow bounded backoff. Do not promise exactly-once delivery: a timeout after
acceptance may repeat the push. Use a stable per-run `tag` to reduce duplicate
visual notifications on the same device.

If no eligible subscription exists at completion, record the absence of a
channel; enabling a device later must not retrospectively send all history.
Proposal: expire the notification at `due_at + 15 minutes`, using the remaining
TTL at the provider. After a longer outage, complete normally but do not
dispatch expired notifications.

Validate accepted push endpoints to prevent SSRF, reject internal destinations
and redirects, and limit payloads/keys. Do not log full endpoints, secrets,
notes or child data. Use generic text and a validated relative URL for the run;
clicks use only destinations within the application.

The service worker must be served within the application's scope, respecting
`SUB_PATH`, HTTPS and controlled updates. `push` uses `showNotification()`;
a click focuses/opens the appropriate screen, which requires authentication and
authorization. Preserve the manifest and do not cache authenticated responses
offline. Request consent through an explicit gesture, detecting failures and
support at runtime.

Sources consulted on 2026-11-29:

- [MDN — Push API](https://developer.mozilla.org/en-US/docs/Web/API/Push_API): messages through a service worker without a loaded page.
- [MDN — Notifications API](https://developer.mozilla.org/en-US/docs/Web/API/Notifications_API/Using_the_Notifications_API): explicit consent, secure context and notifications on mobile devices.
- [WebKit — Web Push](https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/): support for apps added to the home screen on iOS/iPadOS.

## Proposed Ninja API

New routes under `/api/v2/`, namespace `api-v2`, composed in `api_v2/api.py`:

| Method and relative path                 | Purpose                                                |
| ---------------------------------------- | ------------------------------------------------------ |
| `GET/POST countdown-presets/`            | List/create reusable activities                        |
| `GET/PATCH countdown-presets/{id}/`      | View/edit/archive/reactivate with a version            |
| `GET/POST countdown-activities/`         | List sessions or start by preset, child and request ID |
| `GET countdown-activities/{id}/`         | State, snapshots, notes, deadline and server time      |
| `POST countdown-activities/{id}/cancel/` | Cancel idempotently                                    |
| `PATCH countdown-activities/{id}/notes/` | Edit only notes with the expected version              |
| `GET push/public-key/`                   | Retrieve the public VAPID key                          |
| `GET/POST push/subscriptions/`           | View/subscribe own devices                             |
| `DELETE push/subscriptions/{id}/`        | Revoke an own device                                   |
| `GET/PUT push/preferences/`              | Category consent on own devices                        |

Separate write/read schemas; ISO 8601 with offset; typed status and versions;
bounded pagination and defined 401/403/404/409/422 errors. Session authentication,
CSRF and expired-access blocking are tested. No inherited DRF token or public
completion endpoint. The public service-worker route exposes no data.

Align push endpoints with those proposed in feature 002. Do not implement two
subscription APIs. Update schema tests that currently expect only health,
maintaining coverage of legacy contracts under `/api/`.

## Django and interface integration

- Dedicated preset and run permissions; adjust `core/apps.py` for caregiver
  and read-only access to presets without granting preset management.
- Forms/views call the same use cases as the API; templates use Django
  translation and the pt-BR catalog, with English source strings.
- Add a finalized session to the timeline once and an in-progress card to the
  dashboard. Preserve child filters and permission checks.
- Display the countdown using a `server_now` reference and a local monotonic
  clock, resynchronizing on focus, after suspension and periodically.
  `setInterval` serves only rendering; it does not determine persistence or push.
- At zero, show a visual notice and request server confirmation. Coordinate with
  the service worker to avoid emitting a second system notification from the page.
- Admin must not allow arbitrary state/time changes: control fields are
  read-only and actions use use cases. Include frontend, worker and scripts
  in the test scope from the beginning.
- Do not add a public webhook or dedicated export without its own contract.
  Full database backups must include the new tables.

## Planned execution and deployment

Propose a `process_countdown_activities` command for completion and a shared
push dispatcher, run continuously or periodically by a supervisor. Suggested
initial cadence: 5 seconds, configurable; validate load and delay before
setting an operational target. Record the last cycle, pending queues and
failures without personal data. The process must restart automatically with
the container.

Repository development and tests use `uv run`, per `AGENTS.md`. The current VM
container does not have uv, as reported by the user: its operational documentation
must use `python manage.py ...` with the installed interpreter and the same
Django settings and database as the service. Do not install uv on the VM as an
implicit requirement. Define the supervisor, volumes/keys and exact commands
when inspecting the image actually used for deployment.

Deploy only after a backup, migration validation on PostgreSQL and preparation
of HTTPS, VAPID and the worker. Operational rollback disables starts/sends and
stops workers while preserving tables/history; do not delete sessions to roll
back the interface.

## Validation strategy

Python unit tests: fixed clock, fake persistence/queue and mocked transport for
limits, snapshots, idempotency, permissions, transitions, notes and retries.
Test ORM adapters with mocked managers/connections and models without I/O;
do not count database-using tests as unit tests. Cover the command and worker failures.

JS unit tests: replace the clock, fetch, DOM, storage, notification APIs and
service worker with fakes while exercising the real logic. Include suspension,
clock skew, reload, denied permission, subscription failure, clicks and
notification deduplication.

Expand `.coveragerc.unit` to all new production Python and explicitly measure
changed lines in legacy modules. Create a JS coverage scope containing all
new/changed files, including those not imported by tests. Require 95% in Python
and JS separately, without averaging across languages or including integration.
Inventory exclusions; record files, commands, lines and percentages in `tasks.md`.

Separately: integration of ORM/constraints/rollback, worker races, completion
versus cancellation and archiving versus starting, SQLite and PostgreSQL;
routes, CSRF, translations, permissions and timeline/dashboard. Run timer,
DRF API, Ninja foundation and expired-access regressions. Rebuild static assets
without calling legacy Gulp that silently invokes Pipenv; verify the artifacts used.

Real validation: start an activity, close all pages and verify push on the
target device; test resume, click, reauthentication and notes. Do not declare
operational delivery complete based only on mocks or provider acceptance.

## Risks and follow-ups

- Confirm proposed duration limits, cancellation and notification policy.
- Define browsers/devices, iOS installation and background support.
- Prepare persistent worker execution in the VM image, VAPID and observability.
- Validate the 15-minute TTL, 5-second cadence and recovery after outages.
- The push library and exact JS coverage commands will be selected during implementation.
- Resolve legacy migration differences without including them in this feature's delivery.

## Nuxt and k3s implementation — 2026-11-29

Implementation authorization supersedes the documentation-only phase. Logic was
isolated in the countdowns app (presets, sessions, domain, services and queries)
and notifications app (devices, outbox and transport). The legacy Timer remains
intact. Screens use Nuxt; they were not duplicated in Django templates. The
Timers section retains elapsed timers and adds reusable countdowns. The overview
shows progress; activity history includes a countdown section and period/status
filters.

Actual APIs: GET /countdowns/, POST /countdowns/start/, GET /countdowns/{pk}/,
POST /countdowns/{pk}/cancel/ and /notes/; POST /countdown-presets/ and /{pk}/.
Updates use POST to share Nuxt's existing CSRF transport.
GET /push/, POST /push/subscriptions/ and /push/subscriptions/{pk}/disable/ manage
only the authenticated account's devices. The only category is countdown_completed;
enabling/revoking a device represents its consent, without redundant preferences.

The process_countdowns worker processes batches of 100 every five seconds;
it recovers overdue sessions without depending on GET. Completion and outbox
creation are transactional; conditional status updates prevent double finalization.
60-second leases, five attempts, bounded backoff and a 15-minute TTL limit late
sends. 404/410 revoke subscriptions; permissions, user expiration and the current
login session are revalidated at dispatch. Logout invalidates that session's
channel; after logging in again, the user may reenable the same device.

Web Push uses pywebpush 2.5.0, dependencies resolved with uv pip compile and pinned
in requirements.txt, because the image uses uv pip sync (which does not resolve
transitive dependencies). VAPID keys persist in the test namespace's django
Secret and never in Git. Accepted endpoints use HTTPS on FCM, Mozilla and Apple;
no redirects, a 10s timeout and a payload without the child's name or notes.
The service worker is scoped to the application, does not cache authenticated
responses and opens an authenticated relative route.

The confirmed target is Android with Chrome. Deployment in this round is
restricted to the k3s test copy, accessible through the local tunnel. Actual
Android delivery still depends on a subscribed device and an HTTPS address it
can reach; do not confuse server completion with provider acceptance or display.
