# Baby Buddy 3

A guide to the new web workspace and Flutter companion app in the
[jairomr fork](https://github.com/jairomr/babybuddy). This is not the official
upstream Baby Buddy manual.

Use the web workspace to manage records, treatments, reports and accounts.
Use the companion app for quick care logging, reminders and reviewing the day.
Both work with the same compatible server; the app is a separate project from
the original Play Store application.

![Current web overview with fictional records](assets/screenshots/web-overview.jpg)

## Featured workflows

- **[Reports and PDF exports](web/reports.md):** explore growth, food and care
  patterns, then view a real generated PDF using fictional data.
- **[Developmental milestones](web/milestones.md):** reference windows, dated
  achievements, the app tab and inclusion in the care report.

## Find your task

| I want to…                                       | Open                                                          |
| ------------------------------------------------ | ------------------------------------------------------------- |
| Connect and choose a child                       | [Start here](getting-started.md)                              |
| Understand a web menu                            | [Web menu guide](web/menus.md)                                |
| Record feeding, sleep, a diaper change or a bath | [Daily care](web/daily-care.md)                               |
| View growth curves or export a report            | [Reports and growth](web/reports.md)                          |
| Find a tab in the app                            | [App menu guide](app/menus.md)                                |
| Set reminders or change appearance               | [App settings](app/settings.md)                               |
| Understand units and integration differences     | [Units and compatibility](units-and-compatibility.md)         |
| See what changed                                 | [Improvements](improvements.md) and [changelog](changelog.md) |

## Scope

The guide follows the inspected web working tree based on `edcc091e` and app
working tree based on `4d529f3`. Some local account/audit features are marked
**Development** because they are not part of that web release commit.
Menus depend on your permissions and the server version. A hidden menu does
not necessarily mean a feature was removed.

The app currently has **Today, Medicines, Milestones, Activities and Summary**.
Journal is inside Summary. Older screenshots with a separate Journal tab are
not used as the current navigation reference.

All guide screenshots use synthetic data. See [capture scope](screenshots.md)
for the distinction between browser captures and Flutter widget previews.
