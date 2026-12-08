# 009 — Nuxt Workspace Migration

- Status: in implementation.
- Created on: 2026-11-29.

References: [plan](plan.md), [tasks](tasks.md), [navigation](../008-sidebar-navigation/spec.md).

## Confirmed scope

Migrate user interface workflows to Nuxt, except reports: measurements, activities,
existing medication, timers, history, children, tags, account, password,
preferences, API/device key, password recovery, site settings,
user administration (including unlocking).
Remove dependencies on links to classic forms in migrated workflows. Preserve current rules,
permissions, validation, photos, attachments, tags and data. Medication becomes part of the treatment and calendar improvements in features
002/004, as additionally authorized by the user. Countdown Activities (003)
remains planned separately.

## Acceptance

- Navigation follows the order in 008; account/administration in an auxiliary area,
  without displacing the approved main order.
- Complete CRUD in shared components, per-field error states,
  explicit deletion confirmation, pagination and search without truncating history.
- Timers can be started, edited, restarted and converted into activities with the same
  authorization and transaction as the existing system.
- Reports are deferred to a later delivery, as explicitly requested by the user.
  Preserve their existing routes and interface; do not migrate their charts at this stage.
  This does not defer the routine charts in feature 007 or the medication calendar.
- All text translated through Django catalogs; session language/time zone.
- Consistent themes across all screens and states, desktop/mobile.
- Ninja v2 APIs with session/CSRF, permission tests and unit coverage >=95%.
- Validate in the test k3s environment, preserve PVC and real data; production is unchanged.

## Scope adjustment

On 2026-11-29, the user removed reports from the current migration. Account,
settings and users remain included; medication evolves with 002/004.

## Classic interaction parity

The migration must preserve the effort required to use classic screens, as well as their
fields and validation. Compare in the browser before changing each workflow.

- Feeding: child photo, types and methods as visible one-tap choices.
- Bottle feeding: child, type, start and amount, in that order; no extra method/end fields.
- Diaper: Content group with independent Wet/Solid buttons; visible color
  choices, without an empty button and with all translations.
- Sleep: Nap as a selectable button, preserving boolean semantics.
- Notes: text and attachment in the form body; tags directly accessible.
- Preserve advanced fields and recent tags, including the expansion
  preference. Date/time opens the picker when clicking anywhere in the field.
- On desktop, forms occupy the available main-area width, with
  consistent margins and no card/content limits that leave empty side space.
- Save remains accessible on mobile; controls and cards must not exceed
  the screen width or hide options.
- Overview retains Add and quick timer start. Tags are auxiliary,
  not activities. Timers retain the counter, author and direct conversions.
- Dedicated shared icons: diaper, pumping, sleep and tummy time, without
  replacing distinct concepts with the same generic icon.
- Ordinary deletion has Delete/Cancel. Typing the name is restricted to children,
  following the classic workflow; no additional confirmation for timers.

## Complete Tag Quick Selection

Form tag buttons must show all available tags,
ordered by recent use. Do not limit them to five buttons or truncate the catalog at 256
suggestions. Selected tags appear in the removable group and return to the options
when removed. Preserve colors, translation, disabled controls and wrapping.

## Reports follow-up

On 2026-11-30, reports were authorized as a separate redesign in
[017 — Nuxt Reports](../017-nuxt-reports/spec.md). The deferral above records
the original scope of feature 009.
