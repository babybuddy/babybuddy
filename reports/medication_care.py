"""Read administration history from the treatment workflow without inventing plans."""

from django.utils import timezone
from careplans.models import DoseAdministration


def medication_history(records, links):
    """Keep each treatment distinct and preserve standalone legacy administrations."""
    linked = {item.medication_id: item for item in links}
    groups = {}
    for record in sorted(records, key=lambda item: (item.time.timestamp(), item.pk)):
        outcome = linked.get(record.pk)
        key = (
            f"treatment:{outcome.treatment_id}"
            if outcome
            else f"standalone:{record.name}:{record.dosage_unit}"
        )
        group = groups.setdefault(
            key,
            {
                "id": key,
                "name": record.name,
                "treatment_id": outcome.treatment_id if outcome else None,
                "records": [],
            },
        )
        previous = group["records"][-1] if group["records"] else None
        group["records"].append(
            {
                "id": record.pk,
                "at": timezone.localtime(record.time).isoformat(),
                "dosage": str(record.dosage),
                "unit": str(record.get_dosage_unit_display()),
                "scheduled_at": (
                    timezone.localtime(outcome.scheduled_at).isoformat()
                    if outcome and not getattr(outcome, "unscheduled", False)
                    else None
                ),
                "interval_seconds": (
                    (record.time.timestamp() - previous["timestamp"])
                    if previous
                    else None
                ),
                "previous_at": previous["at"] if previous else None,
                "timestamp": record.time.timestamp(),
            }
        )
    for group in groups.values():
        for record in group["records"]:
            record.pop("timestamp")
    return list(groups.values())


def report_medications(user, records):
    records = list(records)
    can_view = user.has_perm("careplans.view_medicationtreatment")
    links = (
        DoseAdministration.objects.filter(
            medication_id__in=[row.pk for row in records]
        ).select_related("treatment")
        if can_view
        else []
    )
    return {
        "data": [],
        "layout": {},
        "medications": medication_history(records, links),
        "treatment_access": can_view,
    }
