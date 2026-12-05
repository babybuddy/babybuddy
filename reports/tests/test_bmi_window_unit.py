"""Deterministic BMI projections with symmetric calendar-date windows."""

from datetime import date, timedelta, time
from types import SimpleNamespace as Record
from unittest.mock import Mock, patch
from django.core.exceptions import PermissionDenied
from django.test import SimpleTestCase
from reports import measurements, bmi_estimates

DAY = date(2026, 11, 20)


def reading(field, value, offset=0, child=1, pk=1, unit=None, at=None):
    return Record(
        **{field: value},
        pk=pk,
        child_id=child,
        date=DAY + timedelta(days=offset),
        unit=unit or ("kg" if field == "weight" else "cm"),
        measured_time=at,
    )


class BmiWindowTests(SimpleTestCase):
    def test_inclusive_boundaries_in_both_directions(self):
        for offset in (-6, -5, 5, 6):
            result = measurements.calculated_bmi(
                [reading("weight", 4)], [reading("height", 50, offset)]
            )
            expected = (
                sorted(
                    [
                        (DAY.isoformat(), 16),
                        ((DAY + timedelta(days=offset)).isoformat(), 16),
                    ]
                )
                if abs(offset) == 5
                else []
            )
            self.assertEqual(result, expected)

    def test_same_day_nearest_and_past_tie_priority(self):
        weights = [reading("weight", 4)]
        for heights, expected in [
            ([reading("height", 50), reading("height", 100, -1)], 16),
            ([reading("height", 50, 1), reading("height", 100, -2)], 16),
            ([reading("height", 50, -2), reading("height", 100, 2)], 16),
        ]:
            self.assertEqual(
                dict(measurements.calculated_bmi(weights, heights))[DAY.isoformat()],
                expected,
            )

    def test_height_anchor_uses_nearest_weight_and_latest_same_day_time(self):
        weights = [
            reading("weight", 4, -1, at=time(18)),
            reading("weight", 8, -1, pk=2, at=time(8)),
            reading("weight", 9, 1),
        ]
        result = measurements.calculated_bmi(weights, [reading("height", 50)])
        self.assertEqual(dict(result)[DAY.isoformat()], 16)
        self.assertEqual(len(result), 4)

    def test_no_cross_child_pairing_and_no_invalid_or_unknown_values(self):
        self.assertEqual(
            measurements.calculated_bmi(
                [reading("weight", 4)], [reading("height", 50, child=2)]
            ),
            [],
        )
        for field, value, unit in [
            ("weight", 0, "kg"),
            ("weight", float("nan"), "kg"),
            ("height", 0, "cm"),
            ("height", 50, "unknown"),
        ]:
            weights = (
                [reading("weight", value, unit=unit)]
                if field == "weight"
                else [reading("weight", 4)]
            )
            heights = (
                [reading("height", value, unit=unit)]
                if field == "height"
                else [reading("height", 50)]
            )
            self.assertEqual(measurements.calculated_bmi(weights, heights), [])

    def test_recalculation_and_same_day_deduplication(self):
        weights, heights = [reading("weight", 4)], [
            reading("height", 50),
            reading("height", 100, pk=2),
        ]
        self.assertEqual(
            measurements.calculated_bmi(weights, heights), [(DAY.isoformat(), 4)]
        )
        heights[1].height = 50
        self.assertEqual(
            measurements.calculated_bmi(weights, heights), [(DAY.isoformat(), 16)]
        )
        self.assertEqual(measurements.calculated_bmi([], heights), [])

    def test_period_expands_inputs_but_filters_projection(self):
        user = Mock(is_active=True)
        with (
            patch.object(bmi_estimates, "access_expired", return_value=False),
            patch.object(bmi_estimates, "Child") as children,
            patch.object(bmi_estimates, "Weight") as weights,
            patch.object(bmi_estimates, "Height") as heights,
        ):
            weights.objects.filter.return_value = [reading("weight", 4, -5)]
            heights.objects.filter.return_value = [reading("height", 50)]
            self.assertEqual(
                bmi_estimates.estimates(user, 1, DAY, DAY),
                [{"at": DAY.isoformat(), "value": 16}],
            )
            expected = {
                "child": children.objects.get.return_value,
                "date__gte": DAY - timedelta(days=5),
                "date__lte": DAY + timedelta(days=5),
            }
            weights.objects.filter.assert_called_with(**expected)
            heights.objects.filter.assert_called_with(**expected)
            self.assertEqual(len(bmi_estimates.estimates(user, 1)), 2)
            self.assertEqual(
                len(bmi_estimates.estimates(user, 1, end=DAY - timedelta(days=1))), 1
            )
            user.has_perms.return_value = False
            with self.assertRaises(PermissionDenied):
                bmi_estimates.estimates(user, 1)
            user.is_active = False
            with self.assertRaises(PermissionDenied):
                bmi_estimates.estimates(user, 1)
