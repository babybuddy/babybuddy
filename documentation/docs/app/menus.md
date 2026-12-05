# The app's five main tabs

Current navigation is **Today → Medicines → Milestones → Activities → Summary**.
On wider displays these destinations may appear in a rail. Select the child
before opening an editor; data availability depends on the connected server.

## Today

![Today: current Flutter widget preview with synthetic data](../assets/screenshots/app/today-events-age-light.png){ width="320" }

Review upcoming alerts and recent care, start an elapsed timer or open a quick
entry. Feeding, sleep, pumping and tummy time can use start/finish flows; diaper
changes, food, baths and notes have dedicated quick-entry workflows where
supported. Open Events or Countdowns for their separate tools.

**Improvement:** direct care actions and context about the selected child are
available without repeatedly opening a full web form.

## Medicines

![Medicines: current Flutter widget preview with synthetic data](../assets/screenshots/app/medicines-current-light.png){ width="320" }

Switch between today and the next three days. On a scheduled dose, use the
action for giving it now or recording an earlier administration. If offered by
the server, **Skip** records a not-given outcome after confirmation. Skipping
one occurrence does not cancel the whole treatment or create an administration.

**Improvement:** reuses scheduled treatment details and keeps actual time
distinct from planned time. Empty means no doses in the selected window; it is
not proof that no treatments exist.

## Milestones

![Milestones: current Flutter widget preview with synthetic data](../assets/screenshots/app/milestone-tab-pending-light.png){ width="320" }

Move through the displayed period and use **All**, **Pending** or **Achieved**.
Inspect the milestone's source and reference window. Mark an achievement or
record that it was observed earlier, using the actual date.

**Improvement:** a dedicated tab keeps observations and achievements together.
A highlighted overdue window is not a diagnosis.

## Activities

![Activities: current Flutter widget preview with synthetic data](../assets/screenshots/app/activities-shortcuts-light.png){ width="320" }

This tab is for reusable custom activities, not a renamed diary. Use **Catalog**
to find an activity, **In progress** to resume/finish one, and **History** to
review completed entries. Where allowed, create activities, categories and
development areas. Use the platform-management link for richer configuration
of custom fields and instructions.

**Improvement:** custom activities can be started and finished in the app.
The older web-only specification does not describe the entire current app
working tree. Server support and permissions still determine available actions.

## Summary, including Journal

![Summary, including Journal: current Flutter widget preview with synthetic data](../assets/screenshots/app/summary-journal-light.png){ width="320" }

Review daily counts, recorded duration and time since care events. The feeding
interval uses the end of the previous feeding. Active timers are separate from
completed records. The **Journal** is part of this tab: inspect entries, load
older ones, add a note or open the web platform where offered.

**Improvement:** the daily summary and journal share a destination. There is no
separate Journal tab in the current five-tab navigation.

See [calendar, alerts and settings](settings.md) for controls outside the tabs.

### Journal within Summary

![Journal content inside Summary](../assets/screenshots/app/journal-combined-light.png){ width="320" }
