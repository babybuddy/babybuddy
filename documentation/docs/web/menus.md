# Web menu guide

This inventory follows the current sidebar and workspace routing. Resource
menus and create/edit actions depend on model permissions. The child selector
in the header provides context across the workspace.

## Overview

![Overview: current web workspace with synthetic data](../assets/screenshots/web-overview.jpg)

Start here for a daily care summary, recent records, time since care activities
and quick actions. Review upcoming care and the child context before starting a
timer or opening a form. Recency indicators use configured intervals; they do
not infer that an unrecorded activity did not happen.

**Improvement:** brings care shortcuts, recent details and upcoming care into
one workspace instead of requiring a visit to each history list.

## Custom activities

![Custom activities: current web workspace with synthetic data](../assets/screenshots/web-custom-activities.jpg)

Build a reusable catalog with categories, development areas, instructions and
custom fields. Open an activity, start a realization, then finish it with the
actual end time, answers and notes. Review the activity's own history.
Archiving a definition preserves its recorded history.

**Improvement:** allows families to define activities without adding a new
hard-coded care model. Custom activities remain distinct from native sleep,
feeding and bath records.

## Developmental milestones

![Developmental milestones: current web workspace with synthetic data](../assets/screenshots/web-milestones.jpg)

Review expected windows and recorded achievements for the selected child.
Record the actual achievement date, including an earlier observation, or add
a custom milestone. Review the source information before interpreting a window.

**Improvement:** keeps dated achievements and their references together.
An overdue highlight does not diagnose a developmental delay.

## Incidents

![Incidents: current web workspace with synthetic data](../assets/screenshots/web-incidents.jpg)

Use **Incidents** to record a situation, time, optional intensity and notes.
The situation catalog includes entries such as reflux and can be extended.
Open history to review or correct a record with the required permissions.

**Improvement:** structured incident history and reporting. Intensity is not a
measured volume, and logging fever does not automatically create a temperature
measurement.

## Calendar

![Calendar: current web workspace with synthetic data](../assets/screenshots/web-calendar.jpg)

Move between months, select a day and review its appointments and medication
doses. Create an event for a visit or appointment; use treatment actions for a
medication schedule. Record administration using the appropriate dose action.

**Improvement:** upcoming events and treatment doses share a calendar and daily
agenda. This is not a guarantee that every native activity is a calendar event.

## Measurements

![Measurements: current web workspace with synthetic data](../assets/screenshots/web-measurements.jpg)

Open weight, height, head circumference, temperature or BMI. Enter the value
using the displayed unit; weight also supports an optional measurement time.
Manual BMI records remain distinct from calculated estimates.

**Improvement:** explicit units and consistent conversion. See
[units](../units-and-compatibility.md) and [growth reports](reports.md).

## Activities

![Activities: current web workspace with synthetic data](../assets/screenshots/web-activities.jpg)

Choose a native activity: feeding, diaper change, pumping, sleep, tummy time,
bath or note. Open the corresponding form or record list. Notes support photos
and files. See [daily care](daily-care.md) for the differences between workflows.

**Improvement:** care forms stay inside the new workspace, with direct choices
and shared child context.

## Timers

![Timers: current web workspace with synthetic data](../assets/screenshots/web-timers.jpg)

Start a stopwatch immediately or set its name and start time. When finishing,
choose the care record it should become and complete the form. Reusable
countdowns are a separate workflow: they count toward a target rather than
measure elapsed time. A countdown is not automatically a feeding or sleep entry.

## Medications

![Medications: current web workspace with synthetic data](../assets/screenshots/web-medications.jpg)

Use upcoming doses for scheduled care, treatment management for recurring
instructions, and history for administrations. **Given now** and **Given earlier**
record actual administration time. A skipped dose is explicitly not given;
it must not be counted as an administered medication.

**Improvement:** reuses treatment details and separates planned time, actual
administration and skipped outcomes.

## Activity history

![Activity history: current web workspace with synthetic data](../assets/screenshots/web-history.jpg)

Review saved events in the shared history, narrow the list using the controls
available for that view, and open records for details or corrections.
Use pagination to inspect older entries. Dedicated custom-activity and medication
views may carry additional information beyond the shared history.

## Reports

![Reports: current web workspace with synthetic data](../assets/screenshots/web-reports.jpg)

Choose a report and child, set its date range, and inspect the chart or details.
Growth reference controls, food summaries and PDF generation are explained in
[Reports and growth](reports.md). Reports now have their own Nuxt workspace;
the older documentation saying their migration is deferred is obsolete.

## Children

![Children: current web workspace with synthetic data](../assets/screenshots/web-children.jpg)

Manage child profiles and select the relevant child before recording care.
Profile data includes identity, birth information and the reference settings
used by supported reports. Care intervals and diaper targets affect relevant
summary indicators; they do not rewrite previous care events.

## Tags, account and administration

**Tags**, **Tag categories**, **Account and settings**, **Site settings**,
**Users**, and the development **Audit trail** are described in
[Account and administration](account.md). **Sign out** ends the web session.
