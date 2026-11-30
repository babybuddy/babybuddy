# 003 — Countdown Activities

- Status: implemented in the test environment; Android push acceptance pending.
- Created on: 2026-11-29.
- Updated on: 2026-11-29.
- Priority: implementation authorized by the user.
- Current scope: implementation authorized on 29/11/2026; Nuxt frontend and k3s testing.
- Reference inspected: `master`, commit `1638cfb02e2681c5a0c2f24fdf8d20048fda995a`,
  with preexisting local changes, including the Ninja foundation.

Related documents: [technical plan](plan.md) and [tasks](tasks.md).

## Problem and objective

Create a reusable activity with a reason and duration, start a countdown,
receive an alert when it ends, and consult its history with notes added afterward.
The user should not need to register “Burping — 20 minutes” every time it is used.

Example: register **Burping**, duration **20 minutes**. Select the child and tap
**Start**. The screen shows the remaining time; when the deadline is reached, the
server completes the run and requests a push notification. History records the
20-minute session, allowing a note such as “Burped after a few minutes”. On the next
use, simply start the same preset again.

## Confirmed decisions and proposals

Confirmed by the user:

- Plan first, without implementing at this stage.
- Reusable preset: the reason and duration do not need to be reentered each time.
- Countdown visible in the browser.
- Web Push alert, including when the page is not open.
- Record the run when it finishes and allow notes to be added afterward.

Proposals for the first implementation:

- Associate each run with a child; reusable presets belong to the instance and
  can be used for different children.
- Use whole minutes from 1 to 1,440 in the preset; store the duration in seconds.
- Complete automatically when the deadline is reached; allow explicit cancellation before it.
- Do not include pausing, resuming, recurrence, or changing a run's deadline.
- Notify the user who started the run, on devices they enabled for this category.
  Do not notify all caregivers by default.

These proposals complete the workflow but do not represent additional choices
already confirmed by the user. Devices and infrastructure are deployment prerequisites
that remain pending.

## Current behavior and sources

The existing `core.Timer` counts elapsed time, allows restarting, and is deleted
when converted into another record. It has no target duration, reusable preset,
completion history of its own, or Web Push dispatch.

Sources inspected:

- [Models](../../../core/models.py), `Timer` class.
- [Forms](../../../core/forms.py), `TimerForm` class.
- [Views](../../../core/views.py) and [routes](../../../core/urls.py).
- [Current timer](../../../core/static_src/js/timer.js).
- [Timer menu](../../../core/templates/core/timer_nav.html).
- [Timeline](../../../core/timeline.py) and [permissions](../../../core/apps.py).
- [Ninja composition](../../../api_v2/api.py).
- [Treatment plan](../002-medication-treatment-tracking/plan.md), which plans
  Web Push but does not yet deliver that infrastructure.

The observations above come from local code. No functionality in this specification
has been deployed or validated in the browser.

## Scope and requirements

| ID    | Expected behavior                                                                                                                    |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------ |
| RF-01 | Create and edit a reusable preset with a required reason and positive duration; archive without deleting runs.                       |
| RF-02 | Start a run from an active preset for a child, without reentering the reason or duration.                                            |
| RF-03 | Copy the reason and duration into the run; editing or archiving the preset does not change ongoing or historical sessions.           |
| RF-04 | Display remaining time, progress, total duration, and the scheduled end time.                                                        |
| RF-05 | Continue correctly after reloading, navigating away, suspending, or closing the browser.                                             |
| RF-06 | Complete and persist the run automatically on the server when the deadline is reached, independently of notification receipt.        |
| RF-07 | Send completion Web Push to the initiator's subscribed and authorized devices, with the page closed.                                 |
| RF-08 | List history by child, period, and status, with reason, duration, start, end, and responsible user.                                  |
| RF-09 | Add and edit notes on finalized runs without changing the historical reason, duration, or timestamps.                                |
| RF-10 | Cancel before the deadline, preserving the actual duration and identifying the session as cancelled; do not send a completion alert. |
| RF-11 | Prevent duplicates from double taps, repeated requests, multiple tabs, or concurrent workers.                                        |
| RF-12 | Apply authentication, Django permissions, and access expiration to the interface, API, and push delivery.                            |
| RF-13 | Integrate existing navigation, dashboard, and timeline, with a responsive interface and pt-BR translations.                          |

## Reusable preset and run

The preset contains a **reason**, **default duration**, and **active/archived** status.
The reason is free text up to 255 characters, with leading/trailing whitespace removed;
empty text is invalid. The proposal does not enforce unique reasons: two presets
may have different durations, displayed alongside their names to distinguish them.

Each confirmed tap on **Start** creates a new run. Repetitions of the same request
reuse the same idempotency key and return the existing run.
A new action gets another key; do not deduplicate by reason or time.
On the presets screen, show active sessions to avoid starting another accidentally.
Allow simultaneous activities, including for different children.

The server defines the start and scheduled end. A run stores a copy of the reason
and duration, as well as links to the preset, child, and initiator.
Archiving prevents new starts but lets current sessions complete normally.
Reactivation allows the preset to be used again. Do not offer physical deletion in the new UI.

Do not create a `Timer`, `Medication`, `TummyTime`, or generic note as a substitute
for this run's record. The new activity is its own historical record.
Completing the interval means the timer ended; it does not assert that the baby
burped or that any clinical outcome occurred. That outcome can be described in notes.

## Time, completion, and cancellation

- Persisted states: `running`, `completed`, `cancelled`.
- `due_at = started_at + duration_seconds`, comparing instants in UTC.
- Remaining: `max(0, due_at - server_now)`; round seconds up on screen.
- Progress: elapsed time divided by duration, bounded between 0% and 100%.
- Visual updates must not decrement a counter as the source of truth: use the
  deadline and server time reference; resynchronize when returning to the page.
- On normal completion, `ended_at = due_at`. Separately record when the server
  processed completion (`finalized_at`), without lengthening the session due to delay.
- If the background process stops, reconcile overdue sessions when it returns.
  History will be recovered with the original times, without duplication.
- Before persistence is confirmed, the screen may show “Time is up — awaiting
  confirmation”, without claiming successful recording or delivery.
- Cancellation before `due_at` records `ended_at` at the server's current time and
  an actual duration shorter than planned. It does not count as a completed 20-minute activity.
- If the cancellation request arrives at or after `due_at`, complete the run and
  return a conflict with the current state. A repeated cancellation returns the
  already-saved result; completion never reopens a cancelled session.
- Notes can be edited on completed or cancelled sessions, with the last editor,
  date, and version to detect concurrent updates.

## Proposed interface

Use the **Timers** menu, adding **Countdowns** and preserving the current
stopwatches. The new section has three areas:

1. **Activities:** reusable cards, such as “Burping · 20 min”, a **Start** button,
   the selected child visible, and create/edit/archive according to permission.
2. **In progress:** cards with reason, child, `19:59`, progress, scheduled end,
   and a cancel option. Show active sessions with a link on the dashboard.
3. **History:** completed and cancelled sessions, filters, actual duration, detail
   access, and **Add notes**. One entry per finalized run in the timeline.

In the detail view, “Burping — 20 minutes” remains even if the preset changes later.
Offer **Start again** using the preset's current settings; show that duration before
starting. Archived presets do not offer a restart.

Enabling notifications requires an explicit action. Show status per device:
active, denied, unavailable, or subscription expired. Push failure does not prevent
using the activity or consulting history; do not show “notifications active” merely
because permission was granted, without a successfully saved subscription.

Use text and icons in addition to color, visible focus, keyboard support, fields
with associated errors, and a mobile layout without horizontal scrolling. Announce
completion once through an accessible region; do not read every second in screen
readers. Offline states must indicate that the local countdown continues, but creation,
cancellation, and notes require the server.
Source strings remain in English, with localization in the pt-BR catalog.

## Notifications with the page closed

The server schedules delivery; a service worker receives Web Push and displays
the notification without relying on the page's JavaScript staying active. This
requires HTTPS, device support, and consent. See [Push API](https://developer.mozilla.org/en-US/docs/Web/API/Push_API).
On iPhone/iPad, account for the home-screen installation flow when required by
the environment, according to [WebKit](https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/).

“Browser closed” means not depending on an open tab. Do not promise delivery
with the device turned off, the application force-stopped, permission revoked,
or system background restrictions. Delivery to the device has no guaranteed exact
time; distinguish completion, provider-accepted delivery, and display.

Proposal: one system notification per run/device, without periodic repetition.
The open page displays the visual alert without creating a second system
notification on its own. Use a stable identifier to reduce duplicates.
Use generic lock-screen text; tapping opens the detail with authentication and notes.
Do not include the child's name or notes in the payload by default.

Proposed delivery expiration: up to 15 minutes after `due_at`, with bounded
attempts within that window. A late alert states that the deadline has already passed.
After that limit, retain the completed record and mark delivery as expired.
Validate this window and the worker cadence during implementation.

## Proposed permissions

Keep the instance's current scope; do not introduce family isolation in this feature.

| Role          | Reusable presets                      | Runs                                                           |
| ------------- | ------------------------------------- | -------------------------------------------------------------- |
| Read-only     | View active presets                   | View ongoing runs and history                                  |
| Caregiver     | View active presets                   | Start, cancel, and edit notes according to granted permissions |
| Administrator | Create, edit, archive, and reactivate | Manage and view                                                |

Use separate permissions for viewing/starting/changing runs and managing presets.
Having started a session does not grant permission to edit the preset.
Each user manages only their own push subscriptions and preferences.
Revoking access stops notifications but does not delete or prevent completion of
activities already started. Record the initiator and the user responsible for cancellation.

## Acceptance criteria

- [ ] CA-01 (RF-01/02): register “Burping — 20 minutes” once and start several
      independent runs without reentering the fields.
- [ ] CA-02 (RF-03): editing to 15 minutes preserves previous and current sessions;
      archiving blocks new starts without affecting history or ongoing completion.
- [ ] CA-03 (RF-04/05): 15 minutes remain after 5 minutes; reloading, suspending,
      switching devices, or crossing a time zone change does not restart or extend the deadline.
- [ ] CA-04 (RF-06): with all pages closed, the server completes and saves a
      single 20-minute session, including after recovery from an outage.
- [ ] CA-05 (RF-07): a compatible subscribed device receives push without an open page;
      tapping opens the correct session, requiring authentication when necessary.
- [ ] CA-06 (RF-08/09): history and timeline show one run; adding notes later
      preserves duration and timestamps; concurrent editing returns a conflict.
- [ ] CA-07 (RF-10/11): concurrent cancellation and completion have a single outcome;
      double taps and start retries do not create duplicate sessions.
- [ ] CA-08 (RF-07/12): denying notifications, disabling a user, expiring access, or
      revoking a subscription prevents improper delivery and does not erase history.
- [ ] CA-09 (RF-11): concurrent workers and network failures recover the queue
      without duplicate records; expired TTL prevents a flood of old alerts.
- [ ] CA-10 (RF-12/13): UI/API respect read-only/caregiver/admin access, CSRF, and
      expired access; the pt-BR interface works on mobile and with a keyboard.
- [ ] CA-11: stopwatches, DRF routes, and previous records keep working;
      adding the feature neither converts nor deletes legacy data.
- [ ] CA-12: unit tests for all new/changed code, including frontend, worker,
      and scripts, reach at least 95% line coverage; integrations and regressions
      pass separately through `uv run`, with evidence in `tasks.md`.

## Outside the initial scope

Pausing/resuming, scheduling a later start, automatic repetition, step sequences,
extending an ongoing deadline, new statistical reports, feature-specific export/import,
WhatsApp/SMS/email, duration recommendations, and automatic outcome verification.
Do not change the DRF APIs or implement treatments now.

## Outcome of this stage

Implemented reusable presets, runs with snapshots and server-side completion,
history with notes, Ninja API, Nuxt components, and Web Push infrastructure.
Deployed only in `babybuddy-test`. The criteria above represent full acceptance,
which remains open: actual push receipt on Android has not been verified.
The new interface's history presents countdowns in a separate section; the classic
Django timeline remains unchanged. Evidence and limitations in [tasks](tasks.md).

## Authorized implementation

On 29/11/2026, the user authorized implementation and confirmed Android with Chrome
as the push target. Adopted the proposals of 1–1440 minutes, explicit cancellation,
notifications only to the initiator, and a 15-minute TTL. New UI in Nuxt; classic
stopwatches preserved. The countdowns and notifications apps isolate the new domain.
