"""Exercise the actual graph functions with deterministic, in-memory query fakes."""

from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch
from django.test import SimpleTestCase
from reports import graphs
from reports.catalog import REPORTS
import plotly.graph_objects as go


class Query(list):
    def order_by(self, key):
        return Query(
            sorted(
                self,
                key=lambda item: (
                    item[key.lstrip("-")]
                    if isinstance(item, dict)
                    else getattr(item, key.lstrip("-"))
                ),
                reverse=key.startswith("-"),
            )
        )

    def first(self):
        return self[0] if self else None

    def last(self):
        return self[-1] if self else None

    def exists(self):
        return bool(self)

    def count(self):
        return len(self)

    def annotate(self, **kwargs):
        return self

    def values(self, *args):
        return Query(
            [
                {
                    "date": date(2026, 1, 1),
                    "count": 2,
                    "sum": timedelta(minutes=40),
                    "solid_count": 1,
                    "wet_count": 2,
                    "total": 2,
                }
            ]
        )

    def values_list(self, key, flat=False):
        return [
            item[key] if isinstance(item, dict) else getattr(item, key) for item in self
        ]


class ReportFigureUnitTests(SimpleTestCase):
    def test_json_figures_and_classic_output_share_all_calculations(self):
        start = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)
        records = Query(
            [
                SimpleNamespace(
                    pk=i + 1,
                    amount_kind="",
                    get_type_display=lambda: "Breast milk",
                    start=start + timedelta(hours=i * 3),
                    end=start + timedelta(hours=i * 3, minutes=20),
                    time=start + timedelta(hours=i * 3),
                    duration=timedelta(minutes=20),
                    date=date(2026, 1, i + 1),
                    weight=4 + i,
                    height=50 + i,
                    bmi=16 + i,
                    head_circumference=30 + i,
                    temperature=310.15,
                    unit="K",
                    amount=50,
                    type="breast milk",
                    method="bottle",
                    wet=True,
                    solid=True,
                )
                for i in range(2)
            ]
        )
        seen = set()
        for definition in REPORTS.values():
            if not definition.graph:
                continue
            if definition.graph == "pumping_duration":
                continue
            if definition.graph in seen:
                continue
            seen.add(definition.graph)
            with self.subTest(graph=definition.graph):
                args = [records]
                if definition.model in ("Height", "Weight"):
                    args += [Query(), date(2026, 1, 1)]
                function = getattr(graphs, definition.graph)
                with patch(
                    "plotly.offline.plot",
                    return_value="<div>chart</div><script>chart</script>",
                ) as render:
                    figure = function(*args, as_figure=True)
                    self.assertIsInstance(figure, go.Figure)
                    self.assertTrue(figure.data)
                    render.assert_not_called()
                    html, js = function(*args)
                    self.assertEqual(html, "<div>chart</div>")
                    self.assertEqual(js, "<script>chart</script>")
                    self.assertEqual(
                        render.call_args.args[0].to_json(), figure.to_json()
                    )

    def test_feeding_intervals_attach_to_the_later_record_and_skip_duplicates(self):
        start = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)
        records = Query(
            [SimpleNamespace(start=start + timedelta(hours=i)) for i in (0, 0, 3, 5)]
        )
        figure = graphs.feeding_intervals(records, as_figure=True)
        self.assertEqual(
            list(figure.data[0].x),
            [start + timedelta(hours=3), start + timedelta(hours=5)],
        )
        self.assertEqual(list(figure.data[0].y), [3, 2])
        self.assertEqual(
            graphs.feeding_intervals(Query(records[:1]), as_figure=True), (None, None)
        )

    def test_sleep_totals_split_every_midnight_and_keep_actual_dst_duration(self):
        from zoneinfo import ZoneInfo
        from django.utils import timezone as django_timezone

        zone = ZoneInfo("America/New_York")
        records = Query(
            [
                SimpleNamespace(
                    start=datetime(2026, 3, 7, 23, tzinfo=zone),
                    end=datetime(2026, 3, 9, 1, tzinfo=zone),
                )
            ]
        )
        with django_timezone.override(zone):
            figure = graphs.sleep_totals(records, as_figure=True)
        self.assertEqual(list(figure.data[0].y), [1, 23, 1])
        self.assertEqual(len(figure.data[0].x), 3)

    def test_sleep_totals_handle_the_repeated_hour_at_dst_end(self):
        from zoneinfo import ZoneInfo
        from django.utils import timezone as django_timezone

        zone = ZoneInfo("America/New_York")
        records = Query(
            [
                SimpleNamespace(
                    start=datetime(2026, 11, 1, 1, 30, tzinfo=zone, fold=0),
                    end=datetime(2026, 11, 1, 1, 15, tzinfo=zone, fold=1),
                )
            ]
        )
        with django_timezone.override(zone):
            figure = graphs.sleep_totals(records, as_figure=True)
        self.assertEqual(list(figure.data[0].y), [0.75])
