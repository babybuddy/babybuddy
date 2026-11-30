"""Report definitions shared by the read-only reporting use cases."""

from dataclasses import dataclass
from django.utils.translation import gettext_lazy as _


@dataclass(frozen=True)
class Report:
    model: str
    graph: str
    label: str
    sex: str | None = None
    app: str = "core"


REPORTS = {
    "milestones-achieved": Report("MilestoneAchievement", "", _("Achieved milestones")),
    "incidents-daily": Report("Incident", "", _("Daily incidents by situation")),
    "custom-activities-count": Report(
        "ActivityEntry", "", _("Daily completed activities"), app="custom_activities"
    ),
    "custom-activities-duration": Report(
        "ActivityEntry",
        "",
        _("Daily completed activity duration"),
        app="custom_activities",
    ),
    "bmi": Report("BMI", "bmi_change", _("Body Mass Index (BMI)")),
    "diaper-amounts": Report(
        "DiaperChange", "diaperchange_amounts", _("Recorded diaper amounts")
    ),
    "diaper-types": Report(
        "DiaperChange", "diaperchange_types", _("Daily changes by type")
    ),
    "diaper-intervals": Report(
        "DiaperChange", "diaperchange_intervals", _("Intervals by diaper type")
    ),
    "diaper-lifetimes": Report(
        "DiaperChange", "diaperchange_lifetimes", _("Time between diaper changes")
    ),
    "feeding-foods": Report("Feeding", "", _("Foods and preferences")),
    "feeding-amounts": Report("Feeding", "feeding_amounts", _("Feeding quantities")),
    "feeding-duration": Report(
        "Feeding", "feeding_duration", _("Average feeding duration")
    ),
    "feeding-intervals": Report(
        "Feeding", "feeding_intervals", _("Time between recorded feedings")
    ),
    "feeding-pattern": Report("Feeding", "feeding_pattern", _("Feeding times")),
    "head-circumference": Report(
        "HeadCircumference", "head_circumference_change", _("Head Circumference")
    ),
    "height": Report("Height", "height_change", _("Height")),
    "height-boy": Report(
        "Height", "height_change", _("WHO Height Percentiles for Boys in cm"), "boy"
    ),
    "height-girl": Report(
        "Height", "height_change", _("WHO Height Percentiles for Girls in cm"), "girl"
    ),
    "medication-frequency": Report(
        "Medication", "medication_frequency", _("Administered doses")
    ),
    "medication-intervals": Report(
        "Medication", "medication_intervals", _("Intervals by medication")
    ),
    "pumping-duration": Report(
        "Pumping", "pumping_duration", _("Daily pumping duration")
    ),
    "pumping-amounts": Report("Pumping", "pumping_amounts", _("Expressed milk volume")),
    "sleep-pattern": Report("Sleep", "sleep_pattern", _("Sleep times")),
    "sleep-totals": Report("Sleep", "sleep_totals", _("Daily sleep duration")),
    "temperature": Report("Temperature", "temperature_change", _("Temperature")),
    "tummy-time": Report("TummyTime", "tummytime_duration", _("Daily tummy time")),
    "weight": Report("Weight", "weight_change", _("Weight")),
    "weight-boy": Report(
        "Weight", "weight_change", _("WHO Weight Percentiles for Boys in kg"), "boy"
    ),
    "weight-girl": Report(
        "Weight", "weight_change", _("WHO Weight Percentiles for Girls in kg"), "girl"
    ),
}
