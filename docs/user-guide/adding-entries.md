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

## Baths

Choose **Activities → Bath**, **Bath** in the mobile quick-add menu, or the add
button on the child's **Last Bath** card. Select the child and when the bath
happened. Notes and tags are optional.

**Activities → Baths** shows the newest entries first and can filter by child
or tag. Use the row actions to edit or delete an entry when your role allows
it. Baths also appear on the timeline for the day they happened.

API clients can list or create baths at `/api/baths/` and read, edit, or delete
a specific entry at `/api/baths/{id}/`. Send the child ID and optionally
`time` (an ISO 8601 timestamp, defaulting to the server's current time),
`notes`, and `tags` (a list of tag names). Filter with `child`, `date`,
`date_min`, `date_max`, or `tags` (comma-separated tag names). The list is ordered newest first by
default.
