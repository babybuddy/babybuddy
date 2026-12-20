"""Translated workspace strings shared with the Nuxt client."""

from django.utils.translation import gettext as _
from core.milestones.messages import messages as milestone_messages
from babybuddy.app_release_messages import messages as app_release_messages


def messages():
    return {
        **app_release_messages(),
        "As-needed reminder": _("As-needed reminder"),
        "As needed with reminders": _("As needed with reminders"),
        "Record only, without reminders": _("Record only, without reminders"),
        "No end date": _("No end date"),
        "Inactive": _("Inactive"),
        "Activate": _("Activate"),
        "Deactivate": _("Deactivate"),
        "No treatments.": _("No treatments."),
        "Could not save. Refresh and try again.": _(
            "Could not save. Refresh and try again."
        ),
        "Enable notifications on this device to receive care alerts when the page is closed.": _(
            "Enable notifications on this device to receive care alerts when the page is closed."
        ),
        "Quantity": _("Quantity"),
        "Diaper inventory": _("Diaper inventory"),
        "Choose the current size to start tracking stock.": _(
            "Choose the current size to start tracking stock."
        ),
        "Diaper stock is empty.": _("Diaper stock is empty."),
        "Low diaper stock": _("Low diaper stock"),
        "Current size": _("Current size"),
        "Available diapers": _("Available diapers"),
        "Average daily consumption": _("Average daily consumption"),
        "Estimated stock duration": _("Estimated stock duration"),
        "Estimated depletion date": _("Estimated depletion date"),
        "Stock needs reconciliation.": _("Stock needs reconciliation."),
        "Book balance": _("Book balance"),
        "Stock by size": _("Stock by size"),
        "Brazilian size labels. Fit and international equivalents vary by manufacturer.": _(
            "Brazilian size labels. Fit and international equivalents vary by manufacturer."
        ),
        "Diaper size": _("Diaper size"),
        "Stock operation": _("Stock operation"),
        "Add diapers": _("Add diapers"),
        "Correct stock total": _("Correct stock total"),
        "Correction reason": _("Correction reason"),
        "Save stock": _("Save stock"),
        "Diaper size and alerts": _("Diaper size and alerts"),
        "Alert lead time (days)": _("Alert lead time (days)"),
        "Save diaper preferences": _("Save diaper preferences"),
        "Size history": _("Size history"),
        "Select a valid diaper size.": _("Select a valid diaper size."),
        "Alert days must be between 0 and 365.": _(
            "Alert days must be between 0 and 365."
        ),
        "Enter a whole quantity between 0 and 1000000.": _(
            "Enter a whole quantity between 0 and 1000000."
        ),
        "Enter at least one diaper.": _("Enter at least one diaper."),
        "Explain the stock correction.": _("Explain the stock correction."),
        "Your diaper stock in size %(size)s is empty.": _(
            "Your diaper stock in size %(size)s is empty."
        ),
        "Device notifications": _("Device notifications"),
        "User": _("User"),
        "Resource": _("Resource"),
        "All resources": _("All resources"),
        "connected app": _("connected app"),
        "name": _("name"),
        "created at": _("created at"),
        "revoked at": _("revoked at"),
        "user": _("user"),
        "Audit trail": _("Audit trail"),
        "Changes and access events recorded since auditing was enabled.": _(
            "Changes and access events recorded since auditing was enabled."
        ),
        "Action": _("Action"),
        "All actions": _("All actions"),
        "From date": _("From date"),
        "Until date": _("Until date"),
        "Resource identifier": _("Resource identifier"),
        "For example: core.feeding": _("For example: core.feeding"),
        "Record ID": _("Record ID"),
        "Child ID": _("Child ID"),
        "Apply filters": _("Apply filters"),
        "The end date must be on or after the start date.": _(
            "The end date must be on or after the start date."
        ),
        "No audit events match these filters.": _(
            "No audit events match these filters."
        ),
        "System or unauthenticated access": _("System or unauthenticated access"),
        "System": _("System"),
        "Web interface": _("Web interface"),
        "Connected app": _("Connected app"),
        "View changes": _("View changes"),
        "Before": _("Before"),
        "After": _("After"),
        "Audit pagination": _("Audit pagination"),
        "Page %(page)s of %(pages)s": _("Page %(page)s of %(pages)s"),
        "Only the selected child": _("Only the selected child"),
        "Relationships changed": _("Relationships changed"),
        "Signed in": _("Signed in"),
        "Signed out": _("Signed out"),
        "Sign-in failed": _("Sign-in failed"),
        "App connected": _("App connected"),
        "App token replaced": _("App token replaced"),
        "App access revoked": _("App access revoked"),
        "Password changed": _("Password changed"),
        "Credential changed": _("Credential changed"),
        "Private value changed": _("Private value changed"),
        "Relationships": _("Relationships"),
        "Invalid audit filters.": _("Invalid audit filters."),
        "Deleted": _("Deleted"),
        "Updated": _("Updated"),
        "Foods and preferences": _("Foods and preferences"),
        "Food item": _("Food item"),
        "%(days)s days": _("%(days)s days"),
        "Unsupported period.": _("Unsupported period."),
        "Most frequent food": _("Most frequent food"),
        "Highest rated food": _("Highest rated food"),
        "Largest recorded weight": _("Largest recorded weight"),
        "Largest recorded volume": _("Largest recorded volume"),
        "Recorded meals: %(count)s": _("Recorded meals: %(count)s"),
        "Tied results": _("Tied results"),
        "Other tied foods: %(count)s": _("Other tied foods: %(count)s"),
        "Feeding quantities": _("Feeding quantities"),
        "Food and feeding summary": _("Food and feeding summary"),
        "Feedings started in the period": _("Feedings started in the period"),
        "Different foods": _("Different foods"),
        "Breastfeeding time": _("Breastfeeding time"),
        "Recorded volume": _("Recorded volume"),
        "Recorded weight": _("Recorded weight"),
        "Foods in this period": _("Foods in this period"),
        "Uses / days": _("Uses / days"),
        "Recorded quantity": _("Recorded quantity"),
        "Average rating": _("Average rating"),
        "Last recorded": _("Last recorded"),
        "Not rated": _("Not rated"),
        "Not recorded": _("Not recorded"),
        "Ratings: %(count)s": _("Ratings: %(count)s"),
        "%(rating)s/5 \u00b7 Ratings: %(count)s": _(
            "%(rating)s/5 \u00b7 Ratings: %(count)s"
        ),
        "Amounts with unknown units are excluded from totals.": _(
            "Amounts with unknown units are excluded from totals."
        ),
        "Quantities describe recorded amounts, not confirmed consumption. Ratings reflect the observations entered by caregivers.": _(
            "Quantities describe recorded amounts, not confirmed consumption. Ratings reflect the observations entered by caregivers."
        ),
        "No feedings recorded in this period.": _(
            "No feedings recorded in this period."
        ),
        "View feeding reports": _("View feeding reports"),
        "%(minutes)s min": _("%(minutes)s min"),
        "Amount": _("Amount"),
        "Remove": _("Remove"),
        "How much did the child like it?": _("How much did the child like it?"),
        "Rating %(rating)s out of 5": _("Rating %(rating)s out of 5"),
        "Clear rating": _("Clear rating"),
        "Rating: %(rating)s/5": _("Rating: %(rating)s/5"),
        "Search foods": _("Search foods"),
        "Foods": _("Foods"),
        "Quick access": _("Quick access"),
        "No food found. Use Add food to create it.": _(
            "No food found. Use Add food to create it."
        ),
        "Food name": _("Food name"),
        "Previously used foods": _("Previously used foods"),
        "Remove food": _("Remove food"),
        "Add food": _("Add food"),
        "Breastfeeding duration": _("Breastfeeding duration"),
        "Last recorded activity: %(elapsed)s": _("Last recorded activity: %(elapsed)s"),
        "Language": _("Language"),
        "Unable to change language. Please try again.": _(
            "Unable to change language. Please try again."
        ),
        **milestone_messages(),
        "BMI": _("BMI"),
        "Calculated from weight and height measured up to five days apart. No clinical classification.": _(
            "Calculated from weight and height measured up to five days apart. No clinical classification."
        ),
        "Record weight and height on the same date to estimate BMI.": _(
            "Record weight and height on the same date to estimate BMI."
        ),
        "Portuguese": _("Portuguese"),
        "English": _("English"),
        "PDF language": _("PDF language"),
        "PDF theme": _("PDF theme"),
        "Current theme": _("Current theme"),
        "Blue keepsake": _("Blue keepsake"),
        "Pink keepsake": _("Pink keepsake"),
        "180 days": _("180 days"),
        "365 days (1 year)": _("365 days (1 year)"),
        "A story of care": _("A story of care"),
        "PDF care reports": _("PDF care reports"),
        "Generate a visual PDF with the meaningful moments and patterns in your records.": _(
            "Generate a visual PDF with the meaningful moments and patterns in your records."
        ),
        "Report generation is disabled.": _("Report generation is disabled."),
        "End date": _("End date"),
        "Requesting report…": _("Requesting report…"),
        "Generate PDF": _("Generate PDF"),
        "Care report": _("Care report"),
        "%(days)s days ending %(date)s": _("%(days)s days ending %(date)s"),
        "Download PDF": _("Download PDF"),
        "Your generated PDFs will appear here.": _(
            "Your generated PDFs will appear here."
        ),
        "Queued": _("Queued"),
        "Analyzing records": _("Analyzing records"),
        "Building PDF": _("Building PDF"),
        "Ready to download": _("Ready to download"),
        "Report generation failed. Please try again.": _(
            "Report generation failed. Please try again."
        ),
        "Unable to generate the report.": _("Unable to generate the report."),
        "The end date cannot be in the future.": _(
            "The end date cannot be in the future."
        ),
        "The report is not ready.": _("The report is not ready."),
        "%(start)s to %(end)s": _("%(start)s to %(end)s"),
        "The period at a glance": _("The period at a glance"),
        "Records cover %(active)s of %(days)s days in this period.": _(
            "Records cover %(active)s of %(days)s days in this period."
        ),
        "This story reflects recorded care. Days without records do not mean care did not happen. Only topics with usable data are included.": _(
            "This story reflects recorded care. Days without records do not mean care did not happen. Only topics with usable data are included."
        ),
        "%(count)s records across %(days)s days.": _(
            "%(count)s records across %(days)s days."
        ),
        "The most frequently recorded time window was %(window)s.": _(
            "The most frequently recorded time window was %(window)s."
        ),
        "Recorded duration: %(value)s %(unit)s.": _(
            "Recorded duration: %(value)s %(unit)s."
        ),
        "Recorded events by day or week. A dash means no records in that interval.": _(
            "Recorded events by day or week. A dash means no records in that interval."
        ),
        "Recent recorded moments": _("Recent recorded moments"),
        "Activity records describe opportunities to play and explore, not developmental milestones. This report does not make clinical assessments.": _(
            "Activity records describe opportunities to play and explore, not developmental milestones. This report does not make clinical assessments."
        ),
        "Baby Buddy | Care report": _("Baby Buddy | Care report"),
        "Activities and discoveries": _("Activities and discoveries"),
        "Select a child at the top of the page before saving.": _(
            "Select a child at the top of the page before saving."
        ),
        "This record remains linked to %(child)s.": _(
            "This record remains linked to %(child)s."
        ),
        "This record is not assigned to a child.": _(
            "This record is not assigned to a child."
        ),
        "Last bath": _("Last bath"),
        "Bath history": _("Bath history"),
        "No baths recorded.": _("No baths recorded."),
        "Expand": _("Expand"),
        "Collapse": _("Collapse"),
        "Expand {name}": _("Expand {name}"),
        "Collapse {name}": _("Collapse {name}"),
        "Latest incident in the selected day": _("Latest incident in the selected day"),
        "No incidents in the selected day.": _("No incidents in the selected day."),
        "View incidents": _("View incidents"),
        "View activities": _("View activities"),
        "Completed activities started in the selected day": _(
            "Completed activities started in the selected day"
        ),
        "Completed activity time in the selected day": _(
            "Completed activity time in the selected day"
        ),
        "Currently in progress": _("Currently in progress"),
        "Incidents": _("Incidents"),
        "Name": _("Name"),
        "Description": _("Description"),
        "Start time": _("Start time"),
        "End time": _("End time"),
        "Custom activities": _("Custom activities"),
        "Custom activity": _("Custom activity"),
        "Activity category": _("Activity category"),
        "Activity categories": _("Activity categories"),
        "Development area": _("Development area"),
        "Development areas": _("Development areas"),
        "Activity catalog": _("Activity catalog"),
        "Discover, repeat and record activities together.": _(
            "Discover, repeat and record activities together."
        ),
        "Search activities": _("Search activities"),
        "New activity": _("New activity"),
        "View activity": _("View activity"),
        "Activity details": _("Activity details"),
        "Start activity": _("Start activity"),
        "Finish activity": _("Finish activity"),
        "Finish and save": _("Finish and save"),
        "Checklist": _("Checklist"),
        "Not completed": _("Not completed"),
        "Task name": _("Task name"),
        "Add task": _("Add task"),
        "Remove task": _("Remove task"),
        "Repeat weekly": _("Repeat weekly"),
        "Next activity": _("Next activity"),
        "Repetition paused": _("Repetition paused"),
        "Start scheduled activity": _("Start scheduled activity"),
        "Skip today": _("Skip today"),
        "Pause repetition": _("Pause repetition"),
        "Time": _("Time"),
        "Select a child to start an activity.": _(
            "Select a child to start an activity."
        ),
        "No activities found. Create categories, areas and your first activity.": _(
            "No activities found. Create categories, areas and your first activity."
        ),
        "Create an activity category first.": _("Create an activity category first."),
        "No records yet.": _("No records yet."),
        "Show archived": _("Show archived"),
        "Materials": _("Materials"),
        "Precautions": _("Precautions"),
        "Minimum age in months": _("Minimum age in months"),
        "Maximum age in months": _("Maximum age in months"),
        "Suggested duration in minutes": _("Suggested duration in minutes"),
        "Custom fields": _("Custom fields"),
        "Field label": _("Field label"),
        "Field type": _("Field type"),
        "Short text": _("Short text"),
        "Long text": _("Long text"),
        "Number": _("Number"),
        "Yes or no": _("Yes or no"),
        "Single choice": _("Single choice"),
        "Required": _("Required"),
        "Option label": _("Option label"),
        "Add option": _("Add option"),
        "Add at least one option.": _("Add at least one option."),
        "Remove field": _("Remove field"),
        "Add field": _("Add field"),
        "Preview form": _("Preview form"),
        "Create": _("Create"),
        "Icon": _("Icon"),
        "In progress": _("In progress"),
        "Movement and exploration": _("Movement and exploration"),
        "Sensory discovery": _("Sensory discovery"),
        "Music and rhythm": _("Music and rhythm"),
        "Stories and conversations": _("Stories and conversations"),
        "Building and creating": _("Building and creating"),
        "Imagination and pretend play": _("Imagination and pretend play"),
        "Outings and nature": _("Outings and nature"),
        "Connection and calm": _("Connection and calm"),
        "Unable to restore the activity draft.": _(
            "Unable to restore the activity draft."
        ),
        "Unable to save the activity draft.": _("Unable to save the activity draft."),
        "This record changed or already exists. Refresh and try again.": _(
            "This record changed or already exists. Refresh and try again."
        ),
        "Check the activity fields and times.": _(
            "Check the activity fields and times."
        ),
        "Select valid development areas.": _("Select valid development areas."),
        "This category is archived.": _("This category is archived."),
        "This development area is archived.": _("This development area is archived."),
        "Clear": _("Clear"),
        "Follow the recorded measurements over time. Select a point to see its exact value.": _(
            "Follow the recorded measurements over time. Select a point to see its exact value."
        ),
        "Each bar is an observed interval, not a recommended schedule. Missing entries can make intervals appear longer.": _(
            "Each bar is an observed interval, not a recommended schedule. Missing entries can make intervals appear longer."
        ),
        "Compare the recorded values. Each bar shows its exact value; different measures are displayed separately.": _(
            "Compare the recorded values. Each bar shows its exact value; different measures are displayed separately."
        ),
        "Recorded observations": _("Recorded observations"),
        "Median of recorded values": _("Median of recorded values"),
        "Recorded range": _("Recorded range"),
        "Recorded observation": _("Recorded observation"),
        "Dotted lines are WHO reference percentiles; solid lines are recorded measurements.": _(
            "Dotted lines are WHO reference percentiles; solid lines are recorded measurements."
        ),
        "Show fewer observations": _("Show fewer observations"),
        "Show all observations": _("Show all observations"),
        "Each row is a recorded day. Blocks show actual start and end times; empty space means no record, not necessarily no activity.": _(
            "Each row is a recorded day. Blocks show actual start and end times; empty space means no record, not necessarily no activity."
        ),
        "Periods end at the latest record. Select a bar or point for details.": _(
            "Periods end at the latest record. Select a bar or point for details."
        ),
        "Export all data": _("Export all data"),
        "Time between recorded starts": _("Time between recorded starts"),
        "Time between changes": _("Time between changes"),
        "Time between recorded feedings": _("Time between recorded feedings"),
        "Based on actual administrations. Confirmed calendar doses are linked to their treatment; standalone records remain separate.": _(
            "Based on actual administrations. Confirmed calendar doses are linked to their treatment; standalone records remain separate."
        ),
        "Recorded administrations": _("Recorded administrations"),
        "With a scheduled time": _("With a scheduled time"),
        "Medication histories": _("Medication histories"),
        "Standalone records": _("Standalone records"),
        "Time between administrations of this medication": _(
            "Time between administrations of this medication"
        ),
        "Administrations recorded per day": _("Administrations recorded per day"),
        "Each bar compares consecutive administrations in this history. Different treatments are never combined.": _(
            "Each bar compares consecutive administrations in this history. Different treatments are never combined."
        ),
        "Each bar counts actual administrations of this medication on that day. Select a day to see doses and times.": _(
            "Each bar counts actual administrations of this medication on that day. Select a day to see doses and times."
        ),
        "View treatment": _("View treatment"),
        "Previous administration": _("Previous administration"),
        "At least two administrations of the same medication are needed to compare intervals.": _(
            "At least two administrations of the same medication are needed to compare intervals."
        ),
        "A missing confirmation does not prove that a dose was not given. No recommended interval is inferred from these records.": _(
            "A missing confirmation does not prove that a dose was not given. No recommended interval is inferred from these records."
        ),
        "Administration details": _("Administration details"),
        "Administered": _("Administered"),
        "No linked treatment": _("No linked treatment"),
        "Treatment details are not available with your permissions.": _(
            "Treatment details are not available with your permissions."
        ),
        "No administrations recorded in this period.": _(
            "No administrations recorded in this period."
        ),
        "Administered doses": _("Administered doses"),
        "Intervals by medication": _("Intervals by medication"),
        "Sex": _("Sex"),
        "Not specified": _("Not specified"),
        "Used to select WHO growth reference curves.": _(
            "Used to select WHO growth reference curves."
        ),
        "Use child profile": _("Use child profile"),
        "Choose boy or girl in the child profile to show WHO reference curves.": _(
            "Choose boy or girl in the child profile to show WHO reference curves."
        ),
        "Edit child profile": _("Edit child profile"),
        "WHO reference: girls, from the child profile.": _(
            "WHO reference: girls, from the child profile."
        ),
        "WHO reference: boys, from the child profile.": _(
            "WHO reference: boys, from the child profile."
        ),
        "Configured interval exceeded": _("Configured interval exceeded"),
        "Approaching configured interval": _("Approaching configured interval"),
        "Within configured interval": _("Within configured interval"),
        "Last activity (start): %(elapsed)s": _("Last activity (start): %(elapsed)s"),
        "No activity recorded": _("No activity recorded"),
        "Percentiles plotted by corrected age": _(
            "Percentiles plotted by corrected age"
        ),
        "Weight": _("Weight"),
        "Height": _("Height"),
        "Head Circumference": _("Head Circumference"),
        "WHO reference curves": _("WHO reference curves"),
        "Off": _("Off"),
        "Boys": _("Boys"),
        "Girls": _("Girls"),
        "Group feeding amounts": _("Group feeding amounts"),
        "By type": _("By type"),
        "By occurrence": _("By occurrence"),
        "Unit": _("Unit"),
        "Calculated BMI uses each weight and the last recorded valid height on the same day. Explicit units are required. Recorded BMI remains separate.": _(
            "Calculated BMI uses each weight and the last recorded valid height on the same day. Explicit units are required. Recorded BMI remains separate."
        ),
        "These measurements need a known unit and a valid value before they can appear in reports. Edit the original record to complete it.": _(
            "These measurements need a known unit and a valid value before they can appear in reports. Edit the original record to complete it."
        ),
        "Last breast": _("Last breast"),
        "Left breast": _("Left breast"),
        "Right breast": _("Right breast"),
        "Unknown": _("Unknown"),
        "No breastfeeding recorded": _("No breastfeeding recorded"),
        "Date": _("Date"),
        "Awake": _("Awake"),
        "Asleep": _("Asleep"),
        "Period": _("Period"),
        "Reports": _("Reports"),
        "Report topics": _("Report topics"),
        "All reports": _("All reports"),
        "Feeding": _("Feeding"),
        "Sleep": _("Sleep"),
        "Diaper changes": _("Diaper changes"),
        "Growth": _("Growth"),
        "Other care": _("Other care"),
        "Explore patterns in feeding, sleep, growth and daily care.": _(
            "Explore patterns in feeding, sleep, growth and daily care."
        ),
        "Choose a report to explore your records.": _(
            "Choose a report to explore your records."
        ),
        "No reports available.": _("No reports available."),
        "Select a child to view reports.": _("Select a child to view reports."),
        "7 days": _("7 days"),
        "30 days": _("30 days"),
        "90 days": _("90 days"),
        "All records": _("All records"),
        "Reset zoom": _("Reset zoom"),
        "Download chart": _("Download chart"),
        "Report chart": _("Report chart"),
        "View data table": _("View data table"),
        "Hide data table": _("Hide data table"),
        "Report data": _("Report data"),
        "Series": _("Series"),
        "Value": _("Value"),
        "Periods end at the latest record. Drag to zoom; select a legend to show or hide a series.": _(
            "Periods end at the latest record. Drag to zoom; select a legend to show or hide a series."
        ),
        "There is not enough data to generate this report.": _(
            "There is not enough data to generate this report."
        ),
        "Feeding Pattern": _("Feeding Pattern"),
        "Medication Frequency": _("Medication Frequency"),
        "Medication Intervals": _("Medication Intervals"),
        "Attachments": _("Attachments"),
        "Each file must be nonempty and no larger than 10 MB.": _(
            "Each file must be nonempty and no larger than 10 MB."
        ),
        "The total upload exceeds 90 MB. Send fewer files at a time.": _(
            "The total upload exceeds 90 MB. Send fewer files at a time."
        ),
        "Remove attachment: {name}": _("Remove attachment: {name}"),
        "Add files or photos": _("Add files or photos"),
        "Up to 20 files per upload, 10 MB each, 90 MB total.": _(
            "Up to 20 files per upload, 10 MB each, 90 MB total."
        ),
        "Download attachment": _("Download attachment"),
        "Pending save": _("Pending save"),
        "Attachments marked for removal will be removed when you save.": _(
            "Attachments marked for removal will be removed when you save."
        ),
        "Undo removals": _("Undo removals"),
        "KB": _("KB"),
        "General tags": _("General tags"),
        "All": _("All"),
        "Status": _("Status"),
        "Countdowns": _("Countdowns"),
        "Stopwatches": _("Stopwatches"),
        "Running": _("Running"),
        "Completed": _("Completed"),
        "Cancelled": _("Cancelled"),
        "Time remaining": _("Time remaining"),
        "Countdown progress": _("Countdown progress"),
        "Ends at": _("Ends at"),
        "Time ended — waiting for server confirmation.": _(
            "Time ended — waiting for server confirmation."
        ),
        "Cancel countdown": _("Cancel countdown"),
        "Duration": _("Duration"),
        "Edit notes": _("Edit notes"),
        "Add notes": _("Add notes"),
        "New countdown preset": _("New countdown preset"),
        "Edit countdown preset": _("Edit countdown preset"),
        "Reason": _("Reason"),
        "For example, burping": _("For example, burping"),
        "Duration in minutes": _("Duration in minutes"),
        "Active preset": _("Active preset"),
        "Saved countdowns": _("Saved countdowns"),
        "Select a child above to start a countdown.": _(
            "Select a child above to start a countdown."
        ),
        "Archived": _("Archived"),
        "Start": _("Start"),
        "Save a countdown once and reuse it whenever you need.": _(
            "Save a countdown once and reuse it whenever you need."
        ),
        "From": _("From"),
        "Until": _("Until"),
        "No countdown records yet.": _("No countdown records yet."),
        "No countdowns running.": _("No countdowns running."),
        "View all": _("View all"),
        "Countdown finished. The record is available in history.": _(
            "Countdown finished. The record is available in history."
        ),
        "Unable to sync. The countdown continues on the server.": _(
            "Unable to sync. The countdown continues on the server."
        ),
        "Countdown notifications": _("Countdown notifications"),
        "Enable notifications on this device to receive the end alert with the page closed.": _(
            "Enable notifications on this device to receive the end alert with the page closed."
        ),
        "Notifications are not configured on this server.": _(
            "Notifications are not configured on this server."
        ),
        "This browser does not support push notifications here.": _(
            "This browser does not support push notifications here."
        ),
        "Notifications enabled on this device": _(
            "Notifications enabled on this device"
        ),
        "Enable on this device": _("Enable on this device"),
        "Registered device": _("Registered device"),
        "Disable": _("Disable"),
        "Countdown finished": _("Countdown finished"),
        "Your countdown has ended. Open it to add notes.": _(
            "Your countdown has ended. Open it to add notes."
        ),
        "Enter a reason and a duration from 1 to 1440 minutes.": _(
            "Enter a reason and a duration from 1 to 1440 minutes."
        ),
        "This item changed. Refresh and try again.": _(
            "This item changed. Refresh and try again."
        ),
        "This request belongs to another countdown.": _(
            "This request belongs to another countdown."
        ),
        "This preset is archived.": _("This preset is archived."),
        "This countdown already ended. Refresh to view its record.": _(
            "This countdown already ended. Refresh to view its record."
        ),
        "Notes must contain at most 10000 characters.": _(
            "Notes must contain at most 10000 characters."
        ),
        "This item changed or is still running. Refresh and try again.": _(
            "This item changed or is still running. Refresh and try again."
        ),
        "Unsupported push service.": _("Unsupported push service."),
        "Invalid notification subscription.": _("Invalid notification subscription."),
        "This dose is scheduled for a future time.": _(
            "This dose is scheduled for a future time."
        ),
        "Time Taken": _("Time Taken"),
        "Medications": _("Medications"),
        "Upcoming care": _("Upcoming care"),
        "Events in the next 3 days": _("Events in the next 3 days"),
        "Today’s medication doses": _("Today’s medication doses"),
        "Nothing scheduled for today.": _("Nothing scheduled for today."),
        "Next doses": _("Next doses"),
        "New event": _("New event"),
        "New treatment": _("New treatment"),
        "Treatments": _("Treatments"),
        "History": _("History"),
        "Previous month": _("Previous month"),
        "Next month": _("Next month"),
        "Today": _("Today"),
        "Daily agenda": _("Daily agenda"),
        "Nothing scheduled for this day.": _("Nothing scheduled for this day."),
        "Events": _("Events"),
        "Medication doses": _("Medication doses"),
        "Scheduled dose": _("Scheduled dose"),
        "Scheduled time": _("Scheduled time"),
        "Given now": _("Given now"),
        "Given earlier": _("Given earlier"),
        "Confirm administration": _("Confirm administration"),
        "Taken": _("Taken"),
        "Not given": _("Not given"),
        "View record": _("View record"),
        "Record the administration time using the server clock.": _(
            "Record the administration time using the server clock."
        ),
        "Enter the actual administration time.": _(
            "Enter the actual administration time."
        ),
        "Refresh the list to check whether this dose was already recorded.": _(
            "Refresh the list to check whether this dose was already recorded."
        ),
        "Select child": _("Select child"),
        "Enter a valid administration time.": _("Enter a valid administration time."),
        "This dose was already recorded. Refresh the calendar.": _(
            "This dose was already recorded. Refresh the calendar."
        ),
        "This confirmation belongs to another dose.": _(
            "This confirmation belongs to another dose."
        ),
        "The treatment changed. Refresh the calendar.": _(
            "The treatment changed. Refresh the calendar."
        ),
        "A future dose cannot be confirmed yet.": _(
            "A future dose cannot be confirmed yet."
        ),
        "This time is not part of the treatment schedule.": _(
            "This time is not part of the treatment schedule."
        ),
        "Choose a valid calendar month.": _("Choose a valid calendar month."),
        "This record is linked to a confirmed dose and cannot be deleted.": _(
            "This record is linked to a confirmed dose and cannot be deleted."
        ),
        "Upcoming events": _("Upcoming events"),
        "Upcoming medication doses": _("Upcoming medication doses"),
        "Next 3 days": _("Next 3 days"),
        "From now through the next 72 hours.": _("From now through the next 72 hours."),
        "Nothing scheduled in the next 3 days.": _(
            "Nothing scheduled in the next 3 days."
        ),
        "Calendar": _("Calendar"),
        "Calendar event": _("Calendar event"),
        "Calendar events": _("Calendar events"),
        "Medication treatment": _("Medication treatment"),
        "Medication treatments": _("Medication treatments"),
        "Instructions": _("Instructions"),
        "Interval in minutes": _("Interval in minutes"),
        "Daily times": _("Daily times"),
        "Comma-separated times, for example 08:00, 20:00.": _(
            "Comma-separated times, for example 08:00, 20:00."
        ),
        "Time zone": _("Time zone"),
        "Ended": _("Ended"),
        "Cancelled": _("Cancelled"),
        "Title": _("Title"),
        "Location": _("Location"),
        "End must follow start.": _("End must follow start."),
        "Enter a positive dose.": _("Enter a positive dose."),
        "Check the interval or daily times, time zone and end date.": _(
            "Check the interval or daily times, time zone and end date."
        ),
        "Delete this entry?": _("Delete this entry?"),
        "To confirm this action. Type the full name of the child below.": _(
            "To confirm this action. Type the full name of the child below."
        ),
        "Timer": _("Timer"),
        "Start Timer": _("Start Timer"),
        "Quick Start Timer": _("Quick Start Timer"),
        "Set name and start time": _("Set name and start time"),
        "Start now and choose the activity when you finish.": _(
            "Start now and choose the activity when you finish."
        ),
        "Elapsed time": _("Elapsed time"),
        "Started {time}": _("Started {time}"),
        "Created by {user}": _("Created by {user}"),
        "Choose the activity to record this elapsed time.": _(
            "Choose the activity to record this elapsed time."
        ),
        "This timer has already been stopped.": _(
            "This timer has already been stopped."
        ),
        "Unable to refresh this timer. Please try again.": _(
            "Unable to refresh this timer. Please try again."
        ),
        "Advanced fields": _("Advanced fields"),
        "Recently used": _("Recently used"),
        "Tag name": _("Tag name"),
        "Add tag": _("Add tag"),
        "Remove tag": _("Remove tag"),
        "Add": _("Add"),
        "Time diff between feedings based on end": _(
            "Time diff between feedings based on end"
        ),
        "Use feeding end instead of start time for displaying time between feedings": _(
            "Use feeding end instead of start time for displaying time between feedings"
        ),
        "Optional: Hours until next dose can be given": _(
            "Optional: Hours until next dose can be given"
        ),
        "Pagination": _("Pagination"),
        "Measurements": _("Measurements"),
        "Activities": _("Activities"),
        "Timers": _("Timers"),
        "Save": _("Save"),
        "Saving": _("Saving"),
        "Cancel": _("Cancel"),
        "Edit": _("Edit"),
        "Delete": _("Delete"),
        "Back": _("Back"),
        "Yes": _("Yes"),
        "No": _("No"),
        "Unknown": _("Unknown"),
        "Permission denied.": _("Permission denied."),
        "Record not found.": _("Record not found."),
        "Invalid page.": _("Invalid page."),
        "Unexpected form fields.": _("Unexpected form fields."),
        "This activity cannot consume a timer.": _(
            "This activity cannot consume a timer."
        ),
        "The confirmation does not match.": _("The confirmation does not match."),
        "Separate tags with commas. Quote names containing commas.": _(
            "Separate tags with commas. Quote names containing commas."
        ),
        "Remove attachment": _("Remove attachment"),
        "View attachment": _("View attachment"),
        "Confirm deletion": _("Confirm deletion"),
        "This action also removes dependent records. Type the displayed name to confirm.": _(
            "This action also removes dependent records. Type the displayed name to confirm."
        ),
        "Confirmation": _("Confirmation"),
        "Page {page} of {pages}": _("Page {page} of {pages}"),
        "Unable to save. Please try again.": _("Unable to save. Please try again."),
        "Bottle feeding": _("Bottle feeding"),
        "Restart timer": _("Restart timer"),
        "Unlock user": _("Unlock user"),
        "Save timer as an activity": _("Save timer as an activity"),
        "Saving the activity finishes this timer.": _(
            "Saving the activity finishes this timer."
        ),
        "Changes saved.": _("Changes saved."),
        "Save changes": _("Save changes"),
        "Created": _("Created"),
        "Active": _("Active"),
        "Confirm": _("Confirm"),
        "Connected apps": _("Connected apps"),
        "Give each app or device its own connection. Disconnect one without affecting the others.": _(
            "Give each app or device its own connection. Disconnect one without affecting the others."
        ),
        "Connection name": _("Connection name"),
        "For example, my phone": _("For example, my phone"),
        "Connect app": _("Connect app"),
        "Copy the token or scan this QR code in your app. They will only be shown now.": _(
            "Copy the token or scan this QR code in your app. They will only be shown now."
        ),
        "Copy token": _("Copy token"),
        "Token copied.": _("Token copied."),
        "Unable to copy. Select the token and copy it manually.": _(
            "Unable to copy. Select the token and copy it manually."
        ),
        "No connected apps yet.": _("No connected apps yet."),
        "Revoked": _("Revoked"),
        "Last used": _("Last used"),
        "Not used yet": _("Not used yet"),
        "Rename": _("Rename"),
        "Replace token": _("Replace token"),
        "Revoke access": _("Revoke access"),
        "Replace the token for {name}? Its current token will stop working.": _(
            "Replace the token for {name}? Its current token will stop working."
        ),
        "Revoke access for {name}? This connection will stop working.": _(
            "Revoke access for {name}? This connection will stop working."
        ),
        "Last use is updated at most every five minutes.": _(
            "Last use is updated at most every five minutes."
        ),
        "Enter a name with 1 to 100 characters.": _(
            "Enter a name with 1 to 100 characters."
        ),
        "This connection has been revoked.": _("This connection has been revoked."),
        "API and devices": _("API and devices"),
        "Keep this key private. It grants access to your account.": _(
            "Keep this key private. It grants access to your account."
        ),
        "Show API key": _("Show API key"),
        "API key": _("API key"),
        "Device login QR code": _("Device login QR code"),
        "Scan this code with a compatible Baby Buddy client.": _(
            "Scan this code with a compatible Baby Buddy client."
        ),
        "Hide": _("Hide"),
        "Replace API key": _("Replace API key"),
        "Replacing the key disconnects devices using the previous key.": _(
            "Replacing the key disconnects devices using the previous key."
        ),
        "Confirm replacement": _("Confirm replacement"),
        "Reset password": _("Reset password"),
        "Your password has been changed.": _("Your password has been changed."),
        "If an account matches this email, a reset link has been sent.": _(
            "If an account matches this email, a reset link has been sent."
        ),
        "Forgot password?": _("Forgot password?"),
        "Account and settings": _("Account and settings"),
        "Site settings": _("Site settings"),
        "Users": _("Users"),
        "View complete history": _("View complete history"),
        "View records": _("View records"),
        "Page not found.": _("Page not found."),
    }
