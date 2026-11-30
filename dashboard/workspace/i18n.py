"""Translated workspace strings shared with the Nuxt client."""

from django.utils.translation import gettext as _


def messages():
    return {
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
