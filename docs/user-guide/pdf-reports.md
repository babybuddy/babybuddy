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

The latest completed breastfeeding is compared with up to 15 previous sessions
of the same child. The report shows the sample size, duration range and midpoint
percentile, excluding the latest session from the comparison sample. These are
historical duration statistics, not an assessment of milk intake.

Historical comparisons stop at the report's final date, can use records before
the selected period, and obey the corresponding view permissions. Previously
generated PDFs are unchanged; generate a new report for the added information.
