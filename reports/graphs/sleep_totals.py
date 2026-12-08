# -*- coding: utf-8 -*-
from datetime import datetime, time, timedelta, timezone as datetime_timezone

from django.utils import timezone
from django.utils.translation import gettext as _

import plotly.offline as plotly
import plotly.graph_objs as go

from core.utils import duration_parts

from reports import utils


def sleep_totals(instances, *, as_figure=False):
    """
    Create a graph showing total time sleeping for each day.
    :param instances: a QuerySet of Sleep instances.
    :returns: a tuple of the graph's html and javascript.
    """
    totals = {}
    for instance in instances:
        start = timezone.localtime(instance.start)
        end = timezone.localtime(instance.end)
        while start.astimezone(datetime_timezone.utc) < end.astimezone(
            datetime_timezone.utc
        ):
            midnight = datetime.combine(
                start.date() + timedelta(days=1), time.min, start.tzinfo
            )
            stop = min(end, midnight)
            elapsed = stop.astimezone(datetime_timezone.utc) - start.astimezone(
                datetime_timezone.utc
            )
            totals[start.date()] = totals.get(start.date(), timedelta()) + elapsed
            start = stop

    trace = go.Bar(
        name=_("Total sleep"),
        x=list(totals.keys()),
        y=[td.total_seconds() / 3600 for td in totals.values()],
        hoverinfo="text",
        textposition="outside",
        text=[_duration_string_short(td) for td in totals.values()],
    )

    layout_args = utils.default_graph_layout_options()
    layout_args["barmode"] = "stack"
    layout_args["title"] = "<b>" + _("Sleep Totals") + "</b>"
    layout_args["xaxis"]["title"] = _("Date")
    layout_args["xaxis"]["type"] = "date"
    layout_args["xaxis"]["autorange"] = True
    layout_args["xaxis"]["autorangeoptions"] = utils.autorangeoptions(trace.x)
    layout_args["xaxis"]["rangeselector"] = utils.rangeselector_date()
    layout_args["yaxis"]["title"] = _("Hours of sleep")

    fig = go.Figure({"data": [trace], "layout": go.Layout(**layout_args)})
    if as_figure:
        return fig
    output = plotly.plot(fig, output_type="div", include_plotlyjs=False)
    return utils.split_graph_output(output)


def _duration_string_short(duration):
    """
    Format a "short" duration string without seconds precision. This is
    intended to fit better in smaller spaces on a graph.
    :returns: a string of the form XhXm.
    """
    h, m, s = duration_parts(duration)
    return "{}h{}m".format(h, m)
