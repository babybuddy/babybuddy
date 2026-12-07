# Reports and growth

Open **Reports**, select the child and date range, then choose a report. Access
depends on the relevant record permissions. A chart summarizes recorded data;
an empty period does not prove no care occurred.

## Reports in action

These examples use fictional records for Robin Demo. They show the current
implementation, not a mockup or a child's real health history.

![PDF report ready in the web workspace](../assets/screenshots/web-pdf-ready.jpg)

## Report families

| Family               | What you can review                                           |
| -------------------- | ------------------------------------------------------------- |
| Growth               | Weight, height, head circumference, BMI and temperature       |
| Feeding              | Quantities, duration, intervals, times, foods and preferences |
| Diapers              | Recorded amounts, daily types and intervals                   |
| Pumping              | Expressed volume and daily pumping duration                   |
| Sleep and tummy time | Sleep pattern, daily sleep duration and tummy time            |
| Medication           | Administered doses and intervals                              |
| Incidents            | Daily incidents by situation                                  |
| Custom activities    | Completed counts and recorded durations                       |
| Milestones           | Dated achievements                                            |

## WHO references and calculated BMI

Supported growth reports show WHO references alongside the child's values,
using the child's reference profile. Turn references off to inspect only the
recorded/calculated series. Measurement and reference curves use matching
display units. Missing reference profile or unknown measurement units may
prevent an appropriate overlay or calculation.

Calculated BMI pairs valid weight and height values from the same child.
Same-day values take priority; nearby measurements can be paired within an
inclusive five-day window before or after. It does not fabricate a daily
measurement series, overwrite manual BMI, or persist calculated estimates as
new manual records.

![BMI controls, period and reference settings](../assets/screenshots/web-bmi-who.jpg)

![Calculated BMI with WHO percentile curves](../assets/screenshots/web-bmi-who-chart.jpg)

## Food summaries

Review meal frequency, recorded ratings and quantities. Weight and volume totals
are separate. Unrated foods do not receive a zero rating, and quantities with
unknown units are not added to known-unit food totals. Rankings summarize
recorded observations, not nutritional adequacy or guaranteed consumption.

![Food summary with separate quantities and caregiver ratings](../assets/screenshots/web-food-summary.jpg)

## Developmental achievements

Reports also show achieved milestones with their actual observation date,
reference source and expected date. See the [milestone guide](milestones.md).

![Dated milestone achievements and reference sources](../assets/screenshots/web-milestone-achievements.jpg)

## PDF reports

Request a report for the child and period, then wait for background generation
and download the result when ready. Generation needs the configured worker
infrastructure; opening the web interface alone does not establish that a worker
is running. New reports can include narrative summaries, food information and
milestone achievement dates/sources.

**What improved:** dedicated charts in the new workspace, integrated reference
curves, explicit units and shareable reports instead of isolated dashboard cards.

### Inside an exported report

Choose **7, 30, 90, 180 or 365 days**, an end date, the PDF language and a theme:
**Current**, **Blue keepsake** or **Pink keepsake**. Theme selection is independent
of the child's reference profile and does not change WHO comparisons. The generated
report combines a period overview with the topics for which usable records
exist: growth, care patterns, foods and developmental achievements. It does not
fill gaps with invented care events. Growth pages can include WHO reference
curves; food pages keep weight and volume separate; milestone details retain
the observation date and source.

[Open the complete fictional example PDF](../assets/reports/synthetic-care-report.pdf).
This is a six-page example produced before theme selection and the sleep clock were added.
For this documentation preview, generation was invoked locally against the
isolated fixture database; it does not validate production queue delivery.

**Period overview**

![PDF overview and recorded feeding quantities](../assets/reports/pdf-overview.png){ width="600" }

**Growth references**

![PDF weight chart with WHO reference percentiles](../assets/reports/pdf-growth.png){ width="600" }

**Calculated BMI and developmental milestones**

![PDF BMI and milestone summary](../assets/reports/pdf-bmi-milestones.png){ width="600" }

**Milestone dates, sources and food detail**

![PDF achievement details and food summaries](../assets/reports/pdf-food-milestones.png){ width="600" }

### Growth changes and breastfeeding comparisons

Weight and height reports, the overview and PDF reports explain the change
between the latest two valid measurements on different dates. Values follow
the profile's units. The estimate extends that daily rate for 30 days after
the latest measurement; its date is explicit. It is a mathematical extrapolation,
not a clinical prediction or a growth target. Unknown units and nonpositive
measurements are excluded. With insufficient data, no estimate is shown.

Breastfeeding analysis compares the latest completed breastfeeding session with
up to 15 earlier sessions for the same child, ordered by completion time. It
shows whether the duration is within their range, the actual sample size and
its empirical percentile. Equal durations receive the midpoint rank. A
percentile describes this child's recorded history, not milk intake or
nutritional adequacy. Bottle feeds are excluded.

The overview uses its selected date as the cutoff. PDF reports use the report's
final date and may use earlier measurements or sessions outside the report
period; the dates are displayed. The Android summary and measurement reports
consume the same server-calculated narratives. Existing downloaded PDFs retain
their original snapshot; generate a new report to include these analyses.

### Breastfeeding sides and readable quantities in PDFs

New PDFs compare how often each breast was used and show the most used side,
including ties. A session using both breasts counts once for each side. Time
is shown separately for left-only, right-only and both-breast sessions: the
application does not infer separate times inside a bilateral session.

Durations use hours, minutes and seconds, including breastfeeding comparisons.
Feeding quantities identify their type (such as formula or breast milk) and
unit, with separate charts for volume and weight. Missing quantities remain
unknown; breastfeeding duration is never converted into milk volume. Existing
PDF downloads keep their original content; generate a new report for these changes.

Incident sections list every recorded incident in the selected period, with the
local date and time, situation, recorded intensity and notes. Missing intensity
stays unspecified. The table preserves all incidents rather than selecting only
five recent entries, and does not infer a clinical diagnosis.

### A 24-hour sleep clock

The clock uses the last **90 days ending on the report's end date**, even for a
shorter or annual report. Its sun half represents 06:00–18:00; its moon half
represents 18:00–06:00. Sessions are grouped by their local start time.

Separate arcs and labels show average start and end times for daytime and night
sleep, with average session duration and the number of sessions and recorded days.
Clock times use circular means so that times around midnight are handled correctly.
At least two completed sessions per group are needed. Open or incomplete sessions
at the cutoff are excluded and counted. These are descriptive summaries, not sleep
targets or a claim that the child slept continuously throughout an arc.

The PDF API accepts `theme: "current"`, `"blue"` or `"pink"` (default `"current"`)
and an integer `days` from 1 through 365. The report list includes available themes,
suggested periods and `max_days`. Existing generated PDFs retain their snapshots.
