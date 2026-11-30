"""Time-based report data independent of the classic chart layouts."""

from datetime import datetime, time, timedelta
from django.utils import timezone, formats
from django.utils.translation import gettext as _


def intervals(records, feeding=False):
    field = "start" if feeding else "time"
    ordered = sorted(records, key=lambda row: (getattr(row, field).timestamp(), row.pk))
    dates, values, details = [], [], []
    for previous, current in zip(ordered, ordered[1:]):
        begin, finish = getattr(previous, field), getattr(current, field)
        elapsed = finish.timestamp() - begin.timestamp()
        dates.append(timezone.localtime(finish).replace(tzinfo=None).isoformat())
        values.append(elapsed / 3600)
        details.append(
            " → ".join(
                formats.date_format(timezone.localtime(at), "SHORT_DATETIME_FORMAT")
                for at in (begin, finish)
            )
        )
    return (
        {
            "data": [
                {
                    "name": str(
                        _("Time between recorded starts")
                        if feeding
                        else _("Time between changes")
                    ),
                    "x": dates,
                    "y": values,
                    "text": details,
                }
            ],
            "layout": {"yaxis": {"title": str(_("Interval (hours)"))}},
        }
        if values
        else {"data": [], "layout": {}}
    )


def pattern(records, feeding=False):
    blocks = []
    for record in records:
        cursor, end = timezone.localtime(record.start), timezone.localtime(record.end)
        while cursor.timestamp() < end.timestamp():
            next_day = cursor.date() + timedelta(days=1)
            midnight = timezone.make_aware(datetime.combine(next_day, time.min))
            finish = min(end, midnight, key=lambda at: at.timestamp())
            start_minute = cursor.hour * 60 + cursor.minute + cursor.second / 60
            end_minute = (
                1440
                if finish.date() != cursor.date()
                else finish.hour * 60 + finish.minute + finish.second / 60
            )
            blocks.append(
                {
                    "id": record.pk,
                    "label": (
                        str(record.get_method_display())
                        if feeding
                        else str(
                            _("Nap") if getattr(record, "nap", False) else _("Sleep")
                        )
                    ),
                    "href": f"#/entries/{'feedings' if feeding else 'sleep'}/{record.pk}",
                    "day": cursor.date().isoformat(),
                    "start": cursor.isoformat(),
                    "end": finish.isoformat(),
                    "start_minute": start_minute,
                    "end_minute": end_minute,
                    "duration_seconds": finish.timestamp() - cursor.timestamp(),
                }
            )
            cursor = finish
    return {
        "data": [],
        "layout": {},
        "blocks": sorted(blocks, key=lambda block: (block["start"], block["id"])),
    }
