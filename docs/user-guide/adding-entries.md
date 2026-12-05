# Adding Entries

## Adding Activities

### Diaper Change

<video style="max-width: 320px;" autoplay controls loop muted playsinline>
  <source src="../../assets/videos/diaper_change_add.mp4" type="video/mp4">
</video>

From the top navigation bar select the plus sign to add an activity. Select
Diaper Change. If necessary, modify the child or time for the change. Select
whether the diaper is wet, solid, or both, and if add any details such as color,
amount, etc. When complete, select Submit.

### Feeding

<video style="max-width: 320px;" autoplay controls loop muted playsinline>
  <source src="../../assets/videos/feeding_add.mp4" type="video/mp4">
</video>

From the top navigation bar select the plus sign to add an activity. Select
Feeding. If necessary, modify the child, or start/end time for the feeding.
Select the type of food, feeding method, amount, and any notes. When complete,
select Submit.

### Breastfeeding sides

For **Both breasts**, optionally select **Last breast**: left, right, or unknown.
A single-breast feeding uses that side automatically. Bottle and other feeding
methods do not use this field.

The workspace overview shows the latest breastfeeding session for each child,
ordered by end time and then record ID. If that session used both breasts without
a last side, the summary shows **Unknown**. It does not reuse an older side.
Editing, deleting, or backdating an entry updates the summary.

### Pumping amounts

Select **Total only** to record one volume, or **By breast** to enter the left
and right volumes. Enter both sides, using zero for a side with no extraction.
Negative values and a combined amount of zero are rejected. The total is
calculated from the two sides, and reports count the session once.

Older records retain their original total and have unknown side amounts.
Switching to **Total only** clears the side breakdown when saved. An older API
client or import that supplies only the total also clears the breakdown;
updates to notes alone preserve it. Exports include the optional side columns.

### Note

<video style="max-width: 320px;" autoplay controls loop muted playsinline>
  <source src="../../assets/videos/note_add.mp4" type="video/mp4">
</video>

From the top navigation bar select the plus sign to add an activity. Select
Note. If necessary, modify the child the note is for. Enter any details you want
to remember such as a new food tried or vomiting, etc. Modify the time or date
of note as needed. When complete, select Submit.

### Sleep

<video style="max-width: 320px;" autoplay controls loop muted playsinline>
  <source src="../../assets/videos/sleep_add.mp4" type="video/mp4">
</video>

From the top navigation bar select the plus sign to add an activity. Select
Diaper Change. If necessary, modify the child. Select the start time for the
feeding. This time must be prior to the end time. When complete, select Submit.

### Tummy Time

<video style="max-width: 320px;" autoplay controls loop muted playsinline>
  <source src="../../assets/videos/tummy_time_add.mp4" type="video/mp4">
</video>

From the top navigation bar select the plus sign to add an activity. Select
Tummy Time. If necessary, modify the child. Select the start time for the
activity. This time must be prior to the end time. When complete, select Submit.

## Adding Measurements

### BMI

<video style="max-width: 320px;" autoplay controls loop muted playsinline>
  <source src="../../assets/videos/bmi_add.mp4" type="video/mp4">
</video>

### Circumference

<video style="max-width: 320px;" autoplay controls loop muted playsinline>
  <source src="../../assets/videos/head_circumfrence_add.mp4" type="video/mp4">
</video>

### Temperature

<video style="max-width: 320px;" autoplay controls loop muted playsinline>
  <source src="../../assets/videos/temperature_add.mp4" type="video/mp4">
</video>

From the top navigation bar select the plus sign to add an activity. Select
Temperature. If necessary, modify the child or time the temperature was taken.
Input the temperature and enter any notes about the instance. When ready, select
Submit.

### Weight

<video style="max-width: 320px;" autoplay controls loop muted playsinline>
  <source src="../../assets/videos/weight_add.mp4" type="video/mp4">
</video>

From the top navigation bar select the plus sign to add an activity. Select
Weight. If necessary, modify the child or date the child was weighed. Input the
weight and enter any notes about the instance. When ready, select Submit.

## Incidents

In the modern workspace, open **Incidents** to record a situation for a child.
Choose **New entry** in the incidents card, select the child and situation, and
enter when it occurred. Intensity is optional: **Mild**, **Moderate**, or **Severe**;
leave **Not specified** when unknown. Notes are optional.

The initial situations are projectile vomiting, bleeding, fever, reflux, and
severe cough. Use the **Incident situations** card to add other situations.
Recorded incidents appear in the child history and can be edited or deleted with
the corresponding permissions. A situation referenced by an incident cannot be
deleted. Recording fever does not create a temperature measurement.

## Developmental milestones

Open **Developmental milestones** and select a child in the header. **Tracking date** selects the day being reviewed and the date saved when marking an
achievement. It defaults to today in your active time zone.

The page includes the previous calendar month, the selected month and the next
month. Milestones whose reference periods overlap that window appear together
with earlier unrecorded milestones. Earlier unrecorded milestones appear first,
in red with a text label. Each item links to its reference source.

Use **Mark as achieved** to record the selected date. **Undo achievement** removes
that observation. An achievement recorded after a historical date is shown as a
later observation; it is not treated as achieved on the earlier date. Future dates
can be used for planning, but achievements cannot be recorded in the future or
before birth. Older achieved milestones outside the window are not shown.

Viewing requires child and milestone-achievement view permissions. Recording
requires milestone-achievement add and change permissions; undoing requires delete
permission. Permissions follow the existing instance-wide access model.

The initial catalog contains 58 items across Brazilian, WHO, CDC, UNICEF and
Australian references, with different coverage by source. Dates use chronological
age; fractional reference months are approximated between calendar anniversaries.
Reference periods support observation and are not diagnoses of developmental delay.

### Custom milestones and earlier observations

Choose **New milestone** to enter a name, optional description, expected starting
and ending ages in months, and an optional source name/link. Ages may have one
decimal place and must be between 0 and 216 months, with the end no earlier than
the start. Custom milestones are shared by the children in this instance; each
child has separate achievement records. User-entered text is displayed as entered.

Select **Seen before** to provide **First seen on** for the child selected in the
header. The date must be between birth and today. Creation and the earlier
observation are saved together; if either fails, neither is saved.

Existing unrecorded milestones also offer **Seen before**. This saves an earlier
observation without changing **Tracking date**. An observation on or before the
tracking date removes the pending/overdue status for that day.

Creating definitions requires custom-milestone view/add permissions as well as
child and achievement view permissions. Recording an earlier observation also
requires the existing achievement add/change permissions. The creation screen
does not yet provide editing or deletion of custom definitions.
