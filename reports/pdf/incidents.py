"""Complete incident history with localized timestamps and recorded intensity."""

from datetime import date, datetime
from html import escape
from django.utils.formats import date_format, time_format
from django.utils.translation import gettext as _


def incident_table(records):
    if not records:
        return ""
    parts = ['<table class="incident-table"><thead><tr>']
    parts.extend(
        '<th scope="col">' + escape(label) + "</th>"
        for label in [_("Date and time"), _("Situation"), _("Intensity"), _("Notes")]
    )
    parts.append("</tr></thead><tbody>")
    for record in records:
        incident = record.get("incident")
        if incident:
            at = datetime.fromisoformat(incident["at"])
            when = (
                escape(date_format(at, "SHORT_DATE_FORMAT"))
                + '<span class="incident-time">'
                + escape(time_format(at, "TIME_FORMAT"))
                + "</span>"
            )
            situation = incident["situation"]
            intensity = incident["intensity"]
            notes = incident["notes"]
        else:
            when = escape(
                date_format(date.fromisoformat(record["day"]), "SHORT_DATE_FORMAT")
            )
            situation = _("Incident")
            intensity = _("Not specified")
            notes = record["detail"]
        parts.append(
            "<tr><td>"
            + when
            + "</td>"
            + "".join(
                "<td>" + escape(value) + "</td>"
                for value in (situation, intensity, notes)
            )
            + "</tr>"
        )
    parts.append("</tbody></table>")
    return "".join(parts)
