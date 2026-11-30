# Project

## Purpose

Baby Buddy is a web application that helps parents and caregivers record babies'
daily routines and review their history. The interface brings together activities,
measurements, timers, a timeline and reports.

## Identified features

| Area                  | Existing features                                                   | Local reference                                                               |
| --------------------- | ------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| Children              | Profiles, names, birth dates, due dates and photos                  | [Models](../core/models.py)                                                   |
| Routine               | Feeding, sleep, diaper changes, pumping and tummy time              | [Routes](../core/urls.py)                                                     |
| Measurements and care | Weight, height, head circumference, BMI, temperature and medication | [Models](../core/models.py)                                                   |
| Organization          | Notes, tags and timers                                              | [Routes](../core/urls.py)                                                     |
| Tracking              | Dashboard, timeline, charts and growth percentiles                  | [Dashboard](../dashboard/), [reports](../reports/), [views](../core/views.py) |
| Accounts              | Login, password recovery, preferences and user management           | [Application routes](../babybuddy/urls.py)                                    |
| Integrations          | REST API, application data and webhooks                             | [API](../api/urls.py), [webhooks](../webhooks/)                               |
| Administration        | Import and export through Django admin                              | [Guide](../docs/import-export.md)                                             |

## Users and access

The system has standard accounts, read-only accounts and caregivers, as well as
the `staff` attribute for administrative access. Effective permissions depend on
groups, individual permissions and user attributes; these names do not imply
isolation between families or children.

According to the current documentation, caregivers can access all children in
the instance. Creating a child profile does not create an organization or an
independent private space. Consult the [access rules](regras.md) before proposing
changes in this area.

## Experience and localization

- Web interface using Django templates and Bootstrap components.
- Local Nuxt/shadcn dashboard with summaries, history, profiles and medication
  viewing; creation/editing still uses Django forms. See the
  [local guide](../frontend/README.md).
- Translations available, including Brazilian Portuguese.
- Language and time zone preferences per user.
- API for external clients and integrations.

Sources: [README](../README.md), [preferences](../babybuddy/models.py),
[user guide](../docs/user-guide/managing-users.md) and
[interface dependencies](../package.json).

## Open questions for improvements

The frontend and local SQLite copy were implemented in
[Nuxt Dashboard and Local Sandbox](features/005-nuxt-dashboard-local-sandbox/spec.md).
Production was not changed in that delivery.

The [K3s Test Environment](features/006-k3s-test-environment/spec.md) now runs
that copy on Jatobá, reducing the PC's resource usage to the access tunnel.
SQLite and media persist in a dedicated volume; there is no automatic
synchronization with the VM.

Medication planning combines [Medication Treatment Tracking](features/002-medication-treatment-tracking/spec.md)
and [Medication Calendar](features/004-medication-calendar/spec.md): register the
medicine, frequency, start/end and administration instructions, view doses in a
calendar and confirm when they were given. Scheduled time, actual time and record
creation time remain distinct. For these features, authorization still covers
specification and planning only, without implementation.

[Countdown Activities](features/003-countdown-activities/spec.md) is implemented
in `babybuddy-test`: reusable presets, countdowns and history with notes.
Web Push infrastructure is configured; actual delivery on Android with Chrome
still requires device validation. There was no production deployment.

- Devices and infrastructure for Web Push reminders.
- Who will use the installation and which access restrictions will be needed.
- Runtime environment, effective database and deployment process.
- Integrations that must remain compatible.
- Performance and usability targets, if relevant to the improvement.

These items are context that has not yet been provided, not settled requirements.
