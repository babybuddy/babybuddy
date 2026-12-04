"""Usage counts for the diaper quick-entry tag suggestions."""

from django.db.models import Count
from core.models import Tagged


def diaper_tag_counts():
    """Count saved diaper records, across children, rather than recent use."""
    rows = (
        Tagged.objects.filter(
            content_type__app_label="core", content_type__model="diaperchange"
        )
        .values("tag__name")
        .annotate(usage_count=Count("object_id", distinct=True))
    )
    return {row["tag__name"]: row["usage_count"] for row in rows}
