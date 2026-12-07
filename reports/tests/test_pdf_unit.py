"""Deterministic unit tests with persistence, clock and file boundaries replaced."""

import io
from datetime import date, datetime, timezone as dt_timezone
from types import SimpleNamespace as NS
from unittest.mock import MagicMock, patch
from uuid import uuid4
from django.test import SimpleTestCase, override_settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.utils import translation
from pypdf import PdfReader
from reports.pdf import domain, queries, render, storage, service
from reports import tasks
from api_v2 import pdf_reports as api
from babybuddy.task_config import task_settings
from reports.management.commands import process_pdf_reports as dispatcher

NOW = datetime(2026, 11, 30, 12, tzinfo=dt_timezone.utc)


def example(days=7):
    start, end = domain.period(NOW.date(), days)
    return dict(
        child="Demo <Child>",
        start=start.isoformat(),
        end=end.isoformat(),
        days=days,
        records=[
            dict(
                kind="Sleep",
                day=start.isoformat(),
                hour=19,
                value=2,
                unit="h",
                detail="A calm evening",
            ),
            dict(
                kind="Sleep", day=end.isoformat(), hour=20, value=3, unit="h", detail=""
            ),
            dict(
                kind="Sleep",
                day=end.isoformat(),
                hour=20,
                value=None,
                unit="",
                detail="",
            ),
            dict(
                kind="Baths",
                day=end.isoformat(),
                hour=12,
                value=None,
                unit="",
                detail="<b>Literal text</b>",
            ),
        ],
    )


class DomainTests(SimpleTestCase):
    def test_periods_and_missing_data(self):
        for days in (7, 30, 90):
            data = example(days)
            result = domain.summarize(data)
            self.assertEqual(result["count"], 4)
            self.assertEqual(result["active_days"], 2)
            sleep = result["sections"][0]
            self.assertEqual(sleep["totals"], {"h": 5})
            self.assertEqual(sleep["peak"], 3)
            self.assertEqual(result["sections"][1]["peak"], None)
            self.assertTrue(any(b["count"] is None for b in sleep["buckets"]))
            self.assertEqual(sleep["buckets"][-1]["end"], data["end"])
        with self.assertRaises(ValueError):
            domain.period(NOW.date(), 366)
        data["records"] = []
        self.assertIsNone(domain.summarize(data))

    def test_render_escapes_content_and_delegates_to_pdf_engine(self):
        with patch("weasyprint.HTML") as html:
            html.return_value.write_pdf.return_value = b"%PDF"
            for language in ("en-us", "pt-br", "he", "ja"):
                with translation.override(language):
                    data = example()
                    self.assertEqual(
                        render.render_pdf(data, domain.summarize(data)), b"%PDF"
                    )
                    source = html.call_args.kwargs["string"]
                    self.assertIn("Demo &lt;Child&gt;", source)
                    self.assertIn("&lt;b&gt;Literal text&lt;/b&gt;", source)
                    self.assertIn(
                        'dir="rtl"' if language == "he" else 'dir="ltr"', source
                    )
            with self.assertRaises(ValueError):
                render.deny_external_resource("file:///etc/passwd")


class QueryTests(SimpleTestCase):
    def setUp(self):
        feeding = patch.object(
            queries, "feeding_summary", return_value={"count": 0, "breast_seconds": 0}
        )
        feeding.start()
        self.addCleanup(feeding.stop)
        mock = patch.object(queries, "estimates", return_value=[])
        mock.start()
        self.addCleanup(mock.stop)

    def test_authorization(self):
        user = MagicMock(is_active=True)
        with patch.object(queries, "access_expired", return_value=False):
            queries.authorize(user, ["core.view_sleep"])
            user.has_perms.assert_called_with(["core.view_child", "core.view_sleep"])
            user.has_perms.return_value = False
            with self.assertRaises(PermissionDenied):
                queries.authorize(user)
            user.is_active = False
            with self.assertRaises(PermissionDenied):
                queries.authorize(user)
        with patch.object(queries, "access_expired", return_value=True):
            user.is_active = True
            with self.assertRaises(PermissionDenied):
                queries.authorize(user)

    def test_normalizes_allowed_sources_and_unknown_measurements(self):
        user = MagicMock()
        user.has_perm.return_value = True
        row = NS(
            start=NOW,
            end=NOW.replace(hour=13),
            time=NOW,
            date=NOW.date(),
            notes="notes",
            situation="Reflux",
            get_intensity_display=lambda: "Moderate",
            dosage=2,
            amount=0.12,
            amount_kind="volume",
            foods=True,
            name="Medicine",
            get_dosage_unit_display=lambda: "ml",
            note="Remember",
            unit="kg",
            weight=4,
            height=60,
            head_circumference=35,
            temperature=37,
        )
        with (
            patch.object(queries, "models") as models,
            patch.object(queries, "ActivityEntry") as activities,
            patch.object(queries, "care_insights", return_value=[]),
            patch.object(queries, "append_snapshot"),
            patch("core.food_display.food_details", return_value=["Apple: 80 g"]),
        ):
            for name, field, label in queries.SOURCES:
                query = getattr(
                    models, name
                ).objects.filter.return_value.order_by.return_value
                source_row = NS(**vars(row))
                source_row.unit = {
                    "Height": "cm",
                    "HeadCircumference": "cm",
                    "Temperature": "C",
                }.get(name, "kg")
                query.__iter__.return_value = iter([source_row])
                query.select_related.return_value = [row]
            activities.objects.filter.return_value.select_related.return_value.order_by.return_value = [
                NS(
                    started_at=NOW,
                    ended_at=NOW.replace(hour=13),
                    revision=NS(
                        name="Ball play", area_snapshot=[{"name": "Coordination"}]
                    ),
                )
            ]
            result, permissions = queries.snapshot(user, NS(pk=1), 7, NOW.date(), "UTC")
            self.assertEqual(len(result["records"]), 14)
            self.assertIn(
                "Apple: 80 g",
                next(r["detail"] for r in result["records"] if r["kind"] == "Feeding"),
            )
            self.assertEqual(len(permissions), 14)
            self.assertIn("Coordination", result["records"][-1]["detail"])
            self.assertEqual(
                [r for r in result["records"] if r["kind"] == "Sleep"][0]["value"], 1
            )
            user.has_perm.return_value = False
            result, permissions = queries.snapshot(user, NS(pk=1), 7, NOW.date(), "UTC")
            self.assertEqual(result["records"], [])
        with (
            patch.object(queries, "models") as models,
            patch.object(queries, "care_insights", return_value=[]),
            patch.object(queries, "SOURCES", (("Weight", "date", "Weight"),)),
        ):
            user.has_perm.side_effect = lambda p: p == "core.view_weight"
            row.unit = ""
            models.Weight.objects.filter.return_value.order_by.return_value = [row]
            result, _ = queries.snapshot(user, NS(pk=1), 7, NOW.date(), "UTC")
            self.assertEqual(result["records"], [])


class ServiceTests(SimpleTestCase):
    def setUp(self):
        self.model = patch.object(service, "PDFReport").start()
        self.auth = patch.object(service, "authorize").start()
        patch.object(service, "append_sleep_window").start()
        self.addCleanup(patch.stopall)
        self.user = MagicMock()

    @override_settings(CELERY_ENABLED=True)
    def test_create_validation_and_snapshot(self):
        with (
            patch.object(service, "Child") as child,
            patch.object(
                service, "snapshot", return_value=(example(), ["core.view_sleep"])
            ) as snap,
            patch.object(service.timezone, "localdate", return_value=NOW.date()),
        ):
            report = service.create_report(self.user, 1, 7, NOW.date())
            self.assertEqual(report, self.model.objects.create.return_value)
            self.assertEqual(
                self.model.objects.create.call_args.kwargs["snapshot"], example()
            )
            self.assertEqual(
                self.model.objects.create.call_args.kwargs["permissions"],
                ["core.view_sleep"],
            )
            with self.assertRaises(ValidationError):
                service.create_report(self.user, 1, 7, date(2027, 1, 1))
            snap.return_value = ({"records": []}, [])
            with self.assertRaises(ValidationError):
                service.create_report(self.user, 1, 7, NOW.date())
        with override_settings(CELERY_ENABLED=False):
            with self.assertRaises(ValidationError):
                service.create_report(self.user, 1, 7, NOW.date())

    def test_owner_scoped_history_and_download(self):
        service.list_reports(self.user, 2)
        self.model.objects.filter.assert_called_with(owner=self.user, child_id=2)
        report = self.model.objects.get.return_value
        report.status = "ready"
        report.file_name = "test.pdf"
        with patch.object(service, "open_pdf", return_value="file") as opened:
            self.assertEqual(service.download_report(self.user, 3), "file")
            self.model.objects.get.assert_called_with(pk=3, owner=self.user)
            self.auth.assert_called_with(self.user, report.permissions)
            report.status = "queued"
            with self.assertRaises(ValidationError):
                service.download_report(self.user, 3)
            opened.assert_called_once()

    def test_generate_claim_success_duplicate_and_failure(self):
        active = self.model.objects.filter.return_value
        report = NS(
            id=uuid4(),
            owner=self.user,
            permissions=[],
            language="en",
            timezone="UTC",
            theme="current",
            snapshot=example(),
        )
        self.model.objects.select_related.return_value.get.return_value = report
        with (
            patch.object(service, "render_pdf", return_value=b"pdf"),
            patch.object(service, "write_pdf") as write,
        ):
            service.generate_report(report.id)
            self.assertEqual(active.update.call_args.kwargs["status"], "ready")
            self.assertEqual(write.call_args.args[1], b"pdf")
            active.update.return_value = 0
            service.generate_report(report.id)
            write.assert_called_once()
            active.update.return_value = 1
            write.side_effect = OSError("disk full")
            service.generate_report(report.id)
            self.assertEqual(active.update.call_args.kwargs["status"], "failed")
            report.snapshot["records"] = []
            service.generate_report(report.id)
            self.assertEqual(active.update.call_args.kwargs["status"], "failed")

    @override_settings(CELERY_ENABLED=True)
    def test_dispatch_durable_requests_and_recovery(self):
        publish = MagicMock()
        pending = (
            self.model.objects.filter.return_value.filter.return_value.__getitem__.return_value
        )
        pending.__iter__.return_value = iter([NS(id=1)])
        service.dispatch_pending(publish)
        publish.assert_called_once_with("1")
        self.assertEqual(
            self.model.objects.filter.return_value.update.call_args.kwargs.keys(),
            {"dispatched_at"},
        )
        with override_settings(CELERY_ENABLED=False):
            service.dispatch_pending(publish)
            publish.assert_called_once()


class BoundaryTests(SimpleTestCase):
    def test_storage_atomic_and_contained(self):
        with patch.object(storage, "Path") as path:
            root = path.return_value
            target = root.__truediv__.return_value
            storage.write_pdf("file.pdf", b"pdf")
            target.with_suffix.return_value.open.return_value.__enter__.return_value.write.assert_called_with(
                b"pdf"
            )
            target.with_suffix.return_value.replace.assert_called_with(target)
            resolved = (
                root.resolve.return_value.__truediv__.return_value.resolve.return_value
            )
            resolved.is_relative_to.return_value = True
            self.assertEqual(storage.open_pdf("file.pdf"), resolved.open.return_value)
            resolved.is_relative_to.return_value = False
            with self.assertRaises(FileNotFoundError):
                storage.open_pdf("../secret")
            with self.assertRaises(FileNotFoundError):
                storage.open_pdf("")

    def test_broker_precedence_and_switches(self):
        for env, enabled, internal, broker in [
            ({}, True, True, "redis://127.0.0.1:6379/0"),
            ({"CELERY_ENABLED": "false"}, False, True, "redis://127.0.0.1:6379/0"),
            ({"VALKEY_URL": "redis://external/0"}, True, False, "redis://external/0"),
            (
                {"CELERY_BROKER_URL": "redis://dedicated/0"},
                True,
                True,
                "redis://dedicated/0",
            ),
        ]:
            result = task_settings(env)
            self.assertEqual(
                (
                    result["CELERY_ENABLED"],
                    result["VALKEY_INTERNAL"],
                    result["CELERY_BROKER_URL"],
                ),
                (enabled, internal, broker),
            )
        with self.assertRaises(ValueError):
            task_settings({"CELERY_ENABLED": "wrong"})

    def test_task_and_dispatcher_adapters(self):
        with patch.object(tasks, "generate_report") as generate:
            tasks.generate_pdf.run("id")
            generate.assert_called_once_with("id")
        with (
            patch.object(dispatcher, "close_old_connections"),
            patch.object(
                dispatcher, "dispatch_pending", side_effect=lambda fn: fn("id")
            ),
            patch.object(dispatcher, "generate_pdf") as task,
            patch.object(dispatcher.time, "sleep", side_effect=KeyboardInterrupt),
        ):
            with self.assertRaises(KeyboardInterrupt):
                dispatcher.Command().handle()
            task.apply_async.assert_called_once_with(args=["id"], retry=False)
        with (
            patch.object(dispatcher, "close_old_connections"),
            patch.object(dispatcher, "dispatch_pending", side_effect=OSError),
            patch.object(dispatcher, "logger") as logger,
            patch.object(dispatcher.time, "sleep", side_effect=KeyboardInterrupt),
        ):
            with self.assertRaises(KeyboardInterrupt):
                dispatcher.Command().handle()
            logger.warning.assert_called_once()

    def test_api_success_errors_and_stream_headers(self):
        report = NS(
            id=uuid4(),
            days=7,
            end_date=NOW.date(),
            status="ready",
            created_at=NOW,
            theme="current",
        )
        request = NS(user="user")
        with (
            patch.object(api.service, "list_reports", return_value=[report]),
            patch.object(api.service, "create_report", return_value=report),
            patch.object(
                api.service, "download_report", return_value=io.BytesIO(b"pdf")
            ),
        ):
            self.assertEqual(api.listing(request, 1)["reports"][0]["status"], "ready")
            self.assertEqual(
                api.create(
                    request, api.ReportInput(child_id=1, days=7, end_date=NOW.date())
                )["id"],
                report.id,
            )
            response = api.download(request, report.id)
            self.assertEqual(response["Cache-Control"], "private, no-store")
            response.close()
        for error, code in [
            (PermissionDenied(), 403),
            (api.Child.DoesNotExist(), 404),
            (FileNotFoundError(), 404),
        ]:
            with self.assertRaises(api.HttpError) as caught:
                api.invoke(MagicMock(side_effect=error))
            self.assertEqual(caught.exception.status_code, code)


class RuntimeTests(SimpleTestCase):
    def test_internal_and_external_service_selection(self):
        from babybuddy import container_processes as processes
        import signal

        for env, count, has_valkey in [
            (
                {"CELERY_ENABLED": "true", "VALKEY_URL": "", "CELERY_BROKER_URL": ""},
                6,
                True,
            ),
            ({"CELERY_ENABLED": "true", "VALKEY_URL": "redis://external/0"}, 5, False),
        ]:
            children = [MagicMock() for _ in range(count)]
            for child in children:
                child.poll.return_value = None
            handlers = {}
            with (
                patch.dict(processes.os.environ, env),
                patch.object(
                    processes.signal,
                    "signal",
                    side_effect=lambda sig, fn: handlers.update({sig: fn}),
                ),
                patch.object(
                    processes.subprocess, "Popen", side_effect=children
                ) as popen,
                patch.object(processes.threading, "Thread"),
                patch.object(
                    processes.time,
                    "sleep",
                    side_effect=lambda _: handlers[signal.SIGTERM](None, None),
                ),
            ):
                processes.serve()
                commands = [c.args[0] for c in popen.call_args_list]
                self.assertEqual(len(commands), count)
                self.assertEqual(
                    any(c[0] == "/usr/bin/valkey-server" for c in commands), has_valkey
                )
                self.assertTrue(any("celery" in c for c in commands))

    def test_migration_preserves_existing_models(self):
        from importlib import import_module

        migration = import_module("reports.migrations.0001_initial").Migration
        self.assertEqual(len(migration.operations), 1)
        self.assertEqual(migration.operations[0].name, "PDFReport")


class ValidationResponseTests(SimpleTestCase):
    def test_validation_is_visible_to_shared_frontend_client(self):
        with (
            patch.object(
                api.service, "create_report", side_effect=ValidationError("No records")
            ),
            patch.object(
                api.service, "download_report", side_effect=ValidationError("Not ready")
            ),
        ):
            request = NS(user="user")
            response = api.create(
                request, api.ReportInput(child_id=1, days=7, end_date=NOW.date())
            )
            self.assertEqual(response.status_code, 400)
            self.assertIn(b"__all__", response.content)
            self.assertEqual(api.download(request, uuid4()).status_code, 400)


class ExtendedContentTests(SimpleTestCase):
    def test_measurements_and_activity_caveat_in_both_languages(self):
        data = example(90)
        data["records"] += [
            dict(
                kind="Weight",
                day=day,
                hour=0,
                value=None,
                unit="",
                detail="",
                measurement=value,
                measurement_unit="kg",
            )
            for day, value in [(data["start"], 4), (data["end"], 5)]
        ]
        data["records"].append(
            dict(
                kind="Activities and discoveries",
                day=data["end"],
                hour=12,
                value=0.5,
                unit="h",
                detail="Ball play",
            )
        )
        for lang in ("en-us", "pt-br"):
            with translation.override(lang):
                summary = domain.summarize(data)
                html = render.report_html(data, summary)
                self.assertIn("kg", html)
                self.assertIn("Ball play", html)
                self.assertIn("<svg", html)
                self.assertIsNone(summary["sections"][2]["peak"])

    def test_explicit_language_is_snapshotted_and_invalid_language_rejected(self):
        with (
            patch.object(service, "authorize"),
            patch.object(service, "Child"),
            patch.object(service, "PDFReport") as model,
            patch.object(service, "snapshot", return_value=(example(), [])) as snapshot,
            patch.object(service, "append_sleep_window"),
            patch.object(service.timezone, "localdate", return_value=NOW.date()),
        ):
            for language in ("en-us", "pt-br"):
                service.create_report("user", 1, 7, NOW.date(), language)
                self.assertEqual(
                    model.objects.create.call_args.kwargs["language"], language
                )
            with self.assertRaises(ValidationError):
                service.create_report("user", 1, 7, NOW.date(), "invalid")


class LanguageTests(SimpleTestCase):
    def test_all_configured_languages_and_aliases(self):
        from reports.pdf.languages import choices, resolve

        for item in choices():
            self.assertEqual(resolve(item["code"]), item["code"])
        self.assertEqual(resolve("en"), "en-us")
        self.assertEqual(resolve("pt-BR"), "pt-br")
        with self.assertRaises(ValidationError):
            resolve("xx")


class BmiTests(SimpleTestCase):
    def test_estimates_permissions_period_and_projection(self):
        from reports import bmi_estimates as bmi

        user = MagicMock(is_active=True)
        weight = NS(pk=1, date=NOW.date(), measured_time=None, weight=4, unit="kg")
        height = NS(pk=2, date=NOW.date(), height=50, unit="cm")
        with (
            patch.object(bmi, "access_expired", return_value=False),
            patch.object(bmi, "Child"),
            patch.object(bmi, "Weight") as weights,
            patch.object(bmi, "Height") as heights,
        ):
            weights.objects.filter.return_value = [weight]
            heights.objects.filter.return_value = [height]
            self.assertEqual(
                bmi.estimates(user, 1, NOW.date(), NOW.date()),
                [{"at": "2026-11-30", "value": 16}],
            )
            self.assertEqual(
                bmi.estimates(user, 1), [{"at": "2026-11-30", "value": 16}]
            )
            user.has_perms.return_value = False
            with self.assertRaises(PermissionDenied):
                bmi.estimates(user, 1)
        with patch.object(api, "estimates", return_value=[]) as fetch:
            self.assertEqual(api.bmi_estimates(NS(user=user), 1), [])
            fetch.assert_called_once_with(user, 1)

    def test_bmi_snapshot_is_permission_checked_and_labeled(self):
        user = MagicMock(is_active=True)
        user.has_perm.return_value = False
        with (
            patch.object(queries, "care_insights", return_value=[]),
            patch.object(
                queries, "estimates", return_value=[{"at": "2026-11-30", "value": 16}]
            ),
        ):
            data, permissions = queries.snapshot(user, NS(pk=1), 7, NOW.date(), "UTC")
            self.assertEqual(data["records"][0]["kind"], "Estimated BMI")
            self.assertEqual(permissions, ["core.view_weight", "core.view_height"])
            html = render.report_html(data, domain.summarize(data))
            self.assertIn("<h2>BMI</h2>", html)
            self.assertNotIn("Estimated BMI", html)
