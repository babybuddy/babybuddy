# -*- coding: utf-8 -*-
from django.utils.translation import gettext as _

import plotly.offline as plotly
import plotly.graph_objs as go

from reports import utils
from core.measurement_units import convert


def temperature_change(objects, *, as_figure=False):
    """
    Create a graph showing temperature over time.
    :param objects: a QuerySet of Temperature instances.
    :returns: a tuple of the graph's html and javascript.
    """
    objects = [item for item in objects.order_by("-time") if item.unit]

    trace = go.Scatter(
        name=_("Temperature") + " (°C)",
        x=[item.time for item in objects],
        y=[
            convert(item.temperature, item.unit, "C", "temperature") for item in objects
        ],
    )

    layout_args = utils.default_graph_layout_options()
    layout_args["barmode"] = "stack"
    layout_args["title"] = "<b>" + _("Temperature") + "</b>"
    layout_args["xaxis"]["title"] = _("Time")
    layout_args["xaxis"]["type"] = "date"
    layout_args["xaxis"]["autorange"] = True
    if trace.x:
        layout_args["xaxis"]["autorangeoptions"] = utils.autorangeoptions(trace.x)
    layout_args["xaxis"]["rangeselector"] = utils.rangeselector_time()
    layout_args["yaxis"]["title"] = _("Temperature") + " (°C)"

    fig = go.Figure({"data": [trace], "layout": go.Layout(**layout_args)})
    if as_figure:
        return fig
    output = plotly.plot(fig, output_type="div", include_plotlyjs=False)
    return utils.split_graph_output(output)
