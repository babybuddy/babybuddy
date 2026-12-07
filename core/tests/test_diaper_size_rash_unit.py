"""Pure size arithmetic and permission/form boundaries, without a database."""

from datetime import date, datetime, timezone
from types import SimpleNamespace as NS
from unittest import TestCase
from unittest.mock import Mock, patch
from django import forms
from core.diaper_size_forecast import forecast, size_reference
from core.diaper_size_services import size_forecast
from core.diaper_care_forms import DiaperCareFields
from core.models import DiaperChange
from api.serializers import DiaperChangeSerializer


class RashForm(DiaperCareFields, forms.ModelForm):
    class Meta:
        model = DiaperChange
        fields = ["rash_severity"]


class SizeForecastUnitTests(TestCase):
    today = date(2026, 12, 5)
    points = [("2026-11-25", 6), ("2026-12-05", 6.5)]

    def test_reference_averages_and_missing_bounds(self):
        for size, expected in [
            ("size_03", (4.25, 7)),
            ("size_04", (5.75, 9.75)),
            ("size_05", (9, 12.5)),
            ("size_06", (11.5, 15)),
            ("size_07", (14, 18)),
        ]:
            result = size_reference(size)
            self.assertEqual((result["min_kg"], result["max_kg"]), expected)
            self.assertEqual(len(result["sources"]), 2)
        self.assertIsNone(size_reference("size_01")["min_kg"])
        self.assertEqual(size_reference("size_02")["max_kg"], 5)
        self.assertEqual(len(size_reference("size_02")["sources"]), 1)
        self.assertIsNone(size_reference("unknown"))

    def test_projected_weight_and_boundary_date(self):
        r = forecast(self.points, "size_03", self.today)
        self.assertEqual(r["status"], "estimated")
        self.assertEqual(r["change_on"], "2026-12-15")
        self.assertEqual(r["days_until_change"], 10)
        self.assertEqual(r["next_size"], "size_04")
        self.assertEqual(r["estimated_weight_kg"], 6.5)
        r = forecast(self.points, "size_03", date(2026, 12, 8))
        self.assertAlmostEqual(r["estimated_weight_kg"], 6.65)
        self.assertEqual(r["days_until_change"], 7)

    def test_invalid_or_insufficient_samples(self):
        for points in [
            [],
            [("2026-12-05", 6)],
            [("2026-12-05", 6), ("2026-12-05", 6.2)],
            [("2026-12-06", 7)],
            [("2026-12-01", float("nan")), ("2026-12-02", -1)],
            [("2026-12-01", float("inf"))],
        ]:
            self.assertEqual(
                forecast(points, "size_03", self.today)["status"], "insufficient"
            )
        self.assertEqual(
            forecast(self.points, None, self.today)["status"], "unconfigured"
        )
        self.assertIsNone(forecast(self.points, "size_07", self.today)["next_size"])

    def test_duplicate_date_uses_last_record_not_highest_weight(self):
        points = [("2026-11-25", 6), ("2026-12-05", 8), ("2026-12-05", 6.5)]
        self.assertEqual(
            forecast(points, "size_03", self.today)["latest_weight_kg"], 6.5
        )

    def test_long_range_date_and_old_measurements_remain_available(self):
        points = [("2026-11-27", 3.2), ("2026-12-03", 3.45)]
        result = forecast(points, "size_03", self.today)
        self.assertEqual(result["status"], "estimated")
        self.assertEqual(result["change_on"], "2027-02-27")
        self.assertEqual(result["days_until_change"], 84)
        self.assertIsNone(result["horizon_days"])
        self.assertIsNone(result["valid_until"])
        later = forecast(points, "size_03", date(2027, 1, 5))
        self.assertEqual(later["status"], "estimated")
        self.assertEqual(later["change_on"], result["change_on"])
        self.assertEqual(later["days_until_change"], 53)
        updated = forecast(points + [("2026-12-05", 3.55)], "size_03", self.today)
        self.assertLess(updated["change_on"], result["change_on"])

    def test_unrepresentable_date_is_not_returned(self):
        points = [("2026-12-04", 3), ("2026-12-05", 3.000000000001)]
        self.assertEqual(
            forecast(points, "size_03", self.today)["status"], "invalid_trend"
        )

    def test_non_increasing_trend_and_reached_limit(self):
        for end in [6, 5.9]:
            self.assertEqual(
                forecast(
                    [("2026-11-25", 6), ("2026-12-05", end)], "size_03", self.today
                )["status"],
                "not_increasing",
            )
        self.assertEqual(
            forecast([("2026-12-01", 6), ("2026-12-02", 1)], "size_03", self.today)[
                "status"
            ],
            "invalid_trend",
        )
        self.assertEqual(
            forecast(self.points, "size_03", date(2026, 12, 15))["status"], "reached"
        )
        self.assertIsNone(
            forecast(self.points, "size_03", date(2026, 12, 15))["change_on"]
        )
        with patch(
            "core.diaper_size_forecast.size_reference",
            return_value={"min_kg": 14, "max_kg": None},
        ):
            self.assertEqual(
                forecast(self.points, "size_07", self.today)["status"], "no_upper_bound"
            )
        # A date at the former 30-day cutoff remains included.
        r = forecast([("2026-11-25", 5), ("2026-12-05", 5.5)], "size_03", self.today)
        self.assertEqual(r["change_on"], "2027-01-04")

    @patch("core.diaper_size_services.Child")
    @patch("core.diaper_size_services.Weight")
    def test_permission_and_unit_conversion(self, model, child_model):
        child_model.objects.get.return_value = NS(
            diaper_brand="", diaper_size_limits={}
        )
        now = datetime(2026, 12, 5, 12, tzinfo=timezone.utc)
        user = Mock()
        user.has_perm.return_value = False
        r = size_forecast(user, 1, "size_03", now)
        self.assertEqual(r["status"], "permission_denied")
        self.assertIsNone(r["latest_weight_kg"])
        model.objects.filter.assert_not_called()
        user.has_perm.return_value = True
        model.objects.filter.return_value.order_by.return_value = [
            NS(date=date(2026, 11, 25), weight=6000, unit="g"),
            NS(date=self.today, weight=6.5, unit="kg"),
            NS(date=self.today, weight=100, unit="unknown"),
        ]
        self.assertEqual(
            size_forecast(user, 1, "size_03", now)["change_on"], "2026-12-15"
        )
        model.objects.filter.assert_called_once_with(child_id=1, date__lte=self.today)

    def test_form_choices_omission_and_explicit_clear(self):
        for severity in ["", "mild", "moderate", "severe"]:
            instance = DiaperChange(pk=1, rash_severity="severe")
            with patch.object(instance, "validate_constraints"):
                form = RashForm({"rash_severity": severity}, instance=instance)
                self.assertTrue(form.is_valid(), form.errors)
                self.assertEqual(form.cleaned_data["rash_severity"], severity)
        instance = DiaperChange(pk=1, rash_severity="moderate")
        with patch.object(instance, "validate_constraints"):
            form = RashForm({}, instance=instance)
            self.assertTrue(form.is_valid(), form.errors)
            self.assertEqual(form.cleaned_data["rash_severity"], "moderate")
            self.assertFalse(
                RashForm({"rash_severity": "invalid"}, instance=instance).is_valid()
            )
        self.assertEqual(RashForm().fields["rash_severity"].required, False)
        self.assertEqual(DiaperChange().rash_severity, "")
        serializer = DiaperChangeSerializer()
        self.assertFalse(serializer.fields["rash_severity"].required)
        self.assertTrue(serializer.fields["rash_severity"].allow_blank)

    @patch(
        "core.diaper_size_services.size_forecast",
        return_value={"status": "insufficient"},
    )
    @patch("notifications.diaper_alerts.refresh")
    def test_inventory_summary_includes_authorized_forecast(self, refresh, sizes):
        from core.diaper_inventory_services import summary

        refresh.return_value = (NS(status="ok"), {"current_size": "size_03"})
        user = NS(is_active=True, has_perm=lambda _: True)
        with patch("core.diaper_inventory_services.require_active"):
            result = summary(user, 5)
        self.assertEqual(result["size_forecast"]["status"], "insufficient")
        self.assertEqual(sizes.call_args.args[:3], (user, 5, "size_03"))

    def test_history_detail_displays_rash_choice(self):
        from dashboard.read_model import record_data

        instance = NS(
            time=datetime(2026, 12, 5, 12, tzinfo=timezone.utc),
            pk=1,
            child_id=2,
            rash_severity="severe",
            tags=NS(names=lambda: []),
            _meta=DiaperChange._meta,
            get_rash_severity_display=lambda: "Severe",
        )
        with patch("dashboard.read_model.side_details", return_value=[]):
            with patch(
                "dashboard.simultaneous_pumping.expression_details", return_value=[]
            ):
                data = record_data(instance, "changes", "time", "diaperchange")
        self.assertIn({"label": "Diaper rash", "value": "Severe"}, data["details"])
