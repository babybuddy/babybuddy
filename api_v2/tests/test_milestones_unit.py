"""Milestone unit tests isolate ORM, clocks, and authentication boundaries."""

import importlib
from datetime import date
from types import SimpleNamespace
from unittest.mock import Mock, patch
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import SimpleTestCase, RequestFactory
from django.utils.translation import override
from ninja.errors import HttpError
from core.models import Child, MilestoneAchievement
from core.milestones import domain, services
from core.milestones.catalog import CATALOG, BY_CODE
from core.milestones.messages import messages
from api_v2 import milestones as api

D = date


class MilestoneUnits(SimpleTestCase):
    def setUp(self):
        patcher = patch("core.milestones.custom.DevelopmentalMilestone.objects.all")
        self.custom_query = patcher.start()
        self.custom_query.return_value.order_by.return_value = []
        self.addCleanup(patcher.stop)

    def test_calendar_anniversaries_fractional_months_and_window(self):
        self.assertEqual(domain.shift_month(D(2024, 1, 31), 1), D(2024, 2, 29))
        self.assertEqual(domain.shift_month(D(2023, 1, 31), 1), D(2023, 2, 28))
        self.assertEqual(domain.shift_month(D(2024, 2, 29), 12), D(2025, 2, 28))
        self.assertEqual(domain.age_date(D(2026, 1, 1), "3.8"), D(2026, 4, 25))
        self.assertEqual(
            domain.calendar_window(D(2026, 1, 15)), (D(2025, 12, 1), D(2026, 2, 28))
        )
        self.assertEqual(
            domain.calendar_window(D(2026, 12, 31)), (D(2026, 11, 1), D(2027, 1, 31))
        )

    def test_projection_overlap_overdue_history_and_before_birth(self):
        birth = D(2026, 1, 1)
        entries = [
            domain.Milestone(code, code, "BR", "assessment_band", minimum, maximum)
            for code, minimum, maximum in [
                ("old", "0", "1"),
                ("overlap", "1", "6"),
                ("future", None, "8"),
                ("point", None, "4"),
                ("edge", "0", "2"),
            ]
        ]
        day = D(2026, 4, 1)
        rows = domain.project(
            entries, birth, day, {"old": D(2026, 4, 2), "point": D(2026, 3, 1)}
        )
        self.assertEqual([r["code"] for r in rows], ["old", "edge", "point", "overlap"])
        self.assertEqual(rows[0]["status"], "overdue")
        self.assertEqual(rows[2]["status"], "achieved")
        self.assertEqual(rows[3]["status"], "expected")
        self.assertFalse(domain.project(entries, birth, D(2025, 12, 31), {}))
        self.assertNotIn(
            "old",
            [r["code"] for r in domain.project(entries, birth, day, {"old": birth})],
        )
        exact = domain.project([entries[0]], birth, D(2026, 2, 1), {})
        self.assertEqual(exact[0]["status"], "expected")
        self.assertEqual(
            domain.project([entries[0]], birth, D(2026, 2, 2), {})[0]["status"],
            "overdue",
        )

    def test_catalog_model_migration_and_translation_contracts(self):
        self.assertEqual(len(CATALOG), 58)
        self.assertEqual(len(BY_CODE), 58)
        self.assertEqual(
            MilestoneAchievement._meta.constraints[0].fields, ("child", "code")
        )
        migration = importlib.import_module("core.migrations.0051_milestoneachievement")
        self.assertEqual(migration.Migration.operations[0].name, "MilestoneAchievement")
        with override("pt-br"):
            self.assertEqual(str(BY_CODE["who_walking_alone"].text), "Anda sem ajuda.")
            self.assertEqual(
                messages()["Developmental milestones"], "Marcos do desenvolvimento"
            )
        with override("en"):
            self.assertEqual(
                messages()["Developmental milestones"], "Developmental milestones"
            )

    def test_authorization_active_child_and_capabilities(self):
        user = Mock()
        user.has_perm.return_value = False
        with (
            patch.object(services, "require_active") as active,
            patch.object(Child.objects, "get") as child,
        ):
            with self.assertRaises(PermissionDenied):
                services.require_child(user, 1)
            child.assert_not_called()
            user.has_perm.return_value = True
            self.assertIs(services.require_child(user, 7), child.return_value)
            child.assert_called_once_with(pk=7)
            active.side_effect = PermissionDenied
            with self.assertRaises(PermissionDenied):
                services.require_child(user, 7)
        self.assertTrue(services.permissions(user)["can_mark"])
        user.has_perm.side_effect = lambda p: p != "core.change_milestoneachievement"
        self.assertFalse(services.permissions(user)["can_mark"])
        for day in [D(1900, 1, 1), D(9998, 1, 1)]:
            with self.assertRaises(ValidationError):
                services.validate_day(day)
        services.validate_day(D(1901, 1, 1))

    def test_listing_translates_and_filters_observations_by_child(self):
        child = SimpleNamespace(birth_date=D(2026, 1, 1))
        with (
            patch.object(services, "require_child", return_value=child),
            patch.object(MilestoneAchievement.objects, "filter") as query,
        ):
            query.return_value.values_list.return_value = [
                ("br_watches_face", D(2026, 1, 15))
            ]
            page = services.listing(Mock(), 2, D(2026, 2, 1))
            query.assert_called_once_with(child=child)
            self.assertEqual(page["window_start"], D(2026, 1, 1))
            row = next(r for r in page["items"] if r["code"] == "br_watches_face")
            self.assertEqual(row["status"], "achieved")
            self.assertIn("https://", row["source_url"])
            self.assertEqual(row["reference_type"], "assessment_band")

    def test_record_validation_and_idempotent_mutations(self):
        child = SimpleNamespace(birth_date=D(2026, 1, 1))
        user = Mock()
        with (
            patch.object(services, "require_child", return_value=child),
            patch.object(
                services,
                "permissions",
                return_value={"can_mark": True, "can_clear": True},
            ) as permissions,
            patch.object(services.timezone, "localdate", return_value=D(2026, 6, 1)),
            patch.object(MilestoneAchievement.objects, "update_or_create") as save,
            patch.object(MilestoneAchievement.objects, "filter") as query,
        ):
            services.record(user, 1, "br_watches_face", D(2026, 1, 1), True)
            save.assert_called_once_with(
                child=child,
                code="br_watches_face",
                defaults={"achieved_on": D(2026, 1, 1)},
            )
            services.record(user, 1, "br_watches_face", D(2026, 6, 1), False)
            query.assert_called_once_with(child=child, code="br_watches_face")
            query.return_value.delete.assert_called_once()
            for day in [D(2025, 12, 31), D(2026, 6, 2)]:
                with self.assertRaises(ValidationError):
                    services.record(user, 1, "br_watches_face", day, True)
            with self.assertRaises(ValidationError):
                services.record(user, 1, "unknown", D(2026, 1, 1), True)
            permissions.return_value = {"can_mark": False, "can_clear": False}
            for value in [True, False]:
                with self.assertRaises(PermissionDenied):
                    services.record(user, 1, "br_watches_face", D(2026, 1, 1), value)

    def test_endpoint_delegation_and_error_mapping(self):
        request = RequestFactory().post("/")
        request.user = Mock()
        request._dont_enforce_csrf_checks = True
        with patch.object(services, "listing", return_value={}) as listing:
            self.assertEqual(api.listing(request, 2, D(2026, 4, 1)), {})
            listing.assert_called_once_with(request.user, 2, D(2026, 4, 1))
            for error, code in [(PermissionDenied(), 403), (Child.DoesNotExist(), 404)]:
                listing.side_effect = error
                with self.assertRaises(HttpError) as context:
                    api.listing(request, 2, D(2026, 4, 1))
                self.assertEqual(context.exception.status_code, code)
            listing.side_effect = ValidationError("Invalid")
            self.assertEqual(api.listing(request, 2, D(2026, 4, 1)).status_code, 422)
        values = dict(
            child_id=2, code="br_watches_face", day=D(2026, 4, 1), achieved=True
        )
        with patch.object(services, "record") as record:
            self.assertEqual(
                api.observation(request, api.ObservationInput(**values)),
                {"saved": True},
            )
            record.assert_called_once_with(request.user, **values)
