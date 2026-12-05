# Custom Activities

Open **Custom activities** in the Nuxt workspace. Access and actions depend on
Django view/add/change permissions for each custom activity resource. Recording
activities also requires permission to view children.

1. Add an **Activity category**, such as Movement and exploration.
2. Add a **Development area**, such as Gross motor coordination.
3. Create an activity, such as Playing with a ball. Select its category and areas,
   optionally add guidance, materials, age range and suggested duration.
4. Add custom fields when needed: text, long text, number, yes/no or choice.
5. Select a child and press **Start activity** in the catalog.
6. Open **In progress**, press **Finish activity**, complete answers and notes,
   then **Finish and save**. The end time is captured when finishing begins.
7. View each completed realization and its measured duration in **History**.

Reloading the page restores running activities from the server. Starting the same
activity again creates another realization. Multiple activities may run together.
Suggested duration is guidance only; actual duration comes from start/end times.

Editing an activity creates a new revision. Existing realizations keep the original
name, category, guidance and field definitions. Archive catalog items to stop new
use while retaining history. Archived items can be shown and edited in the catalog.

The current web increment does not provide manual backdated entries, editing or
deleting completed realizations, unified timeline/recency, import/export or Android
screens. Local pending drafts use session storage and are not an offline sync queue.

## Reports

In **Reports**, choose **Custom activities** to view completed activity counts or
daily duration. Counts belong to the start date; duration is split at local midnight
using actual elapsed time. Running activities are excluded. Historical activity and
category names identify each series. Select a child and use the existing period,
table and export controls. Periods end at the latest recorded date.

The **Incidents** topic shows daily counts by situation. These are recorded events,
not a clinical assessment. Both topics require permission to view the corresponding
records and children. Empty reports remain empty until records are saved.

## Daily overview

The overview includes an incident count with the latest situation on the selected
day, and a custom activity card with completed counts, time spent during that day
and the number currently running. Counts use the activity start date; elapsed time
is clipped to the selected local day. Running counts describe the current state.
Only resources you can view appear; choose a child or all children as usual.

Events and medication cards have independent **Collapse** and **Expand** buttons.
Their headers retain the item count while collapsed. Expanding restores the existing
editing and confirmation controls. Collapse state survives automatic refresh while
the view stays mounted; it is not saved after leaving or reloading the page.
