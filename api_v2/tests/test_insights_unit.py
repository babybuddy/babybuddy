"""Isolated rules, presentation, persistence boundaries and reference loading."""

from datetime import date, datetime, time, timedelta, timezone as utc
from types import SimpleNamespace as Record
from unittest.mock import Mock, patch, mock_open
from django.test import SimpleTestCase
from django.utils import timezone, translation
from core import models, forms
from reports import measurements, insights, services, references


def weight(value=4000, unit="g", at=None, pk=1, day=date(2026, 1, 2)):
    return Record(pk=pk, weight=value, unit=unit, measured_time=at, date=day)


def height(value=50, unit="cm", pk=1, day=date(2026, 1, 2)):
    return Record(pk=pk, height=value, unit=unit, date=day)


class InsightUnitTests(SimpleTestCase):
    def test_conversion_and_unknown_or_invalid_measurements(self):
        for value, unit, is_weight, expected in [
            (1000, "g", True, 1),
            (1, "kg", True, 1),
            (1, "lb", True, 0.45359237),
            (1, "in", False, 2.54),
            (50, "cm", False, 50),
            (1, "", True, None),
            (1, "kg", False, None),
            (0, "cm", False, None),
            (-1, "g", True, None),
            (float("nan"), "g", True, None),
            (float("inf"), "cm", False, None),
        ]:
            self.assertEqual(
                measurements.normalized(value, unit, weight=is_weight), expected
            )

    def test_bmi_uses_same_day_latest_valid_height_and_preserves_each_weight(self):
        weights = [
            weight(at=time(18), pk=2),
            weight(at=time(8)),
            weight(unit=""),
            weight(day=date(2026, 1, 3)),
            weight(),
        ]
        heights = [
            height(40, pk=1),
            height(50, pk=2),
            height(0, pk=3),
            height(60, day=date(2026, 1, 1)),
        ]
        result = measurements.calculated_bmi(weights, heights)
        self.assertEqual(
            result,
            [
                ("2026-01-01", 11.11),
                ("2026-01-02", 16),
                ("2026-01-02T08:00:00", 16),
                ("2026-01-02T18:00:00", 16),
                ("2026-01-03", 16),
            ],
        )
        self.assertEqual(measurements.calculated_bmi([weight()], []), [])
        self.assertEqual(
            measurements.calculated_bmi(
                [weight(8.8184904874, "lb")], [height(19.68503937, "in")]
            )[0][1],
            16,
        )

    def test_growth_normalizes_units_keeps_unknowns_and_limits_reference_dates(self):
        child = Record(birth_date=date(2026, 1, 1), due_date=date(2026, 1, 2))
        reference = [
            {"age": day, **{f"P{p}": p for p in (3, 15, 50, 85, 97)}}
            for day in (0, 1, 10)
        ]
        with translation.override("en"):
            result = insights.growth(
                [weight(at=time(8)), weight(unit=""), weight(0, "kg")],
                "weight",
                "Weight",
                child,
                reference,
            )
        self.assertEqual(result["data"][0]["y"], [4])
        self.assertEqual(result["data"][0]["x"], ["2026-01-02T08:00:00"])
        self.assertEqual(len(result["unconverted"]), 2)
        self.assertEqual(len(result["data"]), 6)
        self.assertEqual(result["data"][1]["x"], ["2026-01-02"])
        self.assertIn("corrected age", result["layout"]["title"]["text"])
        self.assertIn("kg", result["layout"]["yaxis"]["title"]["text"])
        child.due_date = None
        self.assertEqual(insights.growth([], "height", "Height", child, [])["data"], [])
        self.assertEqual(
            insights.growth([height(20, "in")], "height", "Height", child, [])["data"][
                0
            ]["y"],
            [50.8],
        )

    def test_manual_and_calculated_bmi_are_separate(self):
        with translation.override("en"):
            result = insights.bmi(
                [Record(pk=1, date=date(2026, 1, 2), bmi=15)], [weight()], [height()]
            )
        self.assertEqual([t["name"] for t in result["data"]], ["Recorded BMI", "BMI"])
        self.assertEqual([t["y"] for t in result["data"]], [[15], [16]])
        self.assertEqual(insights.bmi([], [], [])["data"], [])

    def test_duration_splits_midnight_and_uses_elapsed_time_on_both_dst_transitions(
        self,
    ):
        def interval(start, end):
            return Record(
                start=datetime.fromisoformat(start), end=datetime.fromisoformat(end)
            )

        with timezone.override("America/New_York"):
            result = insights.pumping_duration(
                [
                    interval("2026-03-07T23:30:00-05:00", "2026-03-08T03:30:00-04:00"),
                    interval("2026-11-01T00:30:00-04:00", "2026-11-01T02:30:00-05:00"),
                ]
            )
        self.assertEqual(result["data"][0]["y"], [30, 150, 180])
        with timezone.override("UTC"):
            result = insights.pumping_duration(
                [interval("2026-01-01T23:30:00+00:00", "2026-01-03T00:30:00+00:00")]
            )
        self.assertEqual(result["data"][0]["y"], [30, 1440, 30])
        self.assertEqual(insights.pumping_duration([])["data"], [])
        self.assertEqual(
            insights.pumping_duration(
                [interval("2026-01-01T00:00:00+00:00", "2026-01-01T00:00:00+00:00")]
            )["data"],
            [],
        )

    def test_feeding_occurrences_preserve_missing_positions_and_daily_totals(self):
        def feeding(pk, at, amount):
            return Record(
                pk=pk,
                end=datetime.fromisoformat(at),
                amount=amount,
                method="bottle",
                amount_kind="",
                get_type_display=lambda: "Milk",
            )

        with timezone.override("America/Sao_Paulo"), translation.override("en"):
            result = insights.feeding_occurrences(
                [
                    feeding(3, "2026-01-02T02:00:00+00:00", 20),
                    feeding(1, "2026-01-01T12:00:00+00:00", None),
                    feeding(2, "2026-01-01T15:00:00+00:00", 30),
                    feeding(4, "2026-01-02T12:00:00+00:00", 0),
                ]
            )
        self.assertEqual(
            [r["name"] for r in result["data"]],
            [
                "Feeding 1 (Unit not specified)",
                "Feeding 2 (Unit not specified)",
                "Feeding 3 (Unit not specified)",
            ],
        )
        self.assertEqual([r["y"] for r in result["data"]], [[0], [30], [20]])
        self.assertEqual(result["data"][2]["x"], ["2026-01-01"])
        self.assertIn("Milk", result["data"][2]["hovertext"][0])
        self.assertEqual(insights.feeding_occurrences([])["data"], [])

    def test_reference_reader_uses_bundled_table_with_fake_filesystem(self):
        for sex, filename in [("boy", "boys"), ("girl", "girls")]:
            with patch(
                "pathlib.Path.open",
                mock_open(read_data="Age,P3,P15,P50,P85,P97\n0,32,33,34,35,36\n"),
            ) as reader:
                self.assertEqual(
                    references.head_reference(sex)[0],
                    dict(age=0, P3=32, P15=33, P50=34, P85=35, P97=36),
                )
                reader.assert_called_once()
        with self.assertRaises(KeyError):
            references.head_reference("invalid")

    def test_service_queries_growth_and_reference_under_permission_boundary(self):
        user = Mock(is_active=True)
        child = Record(birth_date=date(2026, 1, 1), due_date=None)
        reference = Record(
            age_in_days=timedelta(days=0),
            **{f"p{p}_weight": p for p in (3, 15, 50, 85, 97)},
            **{f"p{p}_height": p for p in (3, 15, 50, 85, 97)},
        )
        with (
            patch.object(services, "access_expired", return_value=False),
            patch.object(models.Child.objects, "get", return_value=child),
        ):
            for name, model, records in [
                ("weight", models.Weight, [weight()]),
                ("height", models.Height, [height()]),
                (
                    "head-circumference",
                    models.HeadCircumference,
                    [
                        Record(
                            pk=1,
                            date=date(2026, 1, 2),
                            unit="cm",
                            head_circumference=35,
                        )
                    ],
                ),
            ]:
                with (
                    patch.object(
                        model.objects, "filter", return_value=records
                    ) as query,
                    patch.object(
                        services, "growth_insight", return_value={"kind": "weight"}
                    ),
                    patch.object(models.WeightPercentile.objects, "filter") as wr,
                    patch.object(models.HeightPercentile.objects, "filter") as hr,
                    patch.object(
                        services,
                        "head_reference",
                        return_value=[dict(age=0, P3=1, P15=2, P50=3, P85=4, P97=5)],
                    ),
                ):
                    wr.return_value.order_by.return_value = [reference]
                    hr.return_value.order_by.return_value = [reference]
                    for sex in ("off", "boy", "girl"):
                        result = services.report_data(user, 1, name, sex)
                        self.assertEqual(len(result["data"]), 1 if sex == "off" else 6)
                    query.assert_called_with(child=child)
                    if name != "head-circumference":
                        self.assertEqual(
                            len(services.report_data(user, 1, name + "-boy")["data"]), 6
                        )

    def test_service_bmi_does_not_read_sources_without_permissions_and_care_dispatch(
        self,
    ):
        user = Mock(is_active=True)
        with (
            patch.object(services, "access_expired", return_value=False),
            patch.object(models.Child.objects, "get"),
            patch.object(models.BMI.objects, "filter", return_value=[]),
            patch.object(services, "bmi_insight", return_value={"kind": "bmi"}) as card,
            patch.object(
                models.Weight.objects, "filter", return_value=[weight()]
            ) as weights,
            patch.object(
                models.Height.objects, "filter", return_value=[height()]
            ) as heights,
        ):
            user.has_perms.side_effect = [True, False]
            self.assertEqual(services.report_data(user, 1, "bmi")["data"], [])
            weights.assert_not_called()
            heights.assert_not_called()
            card.assert_not_called()
            user.has_perms.side_effect = None
            user.has_perms.return_value = True
            self.assertEqual(services.report_data(user, 1, "bmi")["data"][0]["y"], [16])
            card.assert_called_once()
            with patch.object(models.Pumping.objects, "filter", return_value=[]):
                self.assertEqual(
                    services.report_data(user, 1, "pumping-duration")["data"], []
                )
            with patch.object(models.Feeding.objects, "filter", return_value=[]):
                self.assertEqual(
                    services.report_data(
                        user, 1, "feeding-amounts", grouping="occurrence"
                    )["data"],
                    [],
                )
