# -*- coding: utf-8 -*-
from datetime import datetime, timedelta
from django.utils.translation import gettext as _
from django.db.models.manager import BaseManager

import plotly.offline as plotly
import plotly.graph_objs as go

from reports import utils


def height_change(
    actual_heights: BaseManager,
    percentile_heights: BaseManager,
    birthday: datetime,
    due_date: datetime = None,
    *,
    as_figure=False,
):
    """
    Create a graph showing height over time.
    :param actual_heights: a QuerySet of Height instances.
    :param percentile_heights: a QuerySet of Height Percentile instances.
    :param birthday: a datetime of the child's birthday
    :param due_date: an optional datetime of the child's due date. When set and
        later than the birthday (i.e. the child was born preterm), percentile
        curves are anchored to the due date so they are plotted against
        corrected age.
    :returns: a tuple of the graph's html and javascript.
    """
    actual_heights = actual_heights.order_by("-date")

    # When a due date later than the birthday is recorded the child was born
    # preterm; anchor the percentile curves to the due date so that they line
    # up with corrected age. The actual measurements remain on their true
    # dates. Reports without percentile data (no sex selected) are left
    # untouched, so their title never claims a correction that is not shown.
    correct_for_prematurity = bool(
        percentile_heights and due_date and due_date > birthday
    )
    percentile_anchor = due_date if correct_for_prematurity else birthday

    measuring_dates: list[datetime] = list(
        actual_heights.values_list("date", flat=True)
    )
    measured_heights = list(actual_heights.values_list("height", flat=True))

    actual_heights_trace = go.Scatter(
        name=_("Height"),
        x=measuring_dates,
        y=measured_heights,
        fill="tozeroy",
        mode="lines+markers",
    )

    if percentile_heights:
        percentile_heights = percentile_heights.order_by("age_in_days")
        dates = list(
            map(
                lambda age: percentile_anchor + age,
                percentile_heights.values_list("age_in_days", flat=True),
            )
        )

        # reduce percentile data xrange to end 1 day after last height measurement in for formatting purposes
        # https://github.com/babybuddy/babybuddy/pull/708#discussion_r1332335789
        # When anchored to the due date the last measurement may fall before the
        # first percentile point, so slice by comparison rather than index.
        last_date_for_percentiles = min(max(dates), max(measuring_dates))
        visible_points = sum(1 for date in dates if date <= last_date_for_percentiles)
        end_index = max(visible_points, 1)
        dates = dates[:end_index]

        percentile_height_3_trace = go.Scatter(
            name=_("P3"),
            x=dates,
            y=list(percentile_heights.values_list("p3_height", flat=True))[:end_index],
            line={"color": "red"},
        )
        percentile_height_15_trace = go.Scatter(
            name=_("P15"),
            x=dates,
            y=list(percentile_heights.values_list("p15_height", flat=True))[:end_index],
            line={"color": "orange"},
        )
        percentile_height_50_trace = go.Scatter(
            name=_("P50"),
            x=dates,
            y=list(percentile_heights.values_list("p50_height", flat=True))[:end_index],
            line={"color": "green"},
        )
        percentile_height_85_trace = go.Scatter(
            name=_("P85"),
            x=dates,
            y=list(percentile_heights.values_list("p85_height", flat=True))[:end_index],
            line={"color": "orange"},
        )
        percentile_height_97_trace = go.Scatter(
            name=_("P97"),
            x=dates,
            y=list(percentile_heights.values_list("p97_height", flat=True))[:end_index],
            line={"color": "red"},
        )

    data = [
        actual_heights_trace,
    ]
    layout_args = utils.default_graph_layout_options()
    layout_args["barmode"] = "stack"
    layout_args["title"] = "<b>" + _("Height") + "</b>"
    if correct_for_prematurity:
        layout_args["title"] += (
            "<br><sup>" + _("Percentiles plotted by corrected age") + "</sup>"
        )
    layout_args["xaxis"]["title"] = _("Date")
    layout_args["xaxis"]["rangeselector"] = utils.rangeselector_date()
    layout_args["yaxis"]["title"] = _("Height")
    if percentile_heights:
        # zoom in on the relevant dates
        layout_args["xaxis"]["range"] = [
            birthday,
            max(measuring_dates) + timedelta(days=1),
        ]
        layout_args["yaxis"]["range"] = [0, max(measured_heights) * 1.5]
        data.extend(
            [
                percentile_height_97_trace,
                percentile_height_85_trace,
                percentile_height_50_trace,
                percentile_height_15_trace,
                percentile_height_3_trace,
            ]
        )

    fig = go.Figure({"data": data, "layout": go.Layout(**layout_args)})
    if as_figure:
        return fig
    output = plotly.plot(fig, output_type="div", include_plotlyjs=False)
    return utils.split_graph_output(output)
