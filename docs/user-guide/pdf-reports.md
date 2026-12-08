# PDF care reports and WHO growth charts

Select a child in the header, open **Reports**, and choose 7, 30 or 90 days,
an end date, and a PDF language. All 28 configured languages are available.
Generation runs in the background; the page shows its progress and a private
download link. Existing files remain available when generation is disabled.

The narrative only includes usable recorded data and permitted topics. Missing
days are not interpreted as missing care. Duration totals include activities that
started within the selected period, clipped at the period end. Completed custom
activities retain their recorded name and development areas. Notes are escaped
and limited in the report; original records remain unchanged.

The **Measurements** screen offers BMI, weight, length/height and head circumference
charts with WHO P3, P15, P50, P85 and P97 references. The PDF includes these curves
when there are usable observations. Reference sex comes from the child's profile;
missing sex never defaults to boys or girls. Existing corrected-age behavior is
preserved when the due date is after the birth date. References are never
extrapolated beyond their bundled age range. Sources are documented in
`reports/data/README.md`.

BMI combines weight and height from the same child, measured at most five days
apart, after converting known units to kg and cm. The same date takes priority,
then the closest measurement; equal distances prefer the earlier date. Height
dates without a valid weight also produce a value when a nearby weight exists. The visible title is **BMI**.
Derived values are not written as manual BMI records. Legacy manual records remain
available separately. Unknown units must be completed in the original record;
they are not guessed. Measurement posture is not recorded, so there is no assumed
standing/lying correction. Charts do not assign clinical classifications.

Only the requesting user can download a PDF, and permissions are checked again
when it is generated and downloaded. PDF files contain a snapshot: editing the
original data does not rewrite an existing PDF; request a new one instead.
There is currently no automatic retention policy or deletion screen for PDFs.
Back up the database and `/config/reports` together.

The Nuxt web interface works on mobile. This feature does not ship a new native
Android build.

## Developmental milestones

Reports include achieved developmental milestones dated within the selected
period, including earlier observations entered later. Each achievement shows
its text, source and expected reference date. The PDF includes every achievement
in that period, without assigning a time of day or diagnosing a delay. Custom
milestones require permission to view their definitions, including when generating
or downloading an existing PDF.

The overview shows pending milestones with a link to tracking and achievement
history. Android limits its overview to unachieved milestones currently within
their expected period. The web achievement report supports 7, 30, 90 days or all
records; these windows end at the latest achievement, as with other reports.

## Growth and breastfeeding context

New reports include weight and height changes (absolute, percentage and daily
rate), the dates compared, and a linear estimate 30 days after the last valid
measurement. This is a descriptive extrapolation, not a clinical growth target.

The latest completed breastfeeding is compared with previous sessions in the preceding
7 days (168 hours) of the same child, excluding the latest session itself. The
report shows the median, central 50% range (Q1–Q3), retained sample size and
excluded outlier count, with the midpoint percentile in the detailed explanation. These are
historical duration statistics, not an assessment of milk intake.

Historical comparisons stop at the report's final date, can use records before
the selected period, and obey the corresponding view permissions. Previously
generated PDFs are unchanged; generate a new report for the added information.

### Infographic cards and WHO references

Weight and height cards highlight the latest measurement, change and 30-day
estimate. A marker compares the latest recorded value with the **P3–P97** band
from the WHO daily weight-for-age or length/height-for-age tables, using the
child's recorded sex and age **at measurement**, in the selected units.
This band is descriptive, not a diagnosis or a substitute for assessment.
Weight-for-age alone does not classify overweight. P3/P97 are percentiles,
not the −2/+2 z-score thresholds.

The comparison follows the existing corrected-age convention when the due date
is after birth. Height references assume recumbent length through day 730 and
standing height from day 731; posture is not recorded, so no automatic posture
correction is applied. Missing profile data, missing reference rows or ages
outside 0–1856 days display an explicit unavailable state.

The breastfeeding card uses the child's previous sessions only, not a WHO
reference for feeding duration. Web and Android share the same server-localized
metrics and provide expandable explanations; PDFs retain those explanations and
source addresses. Existing snapshots and older clients remain compatible.

Sources: [WHO weight-for-age](https://www.who.int/tools/child-growth-standards/standards/weight-for-age),
[WHO length/height-for-age](https://www.who.int/tools/child-growth-standards/standards/length-height-for-age),
[expanded-table instructions](https://cdn.who.int/media/docs/default-source/child-growth/child-growth-standards/indicators/instructions-en.pdf),
[Interpreting Growth Indicators](https://iris.who.int/bitstream/handle/10665/43601/9789241595070_C_eng.pdf).

Outlier filtering applies once to the historical comparison sample only, using
Q1 − 1.5 × IQR and Q3 + 1.5 × IQR. Values on the fences remain included.
Quartiles and percentiles are recalculated after filtering; original records
remain available. The current session is always assessed. With fewer than four
previous sessions or zero IQR, no filtering is applied. These are explicit
application safeguards, not WHO clinical sample-size recommendations.

The 7-day window is a product choice. WHO recommends responsive breastfeeding
on demand and does not define this duration statistic. Statistical methodology:
[NIST box plots and fences](https://www.itl.nist.gov/div898/handbook/eda/section3/boxplot.htm)
and [inclusive type-7 quantiles](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/quantile.html).

The estimated BMI card shows weight divided by length/height squared, in kg/m²,
with the two source measurements and their dates. It uses the existing application
window of up to five days, not a WHO-recommended matching interval. The WHO
BMI-for-age P3–P97 band is descriptive, depends on age and sex, and is not a
nutritional diagnosis. Measurement posture is not recorded, so no automatic
standing/lying correction is applied. Both weight and height permissions are
required; records after the report cutoff are excluded.
