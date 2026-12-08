# Measurement units and growth reports

Choose length (cm or in), weight (kg, g or lb), and temperature (°C, °F or K)
in your account settings. Forms display that unit beside the number. Changing
preferences changes presentation, not stored measurements. Growth charts convert
both measurements and WHO reference curves to the selected unit. BMI uses kg/m².

New measurements are stored in cm, kg and K. The `unit` column identifies the
**stored value's unit**, not the unit originally typed. Existing API clients keep
their metric/Celsius contract; temperature values are converted at the API boundary.
CSV imports with an explicit unit are normalized; imports without a unit remain
unclassified.

Schema migrations preserve historical numbers and initialize their units as
unspecified. Unclassified measurements are listed separately in reports and are
not included in growth comparisons or calculated BMI until classified/converted.

## Convert existing measurements

After applying schema migrations, preview conversion with:

```sh
uv run manage.py convert_measurement_units
```

The default assumptions are **kg for weight, cm for length and °C for temperature**.
For a database with different historical units, use `--weight-source`,
`--length-source`, and `--temperature-source`. These defaults apply only to rows
without a recorded unit. A database containing mixed unknown units must first have
those rows classified correctly; one global source setting cannot infer them.

Apply explicitly using a new backup filename:

```sh
uv run manage.py convert_measurement_units --apply --backup /secure/path/measurements-before-conversion.json
```

The command creates a private JSON snapshot of the four measurement tables before
updating them in a transaction. This is a measurement snapshot, not a full database
backup. It refuses to overwrite an existing backup and skips already canonical
rows, so repeated conversion does not add the Celsius offset again. Use
`--database ALIAS` to choose a configured database. Conversion never runs at startup.

## Report controls

- Set boy/girl in the child profile. Weight, height and head circumference use that
  profile for optional WHO curves; turn them off with the report control. An unspecified
  profile does not select a reference automatically. The bundled
  head circumference reference includes P3, P15, P50, P85 and P97; source details are
  in `reports/data/README.md`.
- Weight accepts an optional time, retaining multiple readings on the same date.
- Calculated BMI pairs each weight with the nearest valid height within five
  calendar days before or after it. Same-day readings take priority; equal-distance
  ties use the earlier date. On height dates without a valid weight, an estimate
  uses the nearest valid weight within the same window. Measurements must belong
  to the same child. No estimate is produced when the gap exceeds five days.
  Estimates appear separately from manually entered BMI and are recalculated
  from the source tables without creating BMI records. Viewing it requires weight and height permissions.
- Daily pumping duration splits sessions at local midnight using elapsed time.
- Feeding volumes can be grouped by type or occurrence. Occurrences follow local
  end time and entry ID; absent volumes remain absent rather than becoming zero.

## Reading the new reports

Intervals use separate bars with the two recorded times and an explicit duration.
Daily totals use bars, while feeding and sleep times use one timeline per day.
Select a date to expand its occurrences, or a point/bar to inspect its details.
Period controls filter the display; CSV export includes all retrieved records.

Medication reports use the treatment/calendar system. Confirmed administrations
show their treatment and scheduled time when available. Standalone records remain
separate. Select a medication history to see daily counts or time between its
consecutive administrations. Different treatments are never combined into one
interval. Missing confirmation does not establish that a dose was missed.
