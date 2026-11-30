"""Feeding charts keep different measurement units on separate axes."""

import plotly.offline as plotly
import plotly.graph_objs as go
from reports import utils
from reports.feeding_units import feeding_amounts as chart_data


def feeding_amounts(instances, *, as_figure=False):
    figure = go.Figure(chart_data(instances))
    if as_figure:
        return figure
    return utils.split_graph_output(
        plotly.plot(figure, output_type="div", include_plotlyjs=False)
    )
