"""Translated interface messages shared with the Nuxt workspace."""

from django.utils.translation import gettext as _


def messages():
    return {
        "No achieved milestones in this period.": _(
            "No achieved milestones in this period."
        ),
        "Achieved milestones": _("Achieved milestones"),
        "View developmental milestones": _("View developmental milestones"),
        "No pending milestones in this window.": _(
            "No pending milestones in this window."
        ),
        "New milestone": _("New milestone"),
        "New developmental milestone": _("New developmental milestone"),
        "Create milestone": _("Create milestone"),
        "This milestone will be available for all children. Achievements are recorded separately for each child.": _(
            "This milestone will be available for all children. Achievements are recorded separately for each child."
        ),
        "Milestone name": _("Milestone name"),
        "Expected from (months)": _("Expected from (months)"),
        "Expected through (months)": _("Expected through (months)"),
        "Age since birth, in months. For example: 6.": _(
            "Age since birth, in months. For example: 6."
        ),
        "Source name": _("Source name"),
        "Source link": _("Source link"),
        "Personal milestone": _("Personal milestone"),
        "Custom developmental milestone": _("Custom developmental milestone"),
        "Custom developmental milestones": _("Custom developmental milestones"),
        "The end age must be equal to or later than the start age.": _(
            "The end age must be equal to or later than the start age."
        ),
        "Seen before": _("Seen before"),
        "First seen on": _("First seen on"),
        "Record an earlier observation for the child selected in the header.": _(
            "Record an earlier observation for the child selected in the header."
        ),
        "Select a child to record an earlier observation.": _(
            "Select a child to record an earlier observation."
        ),
        "Choose when this milestone was first seen.": _(
            "Choose when this milestone was first seen."
        ),
        "Save earlier observation": _("Save earlier observation"),
        "Seen before: {milestone}": _("Seen before: {milestone}"),
        "Tracking date": _("Tracking date"),
        "This date determines the milestones shown and the date saved when you mark an achievement.": _(
            "This date determines the milestones shown and the date saved when you mark an achievement."
        ),
        "Developmental milestones": _("Developmental milestones"),
        "Reference periods guide observation and do not diagnose developmental delay.": _(
            "Reference periods guide observation and do not diagnose developmental delay."
        ),
        "Observation date": _("Observation date"),
        "Select a child to view developmental milestones.": _(
            "Select a child to view developmental milestones."
        ),
        "Choose an observation date.": _("Choose an observation date."),
        "Showing {start} to {end}, plus earlier unrecorded milestones.": _(
            "Showing {start} to {end}, plus earlier unrecorded milestones."
        ),
        "Future dates are available for planning. Record achievements on or before today.": _(
            "Future dates are available for planning. Record achievements on or before today."
        ),
        "The selected date is before this child was born.": _(
            "The selected date is before this child was born."
        ),
        "Unable to save the milestone. Please try again.": _(
            "Unable to save the milestone. Please try again."
        ),
        "No milestones in this window for the available references.": _(
            "No milestones in this window for the available references."
        ),
        "Assessment age band": _("Assessment age band"),
        "Achievement window": _("Achievement window"),
        "Expected by": _("Expected by"),
        "Age reference": _("Age reference"),
        "Guidance age band": _("Guidance age band"),
        "Expected": _("Expected"),
        "Past reference period — not yet recorded": _(
            "Past reference period — not yet recorded"
        ),
        "Achieved": _("Achieved"),
        "Recorded on {date}": _("Recorded on {date}"),
        "This achievement was recorded after the selected date.": _(
            "This achievement was recorded after the selected date."
        ),
        "Undo achievement: {milestone}": _("Undo achievement: {milestone}"),
        "Mark as achieved: {milestone}": _("Mark as achieved: {milestone}"),
        "Undo achievement": _("Undo achievement"),
        "Mark as achieved": _("Mark as achieved"),
        "Initial catalog: Brazil up to 6 months, WHO motor milestones, CDC at 4 and 6 months, and selected UNICEF and Australian references.": _(
            "Initial catalog: Brazil up to 6 months, WHO motor milestones, CDC at 4 and 6 months, and selected UNICEF and Australian references."
        ),
    }
