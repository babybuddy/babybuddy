"""Deterministic tests for descriptive PDF feeding infographics."""

from datetime import date, timedelta, timezone
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch
from django.test import SimpleTestCase
from django.utils import translation
from reports.feeding_breakdown import feeding_breakdown
from reports.pdf.duration import duration_label
from reports.pdf.feeding_infographics import breastfeeding_html, feeding_infographics
from reports.tests.test_feeding_summary_unit import LOWER, UPPER, row, food
from reports import feeding_summary_queries as queries


class BreakdownTests(SimpleTestCase):
    def test_sides_clipping_and_counts_without_bilateral_estimation(self):
        result = feeding_breakdown(
            [
                row(
                    method="left breast",
                    start=LOWER - timedelta(minutes=20),
                    end=LOWER + timedelta(minutes=10),
                ),
                row(
                    method="right breast",
                    start=UPPER - timedelta(minutes=20),
                    end=UPPER + timedelta(minutes=10),
                ),
                row(method="both breasts", end=LOWER + timedelta(minutes=15)),
                row(
                    method="left breast", start=UPPER, end=UPPER + timedelta(minutes=5)
                ),
                row(
                    method="left breast", start=LOWER + timedelta(minutes=1), end=LOWER
                ),
            ],
            LOWER,
            UPPER,
        )
        self.assertEqual(
            result["sides"],
            {
                "left breast": {"count": 1, "seconds": 600},
                "right breast": {"count": 1, "seconds": 1200},
                "both breasts": {"count": 1, "seconds": 900},
            },
        )
        self.assertEqual(result["amounts"], [])

    def test_types_portions_missing_values_and_boundary(self):
        rows = [
            row(amount=0.12, amount_kind="volume"),
            row(amount=0.08, amount_kind="volume"),
            row(type="breast milk", amount=0.05, amount_kind="volume"),
            row(
                type="solid food",
                amount=999,
                amount_kind="weight",
                foods=[food(), food("Yogurt", amount=0.1, amount_kind="volume")],
            ),
            row(amount=0, amount_kind="weight"),
            row(start=UPPER, amount=99, amount_kind="volume"),
            row(method="left breast", amount=99, amount_kind="volume"),
        ]
        for amount, kind in [
            (None, "volume"),
            (-1, "volume"),
            (float("nan"), "volume"),
            (float("inf"), "weight"),
            (30, ""),
        ]:
            rows.append(row(amount=amount, amount_kind=kind))
        result = feeding_breakdown(rows, LOWER, UPPER)
        self.assertEqual(
            result["amounts"],
            [
                {"type": "formula", "volume": 0.2, "weight": 0},
                {"type": "breast milk", "volume": 0.05, "weight": None},
                {"type": "solid food", "volume": 0.1, "weight": 80},
            ],
        )

    def test_empty_and_equivalent_offsets(self):
        self.assertEqual(feeding_breakdown([], LOWER, UPPER)["amounts"], [])
        shifted = timezone(timedelta(hours=-3))
        result = feeding_breakdown(
            [
                row(
                    method="left breast",
                    start=LOWER.astimezone(shifted),
                    end=(LOWER + timedelta(minutes=5)).astimezone(shifted),
                )
            ],
            LOWER,
            UPPER,
        )
        self.assertEqual(result["sides"]["left breast"], {"count": 1, "seconds": 300})

    def test_query_opt_in_converts_breakdown_using_profile_units(self):
        from django.db.models.query import ModelIterable

        record = NS(**row(amount=0.12, amount_kind="volume"))
        record.food_portions = Mock()
        record.food_portions.all.return_value = []
        user = Mock(
            is_active=True,
            settings=NS(feeding_volume_unit="ml", feeding_weight_unit="kg"),
        )
        with patch.object(queries, "Child"), patch.object(
            queries, "Feeding"
        ) as feeding, patch.object(queries, "FeedingFood") as portions, patch.object(
            queries, "access_expired", return_value=False
        ), patch.object(
            queries, "breast_insight", return_value={}
        ), queries.timezone.override(
            "UTC"
        ):
            portions.objects.select_related.return_value._iterable_class = ModelIterable
            feeding.objects.filter.return_value.filter.return_value.prefetch_related.return_value.order_by.return_value = [
                record
            ]
            result = queries.feeding_summary(
                user, 1, 7, date(2026, 11, 30), include_breakdown=True
            )
            self.assertEqual(
                result["breakdown"]["amounts"],
                [
                    {
                        "type": "formula",
                        "volume": {"value": 120, "unit": "mL"},
                        "weight": None,
                    }
                ],
            )
            self.assertNotIn(
                "breakdown", queries.feeding_summary(user, 1, 7, date(2026, 11, 30))
            )


class PresentationTests(SimpleTestCase):
    def test_duration_hours_minutes_seconds_and_rounding(self):
        with translation.override("en"):
            for seconds, expected in [
                (0, "0 s"),
                (-1, "0 s"),
                (59.5, "1 min"),
                (3600, "1 h"),
                (3661, "1 h 1 min 1 s"),
                (8100, "2 h 15 min"),
                (90061, "25 h 1 min 1 s"),
            ]:
                self.assertEqual(duration_label(seconds), expected)
        with translation.override("pt-br"):
            self.assertEqual(duration_label(8100), "2 h 15 min")

    def test_sides_leader_ties_empty_and_unknown_durations(self):
        self.assertEqual(feeding_infographics(None), "")
        self.assertEqual(feeding_infographics({}), "")
        empty = feeding_breakdown([], LOWER, UPPER)
        self.assertEqual(breastfeeding_html(empty["sides"]), "")
        data = feeding_breakdown(
            [row(method="left breast"), row(method="both breasts")], LOWER, UPPER
        )
        with translation.override("en"):
            html = breastfeeding_html(data["sides"])
            self.assertIn("Most used breast: Left breast", html)
            self.assertIn("2 sessions", html)
            self.assertIn("1 session", html)
            self.assertIn("10 min", html)
            self.assertIn("Not recorded", html)
            self.assertIn("no separate time per side", html)
            data["sides"]["right breast"]["count"] = 1
            self.assertIn("Tied results", breastfeeding_html(data["sides"]))
            data["sides"]["right breast"]["count"] = 3
            self.assertIn(
                "Most used breast: Right breast", breastfeeding_html(data["sides"])
            )
            self.assertIn("0 s", breastfeeding_html(data["sides"]))
            carry = feeding_breakdown(
                [row(method="left breast", start=LOWER - timedelta(minutes=5))],
                LOWER,
                UPPER,
            )
            self.assertNotIn("Most used breast", breastfeeding_html(carry["sides"]))
            zero = feeding_breakdown(
                [row(method="left breast", end=LOWER)], LOWER, UPPER
            )
            self.assertIn("width:0.00%", breastfeeding_html(zero["sides"]))

    def test_typed_amounts_escape_unknown_types_and_keep_dimensions_separate(self):
        data = feeding_breakdown([], LOWER, UPPER)
        data["amounts"] = [
            dict(type="formula", volume={"value": 120, "unit": "mL"}, weight=None),
            dict(type="breast milk", volume={"value": 60, "unit": "mL"}, weight=None),
            dict(type="<unknown>", volume=None, weight={"value": 0, "unit": "g"}),
        ]
        with translation.override("en"):
            html = feeding_infographics({"breakdown": data})
            self.assertIn("Feeding volume by type", html)
            self.assertIn("Feeding weight by type", html)
            self.assertIn("Formula", html)
            self.assertIn("120 mL", html)
            self.assertIn("60 mL", html)
            self.assertIn("width:50.00%", html)
            self.assertIn("&lt;unknown&gt;", html)
            self.assertIn("0 g", html)
            self.assertNotIn("<unknown>", html)
            data["amounts"] = []
            self.assertEqual(feeding_infographics({"breakdown": data}), "")

    def test_readable_duration_in_comparison_cards_and_narratives(self):
        from reports.care_analysis import feeding_comparison
        from reports.care_analysis_presentation import feeding_section
        from reports.care_infographics import feeding_visual

        analysis = feeding_comparison([8100, 3661, 7200, 5400])
        with translation.override("en"):
            metrics, comparison = feeding_visual(analysis, "2026-12-07", duration_label)
            self.assertEqual(metrics[0]["value"], "2 h 15 min")
            self.assertEqual(metrics[1]["value"], "1 h 30 min")
            self.assertIn("h", metrics[2]["value"])
            self.assertIn("h", comparison["lower"])
            self.assertIn("h", comparison["upper"])
            section = feeding_section(analysis, "2026-12-07", duration_label)
            self.assertIn("2 h 15 min", section["paragraphs"][0])
            self.assertIn("1 h 1 min 1 s", section["paragraphs"][3])
            self.assertIn("2 h", section["paragraphs"][3])
            self.assertIn(
                "135.0 min", feeding_visual(analysis, "2026-12-07")[0][0]["value"]
            )

    def test_pdf_omits_hourly_chart_and_peak_sentence(self):
        from reports.pdf.domain import summarize
        from reports.pdf.render import report_html

        snapshot = dict(
            child="Example",
            start="2026-12-01",
            end="2026-12-07",
            days=7,
            records=[
                dict(kind="Feeding", day="2026-12-01", hour=6),
                dict(kind="Feeding", day="2026-12-02", hour=8),
                dict(kind="Feeding", day="2026-12-02", hour=8),
                dict(kind="Sleep", day="2026-12-01", hour=23),
            ],
        )
        result = summarize(snapshot)
        self.assertIsNotNone(result["sections"][0]["peak"])
        with translation.override("en"):
            html = report_html(snapshot, result)
        self.assertNotIn("Records by hour", html)
        self.assertNotIn("hourly-chart", html)
        self.assertNotIn("most frequently recorded time window", html)
