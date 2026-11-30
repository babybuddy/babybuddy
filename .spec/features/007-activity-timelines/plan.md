# 007 — Technical Plan

References: [spec](spec.md), [tasks](tasks.md).

New read projection in dashboard/activity_charts.py: period validation
(up to 31 days), child/model permissions, interval intersection and active timers
associated with the child. Separate Ninja router at /api/v2/activity-charts/.
No changes to tables, migrations or DRF contracts; the previous endpoint is preserved.
Type/color metadata comes from the backend, with settings overrides.

Frontend: pure functions in lib/activityCharts.ts for local boundaries, clipping,
stacking, interval sweeping and SVG geometry. Separate types and metadata.
A composable manages HTTP, the clock and response concurrency. Rendering components
receive projections through props, without knowledge of the API or Django models.
Shared ChartFrame, ChartLegend, ChartTooltip, DateNavigation, ActivityIcon and
ThemeToggle; four independent charts composed by ActivityCharts.
Native SVG and CSS, without a chart library or external service.

Pure tests with real intervals, boundaries, percentage totals and midnights;
ORM unit tests with mocks, authorization/filter/contract integrations. Vitest covers
real components, interaction, theme, clock and out-of-order responses. Measure all
files in .coveragerc.unit and vitest.config.ts, separately from integration.
Heavy builds/tests on Jatobá's remote Docker. Deploy by digest with an online
backup of k3s SQLite; retain the PVC and verify counts before/after.

## Visual and localization revision — planned only

Use the reference preserved in the spec to adjust TimelinePlot and its daily/weekly
wrappers, sharing scale, spacing, bars and markers. Preserve the pure clipping and
overlap processing; change only the geometry required and cover its changes with
tests. Colors and ordering remain in the metadata projection, with the same
contract for all charts.

Audit strings and formatting across the frontend, including SVG components,
menus and states. Use existing Django catalogs and carry messages in the session
contract; the active language/time zone must reach shared formatters and requests.
Keep duration calculation separate from its translated presentation.
No ad hoc translations or second Portuguese dictionary inside components.

Test pt-BR and English with a controlled clock and session, including interpolation,
plurals, units, percentages and accessible text. Check the reference in a browser
with real data on desktop/mobile and all exposed themes. Tests from the initial
delivery do not replace this revision's validation. This documentation revision
defines no new endpoint or persistence change.
