# Improvements in this fork

| Area             | Improvement                                                    | Guide                                               |
| ---------------- | -------------------------------------------------------------- | --------------------------------------------------- |
| Navigation       | Responsive Nuxt workspace; five-tab Flutter navigation         | [Web](web/menus.md), [app](app/menus.md)            |
| Care logging     | Last breast, pumping by side, baths and rash-cream information | [Daily care](web/daily-care.md)                     |
| Food             | Reusable foods, individual quantities, ratings and summaries   | [Reports](web/reports.md)                           |
| Units            | Explicit conversions and caregiver preferences                 | [Units](units-and-compatibility.md)                 |
| Medication       | Treatments, quick confirmation and skipped occurrences         | [Medications](web/menus.md#medications)             |
| Planning         | Appointments, medication calendar and countdowns               | [App tools](app/settings.md)                        |
| Development      | Dated milestone achievements and custom milestones             | [Milestones](web/menus.md#developmental-milestones) |
| Flexible records | Custom activities and incident tracking                        | [Web menus](web/menus.md)                           |
| Growth           | WHO overlays, calculated BMI and measurement time              | [Growth](web/reports.md)                            |
| Journal          | Private note attachments and categorized tags                  | [Notes](web/daily-care.md#notes-and-attachments)    |

## Reports, PDFs and milestones

The [report gallery](web/reports.md) shows current BMI/WHO charts, food summaries
and a six-page PDF with a period overview, growth references, care patterns and
milestone details. The [milestone guide](web/milestones.md) follows observations
from the web and app into the achievement report and exported document.

## Related community requests

Implemented directions include bath records (#1112), food tracking (#1032),
last breast (#1012), pumping by side (#949), integrated WHO curves (#975), head
circumference references (#974), explicit growth units (#961), calculated BMI
(#777), weighing time (#863), daily pumping duration (#748) and feeding amounts
by occurrence (#827). These are implementation matches in the fork, not claims
that the upstream issues have been closed.

Custom activities (#217), reflux tracking (#1031), faster medication entry
(#1068) and calendar requests (#408) have scope differences. For example, reflux
intensity is not measured quantity, and scheduled-dose confirmation does not
implement every requested warning or medication picker.

See the [upstream issue tracker](https://github.com/babybuddy/babybuddy/issues)
for the original requests. No claim is made that unrelated timezone, CSRF,
offline-sync or deployment issues are resolved.
