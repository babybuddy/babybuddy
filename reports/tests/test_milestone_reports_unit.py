"""Achievement reporting with isolated persistence and clock boundaries."""

from datetime import date
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch
from django.test import SimpleTestCase
from django.core.exceptions import PermissionDenied
from core.milestones.domain import Milestone
from reports import milestones, services
from reports.pdf import queries, domain, render


class MilestoneReportTests(SimpleTestCase):
    def test_history_dates_catalog_and_source(self):
        user = Mock()
        child = NS(pk=7, birth_date=date(2026, 1, 1))
        definition = Milestone("known", "Lifts <head>", "br", "by_age", None, "2")
        with (
            patch.object(milestones, "require_child", return_value=child),
            patch.object(
                milestones,
                "catalog_for",
                return_value=([definition], {"br": {"name": "Brazil"}}, {}),
            ),
            patch.object(milestones, "MilestoneAchievement") as model,
            patch.object(
                milestones.timezone, "localdate", return_value=date(2026, 11, 30)
            ),
        ):
            query = model.objects.filter.return_value
            query.order_by.return_value = [
                NS(code="unknown", achieved_on=date(2026, 2, 1)),
                NS(code="known", achieved_on=date(2026, 2, 2)),
            ]
            query.filter.return_value = query
            rows = milestones.achievements(user, 7)
            self.assertEqual(rows[0]["day"], "2026-02-02")
            self.assertIn("Brazil", rows[0]["detail"])
            model.objects.filter.assert_called_with(
                child=child, achieved_on__lte=date(2026, 11, 30)
            )
            milestones.achievements(user, 7, date(2026, 2, 1), date(2026, 2, 28))
            query.filter.assert_called_with(achieved_on__gte=date(2026, 2, 1))
            result = milestones.report(user, 7)
            self.assertEqual(result["data"][0]["y"], [1])
            query.order_by.return_value = []
            self.assertEqual(milestones.report(user, 7)["data"], [])

    def test_snapshot_permissions_and_all_highlights_without_invented_time(self):
        user = Mock()
        rows = [
            {
                "code": f"custom_{i}",
                "day": f"2026-11-{24+i:02}",
                "detail": f"Item <{i}>",
                "text": "Item",
                "source": "Family",
            }
            for i in range(7)
        ]
        data = {
            "child": "Test",
            "start": "2026-11-24",
            "end": "2026-11-30",
            "days": 7,
            "records": [],
        }
        permissions = []
        with patch.object(milestones, "achievements", return_value=rows) as history:
            user.has_perm.return_value = False
            milestones.append_snapshot(
                user,
                NS(pk=7),
                date(2026, 11, 24),
                date(2026, 11, 30),
                data,
                permissions,
            )
            history.assert_not_called()
            user.has_perm.return_value = True
            milestones.append_snapshot(
                user,
                NS(pk=7),
                date(2026, 11, 24),
                date(2026, 11, 30),
                data,
                permissions,
            )
            self.assertEqual(
                permissions,
                ["core.view_milestoneachievement", "core.view_developmentalmilestone"],
            )
            summary = domain.summarize(data)
            self.assertEqual(len(summary["sections"][0]["highlights"]), 7)
            self.assertIsNone(summary["sections"][0]["peak"])
            html = render.report_html(data, summary)
            self.assertIn("Item &lt;0&gt;", html)
            self.assertIn("Item &lt;6&gt;", html)
            self.assertIn("Reference periods guide observation", html)
            self.assertNotIn("00:00-05:59", html)
            history.return_value = []
            milestones.append_snapshot(
                user,
                NS(pk=7),
                date(2026, 11, 24),
                date(2026, 11, 30),
                data,
                permissions,
            )
            history.return_value = [{**rows[0], "code": "br_head"}]
            permissions.clear()
            milestones.append_snapshot(
                user,
                NS(pk=7),
                date(2026, 11, 24),
                date(2026, 11, 30),
                data,
                permissions,
            )
            self.assertEqual(permissions, ["core.view_milestoneachievement"])

    def test_dispatch_and_pdf_boundary(self):
        user = Mock()
        with patch.object(services, "allowed", return_value=False):
            with self.assertRaises(PermissionDenied):
                services.report_data(user, 7, "milestones-achieved")
        with (
            patch.object(services, "allowed", return_value=True),
            patch.object(milestones, "report", return_value={"data": []}) as report,
        ):
            self.assertEqual(
                services.report_data(user, 7, "milestones-achieved"), {"data": []}
            )
            report.assert_called_once_with(user, 7)
        user.has_perm.return_value = False
        user.has_perms.return_value = False
        with (
            patch.object(queries, "care_insights", return_value=[]),
            patch.object(queries, "append_snapshot") as append,
        ):
            queries.snapshot(user, NS(pk=7), 7, date(2026, 11, 30), "UTC")
            self.assertEqual(
                append.call_args.args[2:4], (date(2026, 11, 24), date(2026, 11, 30))
            )
