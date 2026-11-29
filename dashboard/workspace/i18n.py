"""Translated workspace strings shared with the Nuxt client."""

from django.utils.translation import gettext as _


def messages():
    return {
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
