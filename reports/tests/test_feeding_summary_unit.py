"""Deterministic units for feeding summaries, presentation and API boundaries."""

from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch
from django.core.exceptions import PermissionDenied
from django.test import SimpleTestCase
from ninja.errors import HttpError
from reports.feeding_summary import summarize_feedings
from reports import feeding_summary_queries as queries
from reports.pdf.feeding import feeding_html, feeding_metrics, food_highlights, quantity
from api_v2 import feeding_summary as api

LOWER = datetime(2026, 11, 29, tzinfo=timezone.utc)
UPPER = LOWER + timedelta(days=2)


def row(**changes):
    return (
        dict(
            start=LOWER,
            end=LOWER + timedelta(minutes=10),
            day="2026-11-29",
            type="formula",
            method="bottle",
            amount=None,
            amount_kind="",
            foods=[],
            **changes,
        )
        if not changes
        else {**row(), **changes}
    )


def food(name="Apple", **changes):
    return dict(name=name, amount=80, amount_kind="weight", rating=5) | changes


class FeedingSummaryTests(SimpleTestCase):
    def test_separates_dimensions_ratings_and_unknown_legacy_amounts(self):
        result = summarize_feedings(
            [
                row(amount=0.12, amount_kind="volume"),
                row(
                    type="solid food",
                    amount=999,
                    amount_kind="weight",
                    foods=[
                        food(),
                        food("Yogurt", amount=0.1, amount_kind="volume", rating=None),
                    ],
                ),
                row(
                    start=LOWER + timedelta(days=1),
                    day="2026-11-30",
                    type="solid food",
                    foods=[food(rating=3), food("Pear", amount=None, rating=None)],
                ),
                row(amount=20),
                row(amount=float("inf")),
                row(amount=-1),
                row(
                    type="solid food",
                    foods=[food("Unknown", amount=4, amount_kind="", rating=0)],
                ),
                row(type="solid food", foods=[food("Zero", amount=0, rating=None)]),
            ],
            LOWER,
            UPPER,
        )
        self.assertEqual(result["count"], 8)
        self.assertEqual(result["active_days"], 2)
        self.assertAlmostEqual(result["volume"], 0.22)
        self.assertEqual(result["weight"], 160)
        self.assertEqual(result["unspecified_count"], 2)
        self.assertEqual(result["food_count"], 5)
        self.assertEqual(result["leaders"]["uses"], ["Apple"])
        self.assertEqual(result["leaders"]["rating"], ["Apple"])
        apple = result["foods"][0]
        self.assertEqual(
            (
                apple["name"],
                apple["uses"],
                apple["rating"],
                apple["rating_count"],
                apple["days_used"],
                apple["last_day"],
            ),
            ("Apple", 2, 4, 2, 2, "2026-11-30"),
        )
        self.assertIsNone(result["foods"][1]["rating"])
        self.assertEqual(summarize_feedings([], LOWER, UPPER)["foods"], [])

    def test_clips_breastfeeding_at_boundaries_without_adding_legacy_amounts(self):
        result = summarize_feedings(
            [
                row(
                    start=LOWER - timedelta(minutes=20),
                    end=LOWER + timedelta(minutes=10),
                    method="left breast",
                    amount=50,
                ),
                row(
                    start=UPPER - timedelta(minutes=5),
                    end=UPPER + timedelta(minutes=10),
                    method="right breast",
                    amount=50,
                ),
                row(
                    start=UPPER, end=UPPER + timedelta(minutes=5), method="both breasts"
                ),
            ],
            LOWER,
            UPPER,
        )
        self.assertEqual(
            (result["count"], result["breast_count"], result["breast_seconds"]),
            (1, 1, 900),
        )
        self.assertIsNone(result["volume"])
        self.assertEqual(result["unspecified_count"], 0)

    def test_pdf_metrics_and_table_escape_names_and_explain_missing_values(self):
        data = summarize_feedings(
            [
                row(
                    type="solid food",
                    foods=[
                        food("<script>x</script>"),
                        food("Pear", amount=None, rating=None),
                        food("Yogurt", amount=0.12, amount_kind="volume", rating=3),
                    ],
                ),
                row(amount=4),
            ],
            LOWER,
            UPPER,
        )
        for item in [data, *data["foods"]]:
            for kind in ("volume", "weight"):
                item[kind] = (
                    {"value": item[kind], "unit": "L" if kind == "volume" else "g"}
                    if item[kind] is not None
                    else None
                )
        html = feeding_html(data)
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>", html)
        self.assertIn("Not rated", html)
        self.assertIn("Ratings: 1", html)
        self.assertIn("<thead>", html)
        self.assertIn("unknown units", feeding_metrics(data))
        self.assertEqual(feeding_html(None), "")
        self.assertEqual(feeding_html({"foods": []}), "")
        self.assertEqual(feeding_metrics(None), "")
        self.assertEqual(quantity(None), "-")
        self.assertNotIn(
            "unknown units", feeding_metrics(data | {"unspecified_count": 0})
        )

    def test_leaders_keep_ties_and_never_assign_a_rating_to_unrated_foods(self):
        data = summarize_feedings(
            [
                row(
                    type="solid food",
                    foods=[food(str(i), rating=None, amount=None) for i in range(5)],
                )
            ],
            LOWER,
            UPPER,
        )
        self.assertEqual(data["leaders"]["uses"], [str(i) for i in range(5)])
        self.assertEqual(data["leaders"]["rating"], [])
        html = food_highlights(data)
        self.assertIn("Other tied foods: 2", html)
        self.assertIn("Tied results", html)
        self.assertEqual(food_highlights({"leaders": {}}), "")

    @patch.object(queries, "access_expired", return_value=False)
    @patch.object(queries, "FeedingFood")
    @patch.object(queries, "Feeding")
    @patch.object(queries, "Child")
    def test_query_scope_profile_units_and_permissions(
        self, child, feeding, portions, expired
    ):
        from django.db.models.query import ModelIterable

        portions.objects.select_related.return_value._iterable_class = ModelIterable
        user = Mock(
            is_active=True,
            settings=NS(feeding_volume_unit="ml", feeding_weight_unit="kg"),
        )
        record = NS(**row(type="solid food"))
        record.food_portions = Mock()
        record.food_portions.all.return_value = [
            NS(food=NS(name="Apple"), amount=200, amount_kind="weight", rating=4)
        ]
        rows = (
            feeding.objects.filter.return_value.filter.return_value.prefetch_related.return_value.order_by
        )
        rows.return_value = [record]
        with (
            patch.object(
                queries.timezone, "localdate", return_value=date(2026, 11, 30)
            ),
            patch.object(queries, "breast_insight", return_value={"kind": "feeding"}),
            queries.timezone.override("UTC"),
        ):
            result = queries.feeding_summary(user, 12)
        self.assertEqual((result["start"], result["end"]), ("2026-11-01", "2026-11-30"))
        self.assertEqual(result["weight"], {"value": 0.2, "unit": "kg"})
        child.objects.get.assert_called_once_with(pk=12)
        feeding.objects.filter.assert_called_once_with(
            child=child.objects.get.return_value
        )
        user.has_perms.assert_called_with(("core.view_child", "core.view_feeding"))
        with self.assertRaises(ValueError):
            queries.feeding_summary(user, 12, 366)
        user.has_perms.return_value = False
        with self.assertRaises(PermissionDenied):
            queries.feeding_summary(user, 12)
        user.is_active = False
        with self.assertRaises(PermissionDenied):
            queries.feeding_summary(user, 12)
        user.is_active = True
        expired.return_value = True
        with self.assertRaises(PermissionDenied):
            queries.feeding_summary(user, 12)

    @patch.object(api, "feeding_summary")
    def test_endpoint_delegates_and_maps_permissions_and_missing_child(self, service):
        request = NS(user=object())
        service.return_value = {"count": 2}
        self.assertEqual(api.summary(request, 12, 7, date(2026, 11, 30)), {"count": 2})
        service.assert_called_once_with(request.user, 12, 7, date(2026, 11, 30))
        with self.assertRaises(HttpError) as invalid:
            api.summary(request, 12, 3)
        self.assertEqual(invalid.exception.status_code, 422)
        for error, status in [(PermissionDenied, 403), (api.Child.DoesNotExist, 404)]:
            service.side_effect = error
            with self.assertRaises(HttpError) as caught:
                api.summary(request, 12)
            self.assertEqual(caught.exception.status_code, status)

    def test_pdf_composes_food_summary_and_empty_sources_keep_permissions(self):
        from reports.pdf import queries as pdf_queries, render, domain

        data = summarize_feedings(
            [row(type="solid food", foods=[food()])], LOWER, UPPER
        )
        for item in [data, *data["foods"]]:
            for kind in ("volume", "weight"):
                item[kind] = (
                    {"value": item[kind], "unit": "g"}
                    if item[kind] is not None
                    else None
                )
        snapshot = {
            "child": "Example",
            "start": "2026-11-29",
            "end": "2026-11-30",
            "days": 7,
            "feeding_summary": data,
            "records": [
                {
                    "day": "2026-11-29",
                    "hour": 12,
                    "kind": "Feeding",
                    "detail": "Meal",
                    "value": None,
                }
            ],
        }
        html = render.report_html(snapshot, domain.summarize(snapshot))
        self.assertIn("Apple", html)
        self.assertIn("food-table", html)
        self.assertIn("Not recorded", feeding_metrics(data))
        self.assertIn(
            "30 s", feeding_metrics(data | {"breast_count": 1, "breast_seconds": 30})
        )
        user = Mock(is_active=True)
        user.has_perm.side_effect = lambda permission: permission == "core.view_feeding"
        user.has_perms.return_value = False
        with (
            patch.object(pdf_queries, "SOURCES", ()),
            patch.object(pdf_queries, "feeding_summary", return_value=data) as summary,
            patch.object(pdf_queries, "care_insights", return_value=[]),
            patch.object(pdf_queries, "append_snapshot"),
        ):
            result, permissions = pdf_queries.snapshot(
                user, NS(pk=7), 7, date(2026, 11, 30), "UTC"
            )
        self.assertEqual(result["feeding_summary"], data)
        self.assertEqual(permissions, ["core.view_feeding"])
        summary.assert_called_once_with(
            user, 7, 7, date(2026, 11, 30), include_breakdown=True
        )

    def test_report_catalog_dispatches_food_summary_without_graph_conversion(self):
        from reports import services

        with (
            patch.object(services, "allowed", return_value=True),
            patch.object(
                services, "feeding_summary", return_value={"count": 2}
            ) as summary,
        ):
            result = services.report_data("user", 12, "feeding-foods")
        self.assertEqual(
            result, {"data": [], "layout": {}, "feeding_summary": {"count": 2}}
        )
        summary.assert_called_once_with("user", 12)
