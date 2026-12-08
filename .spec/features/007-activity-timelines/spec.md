# 007 — Activity Timelines

- Status: specified — visual revision pending; initial foundation implemented.
- Created on: 2026-11-29.

References: [plan](plan.md), [tasks](tasks.md).

## Goal

Replace the simple count chart with Daily Timeline, Weekly Timeline,
Radial Timeline and Time Distribution. Use real data and reusable components
as the foundation for migrating the other flows to the Nuxt frontend.

## Requirements

- Four independent components: bars/markers by type and day, concentric rings
  and a donut with duration/percentage and unrecorded time.
- Dates and weekly navigation, consistent dynamic colors, reusable legend and
  tooltip; accessible through mouse, keyboard focus and touch.
- Stack overlaps in rows/rings; in the donut, count each instant once and assign
  overlap (including within the same type) to the simultaneous category.
- Clip activities at local midnight; active timers use the current server time,
  without inferring type from the name. Point events do not contribute to duration.
- Do not assign fabricated times to weights/heights or other date-only measurements;
  show these measurements in a separate list.
- Fetch all records in the authorized period; do not use the general history's
  500-record limit for calculations. One baby per analysis to avoid mixing times.
- Light/dark/system themes, responsive layout and a reusable diaper icon.
- Unit tests with >=95% coverage per new/changed file and k3s verification.

## Decisions

Weeks run Monday through Sunday. Ordinary days have 24h; during daylight saving
time transitions, account for the day's actual elapsed time (23/25h), with an explicit
indication rather than fabricated hours. The clock follows the day's instants
clockwise; ticks reflect the local time zone. Full form migration is the direction
for subsequent deliveries; this feature implements charts and shared components
in the new frontend.

## Visual reference — revision of 29/11/2026

![Provided reference for daily and weekly timelines](references/daily-weekly-reference.png)

The image defines the expected composition, replacing the initial appearance as
the acceptance target. This revision is documentation only; it has not yet been
applied to the frontend.

- Rounded cards, a title and contextual date, with a compact chart area and
  little empty space between rows.
- Time axis at the top, with regular four-hour divisions on ordinary days:
  00h, 04h, 08h, 12h, 16h, 20h and 24h in the Portuguese presentation.
- Daily: activity names on the left, neutral horizontal bands and thicker,
  readable rounded bars positioned by actual start and end times.
  Point events use small rounded vertical strokes.
- Weekly: one row per day, abbreviated names on the left, colored bars on the
  same time scale and dots for point events, as in the reference.
  Use sublanes only when necessary to avoid hiding simultaneous events;
  do not copy visual overlaps that prevent selecting an activity.
- Reference palette: violet sleep, green feeding, yellow/orange diapers,
  blue bathing and pink medication. Define colors and order in shared metadata,
  never within each component; maintain consistency across all four charts.
- The types and records in the image are illustrative. Do not create fictional
  records, invent durations or add a bathing model just to reproduce it.
  Show the types actually available and authorized in the system.
- Preserve tooltips, the diaper icon, weekly navigation, midnight clipping,
  ongoing timers and handling of days without data. Daylight saving rules
  still apply, without forcing a 23/25h day to have a 24h duration.
- The dark reference guides geometry; it does not mandate a dark theme.
  Available themes must cover the entire interface, according to AGENTS.md.
- On mobile, keep labels and marks readable without page overflow. The time
  area may scroll internally when necessary.

## Internationalization — cross-cutting requirement

All text must go through the existing translation system: titles, menus,
activity names, legends, tooltips, buttons, fields, notices, errors, empty states
and accessibility labels. Source keys in English, translations in Django
catalogs and consumption by the frontend; no hard-coded Portuguese text in code.

Dates, weekdays, times, durations, numbers and percentages use the active language
and session time zone. Translate units, plurals and phrases through interpolation,
without assembling sentences by concatenating fragments. Do not hard-code pt-BR
in requests, en-GB on axes, or abbreviations such as h/m outside the localization
strategy. User-entered notes and free-text names remain as written.

## Revision acceptance — pending

- [ ] Daily and weekly views reproduce the reference's compact composition and
      marks using real data, without losing duration, interaction or simultaneity.
- [ ] Colors and ordering come from metadata reused across all four charts.
- [ ] No UI text remains outside the translation system, including SVG,
      tooltips, messages and accessible attributes.
- [ ] Verify Brazilian Portuguese and English, including language switching,
      dates, weekdays, durations, plurals and percentages.
- [ ] Record desktop/mobile visual comparison and review of all available themes
      separately from unit tests; changed-code coverage >=95%.
