# Changelog

This changelog describes the fork, not upstream Baby Buddy. Entries are based on
repository history and inspected implementation. A source tag or commit is not
by itself evidence of a successful deployment or store publication.

## Unreleased

- Independent English documentation for web menus and the Flutter app, with
  current-navigation screenshots, unit guidance and GitHub Pages build setup.
- **Local development:** connected apps, matching mobile pairing, and an
  administrator audit trail. These changes are outside the web 3.0.0 baseline.

## Web 3.0.0

Source baseline: `edcc091e`.

- Set the server version to 3.0.0 while retaining `/api/v2/` routes.
- Carries forward the new Nuxt workspace, medication/calendar workflows,
  care tracking, reports, explicit units, food catalog and milestones from the
  preceding fork releases. This entry is not a claim that every feature first
  appeared in 3.0.0.

## Web 1.0.12

Source: `b787a7e3`.

- Added explicit skipped medication doses, distinct from administrations.
- Added corresponding calendar status and companion-app workflow support.

## Web 1.0.11

Source: `34ac02a0`.

- Added WHO reference display to BMI reports while retaining calculated/manual
  BMI series and the reference-off control.

## Web 1.0.10

Source: `3e1c6be2`.

- Added food preference summaries and related care-report information.

## Web 1.0.9

Source: `f9c83aae`.

- Added the release's milestone, reporting and food-tracking improvements.

## App source snapshot: 3.0.2+30

Inspected app commit: `4d529f3`. This is a source snapshot, not a store release
announcement.

- Five-tab navigation: Today, Medicines, Milestones, Activities and Summary.
- Journal within Summary, weekly calendar and custom-activity workflows.
- Quick care logging, foods, baths, medication confirmation/skipping, notes,
  reminders and milestone observations.
- Android/iOS/Windows release work; corrected a British-English reminder
  translation used by release builds.

Check [app releases](https://github.com/jairomr/babybuddy-for-android/releases)
for actual downloadable artifacts and their platform requirements.
