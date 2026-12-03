"""Canonical storage, display preferences and conversion-tool unit boundaries."""

import argparse
import io
from contextlib import nullcontext
from datetime import datetime, date, time, timezone as utc
from types import SimpleNamespace as Record
from unittest.mock import Mock, MagicMock, patch, mock_open
from django import forms as django_forms
from django.test import SimpleTestCase
from django.core.management.base import CommandError
from django.utils import translation, timezone
from core import forms, models
from core.measurement_units import convert
from core.measurement_forms import MeasurementFields, preferred_unit
from core.measurement_presentation import display_value
from core.templatetags.measurement_units import measurement
from core import measurement_conversion as conversion
from babybuddy.management.commands import convert_measurement_units as command
from babybuddy.forms import UserSettingsForm
from babybuddy.models import Settings
from api.measurement_serializers import CanonicalMeasurementSerializer
from rest_framework.exceptions import ValidationError
from reports import insights, services, graphs


class FakeFormBase(django_forms.Form):
    weight = django_forms.FloatField(required=False)
    temperature = django_forms.FloatField(required=False)
    unit = django_forms.ChoiceField(required=False)

    def __init__(self, *args, user=None, instance=None, **kwargs):
        self.user = user
        self.instance = instance or Record(pk=None)
        super().__init__(*args, **kwargs)


class WeightFormUnit(MeasurementFields, FakeFormBase):
    quantity = "weight"
    measurement_field = "weight"


class TemperatureFormUnit(MeasurementFields, FakeFormBase):
    quantity = "temperature"
    measurement_field = "temperature"


class SerializerBoundary:
    def validate(self, attrs):
        return attrs

    def to_representation(self, instance):
        return {"temperature": instance.temperature, "id": 1}


class TemperatureSerializerUnit(CanonicalMeasurementSerializer, SerializerBoundary):
    measurement_field = "temperature"
    quantity = "temperature"


class MeasurementUnitsUnitTests(SimpleTestCase):
    def test_conversion_is_reversible_and_rejects_nonfinite_and_unknown_units(self):
        for value, source, target, quantity, expected in [
            (37, "C", "K", "temperature", 310.15),
            (98.6, "F", "K", "temperature", 310.15),
            (310.15, "K", "C", "temperature", 37),
            (310.15, "K", "F", "temperature", 98.6),
            (1000, "g", "kg", "weight", 1),
            (1, "lb", "kg", "weight", 0.45359237),
            (10, "in", "cm", "length", 25.4),
            (25.4, "cm", "in", "length", 10),
        ]:
            self.assertAlmostEqual(convert(value, source, target, quantity), expected)
            self.assertAlmostEqual(convert(expected, target, source, quantity), value)
        with self.assertRaises(ValueError):
            convert(float("inf"), "C", "K", "temperature")
        with self.assertRaises(KeyError):
            convert(37, "bad", "K", "temperature")

    def test_preferences_and_edit_conversion_do_not_mutate_stored_value(self):
        user = Record(settings=Record(weight_unit="g", temperature_unit="F"))
        instance = Record(pk=1, weight=4, unit="kg")
        form = WeightFormUnit(user=user, instance=instance)
        self.assertEqual(form.initial["weight"], 4000)
        self.assertEqual(form.initial["unit"], "g")
        self.assertEqual(instance.weight, 4)
        self.assertEqual(preferred_unit(None, "temperature"), "C")
        self.assertEqual(
            preferred_unit(Record(settings=Record(weight_unit="bad")), "weight"), "kg"
        )
        self.assertEqual(
            WeightFormUnit(instance=Record(pk=1, weight=4, unit="")).initial["weight"],
            4,
        )
        self.assertEqual(
            TemperatureFormUnit(
                user=user, instance=Record(pk=1, temperature=310.15, unit="K")
            ).initial["temperature"],
            98.6,
        )

    def test_form_writes_canonical_value_and_marker_with_legacy_input_compatibility(
        self,
    ):
        for form_type, field, value, unit, expected, marker in [
            (WeightFormUnit, "weight", 4000, "g", 4, "kg"),
            (WeightFormUnit, "weight", 4, "kg", 4, "kg"),
            (TemperatureFormUnit, "temperature", 98.6, "F", 310.15, "K"),
            (TemperatureFormUnit, "temperature", 37, "C", 310.15, "K"),
            (TemperatureFormUnit, "temperature", 310.15, "K", 310.15, "K"),
        ]:
            form = form_type(data={field: str(value), "unit": unit})
            self.assertTrue(form.is_valid(), form.errors)
            self.assertEqual(form.cleaned_data[field], expected)
            self.assertEqual(form.instance.unit, marker)
        form = TemperatureFormUnit(data={"temperature": "37"})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["temperature"], 310.15)
        self.assertTrue(WeightFormUnit(data={}).is_valid())
        for data in [
            {"weight": "0", "unit": "kg"},
            {"weight": "-2", "unit": "kg"},
            {"weight": "x", "unit": "kg"},
            {"weight": "4", "unit": "bad"},
            {"weight": "4", "unit": ""},
        ]:
            self.assertFalse(WeightFormUnit(data=data).is_valid())
        self.assertFalse(
            TemperatureFormUnit(data={"temperature": "-1", "unit": "K"}).is_valid()
        )

    def test_model_forms_project_input_choices_and_time(self):
        with patch.object(
            forms, "set_initial_values", side_effect=lambda kwargs, form_type: kwargs
        ):
            for form_type, units in [
                (forms.WeightForm, ["kg", "g", "lb"]),
                (forms.HeightForm, ["cm", "in"]),
                (forms.HeadCircumferenceForm, ["cm", "in"]),
                (forms.TemperatureForm, ["C", "F", "K"]),
            ]:
                form = form_type(user=None)
                self.assertEqual([key for key, _ in form.fields["unit"].choices], units)
                self.assertTrue(form.fields["unit"].required)
            field = forms.WeightForm(user=None).fields["measured_time"]
            self.assertEqual(field.clean("08:15"), time(8, 15))
            self.assertIsNone(field.clean(""))

    def test_display_uses_preferences_and_keeps_unknown_legacy_units_explicit(self):
        with translation.override("en"):
            self.assertEqual(
                display_value(
                    Record(weight=4, unit="kg"),
                    "weight",
                    Record(settings=Record(weight_unit="g")),
                ),
                "4000.0 g",
            )
            self.assertEqual(
                display_value(Record(temperature=310.15, unit="K"), "temperature"),
                "37.0 °C",
            )
            self.assertIn(
                "Unit not specified",
                display_value(Record(height=50, unit=""), "height"),
            )
            self.assertEqual(
                measurement(
                    Record(model_name="height", height=25.4, unit="cm"),
                    Record(settings=Record(length_unit="in")),
                ),
                "10.0 in",
            )

    def test_legacy_serializer_preserves_celsius_response_and_canonical_database_input(
        self,
    ):
        serializer = TemperatureSerializerUnit()
        data = serializer.validate({"temperature": 37})
        self.assertEqual(data, {"temperature": 310.15, "unit": "K"})
        self.assertEqual(
            serializer.to_representation(Record(temperature=310.15, unit="K")),
            {"id": 1, "temperature": 37},
        )
        self.assertEqual(
            serializer.to_representation(Record(temperature=37, unit="")),
            {"id": 1, "temperature": 37},
        )
        self.assertEqual(
            serializer.validate({"notes": "unchanged"}), {"notes": "unchanged"}
        )
        for value in [-300, float("nan")]:
            with self.assertRaises(ValidationError):
                serializer.validate({"temperature": value})
        serializer.quantity = "weight"
        serializer.measurement_field = "weight"
        with self.assertRaises(ValidationError):
            serializer.validate({"weight": 0})

    def test_conversion_plan_is_idempotent_and_honors_existing_scale(self):
        records = [
            {"id": 1, "temperature": 37, "unit": ""},
            {"id": 2, "temperature": 310.15, "unit": "K"},
        ]
        self.assertEqual(
            conversion.conversion_plan(records, "temperature", "temperature", "C"),
            [{"id": 1, "temperature": 310.15, "unit": "K"}],
        )
        self.assertEqual(
            conversion.conversion_plan(
                [{"id": 1, "weight": 4000, "unit": "g"}], "weight", "weight", "kg"
            ),
            [{"id": 1, "weight": 4, "unit": "kg"}],
        )
        for field, quantity, value, source in [
            ("weight", "weight", 0, "kg"),
            ("temperature", "temperature", -300, "C"),
        ]:
            with self.assertRaises(ValueError):
                conversion.conversion_plan(
                    [{"id": 1, field: value, "unit": ""}], field, quantity, source
                )

    def test_conversion_database_previews_without_writes_and_backs_up_before_transactional_changes(
        self,
    ):
        registry = Mock()
        queries = {}
        for name, field, quantity in conversion.RESOURCES:
            model = Mock()
            query = Mock()
            query.order_by.return_value = query
            query.select_for_update.return_value = query
            query.values.return_value = [
                {"id": 1, field: 37 if quantity == "temperature" else 10, "unit": ""}
            ]
            model.objects.using.return_value = query
            queries[name] = query
            registry.get_model.side_effect = lambda app, name: registry.models[name]
            if not hasattr(registry, "models") or not isinstance(registry.models, dict):
                registry.models = {}
            registry.models[name] = model
        with (
            patch.object(
                conversion.transaction,
                "atomic",
                side_effect=lambda **kwargs: nullcontext(),
            ) as atomic,
            patch.object(conversion, "write_backup") as backup,
            patch.object(
                conversion,
                "audited_update",
                side_effect=lambda query, **values: query.update(**values),
            ),
        ):
            counts = conversion.convert_database(registry)
            self.assertEqual(counts, dict.fromkeys(queries, 1))
            backup.assert_not_called()
            for query in queries.values():
                query.filter.assert_not_called()
                query.select_for_update.assert_not_called()
            conversion.convert_database(registry, apply=True, backup="/backup.json")
            backup.assert_called_once()
            for query in queries.values():
                query.select_for_update.assert_called_once()
                query.filter.assert_called_once_with(pk=1)
            queries["Temperature"].filter.return_value.update.assert_called_once_with(
                temperature=310.15, unit="K"
            )
            atomic.assert_called_with(using="default")
            for query in queries.values():
                query.values.return_value = []
            backup.reset_mock()
            conversion.convert_database(registry, apply=True, backup="/another.json")
            backup.assert_not_called()
        with self.assertRaises(ValueError):
            conversion.convert_database(registry, apply=True)

    def test_backup_failure_prevents_writes_and_uses_private_exclusive_creation(self):
        stream = io.StringIO()
        with (
            patch.object(conversion.os, "open", return_value=9) as opened,
            patch.object(conversion.os, "fdopen", return_value=stream),
            patch.object(conversion.json, "dump") as dump,
        ):
            conversion.write_backup("/backup.json", {"format": 1})
            self.assertEqual(opened.call_args.args[2], 0o600)
            self.assertTrue(opened.call_args.args[1] & conversion.os.O_EXCL)
            dump.assert_called_once()
        registry = Mock()
        query = (
            registry.get_model.return_value.objects.using.return_value.order_by.return_value
        )
        query.select_for_update.return_value = query
        query.values.side_effect = [
            [{"id": 1, field: 1, "unit": ""}] for _, field, _ in conversion.RESOURCES
        ]
        with (
            patch.object(conversion.transaction, "atomic", return_value=nullcontext()),
            patch.object(conversion, "write_backup", side_effect=OSError),
            self.assertRaises(OSError),
        ):
            conversion.convert_database(registry, apply=True, backup="/exists.json")
        query.filter.assert_not_called()

    def test_management_command_defaults_preview_and_reports_errors(self):
        instance = command.Command(stdout=io.StringIO())
        parser = argparse.ArgumentParser()
        instance.add_arguments(parser)
        options = vars(parser.parse_args([]))
        with patch.object(
            command, "convert_database", return_value={"Weight": 2}
        ) as convert_db:
            instance.handle(**options)
            self.assertIn("Preview only", instance.stdout.getvalue())
            self.assertFalse(convert_db.call_args.kwargs["apply"])
            options.update(apply=True, backup="/backup.json")
            instance.handle(**options)
            self.assertIn("Applied", instance.stdout.getvalue())
        with (
            patch.object(
                command, "convert_database", side_effect=ValueError("invalid")
            ),
            self.assertRaises(CommandError),
        ):
            instance.handle(**options)

    def test_settings_form_preserves_preferences_when_older_clients_omit_them(self):
        instance = Settings(length_unit="in", weight_unit="lb", temperature_unit="F")
        form = UserSettingsForm(instance=instance)
        form.cleaned_data = {}
        self.assertEqual(
            {k: v for k, v in form.clean().items() if k.endswith("_unit")},
            {
                "length_unit": "in",
                "weight_unit": "lb",
                "temperature_unit": "F",
                "feeding_volume_unit": "ml",
                "feeding_weight_unit": "g",
            },
        )
        form.cleaned_data = {
            "length_unit": "cm",
            "weight_unit": "kg",
            "temperature_unit": "C",
        }
        self.assertEqual(form.clean()["temperature_unit"], "C")

    def test_temperature_report_converts_known_values_and_lists_unknowns(self):
        records = [
            Record(
                pk=1,
                time=datetime(2026, 1, 1, 12, tzinfo=utc.utc),
                temperature=310.15,
                unit="K",
            ),
            Record(
                pk=2,
                time=datetime(2026, 1, 1, 13, tzinfo=utc.utc),
                temperature=37,
                unit="",
            ),
        ]
        with timezone.override("America/Sao_Paulo"):
            result = insights.temperature(records, "F")
        self.assertEqual(result["data"][0]["y"], [98.6])
        self.assertEqual(result["data"][0]["x"], ["2026-01-01T09:00:00"])
        self.assertEqual(len(result["unconverted"]), 1)
        self.assertEqual(insights.temperature([])["data"], [])
        user = Mock(is_active=True)
        user.settings.temperature_unit = "F"
        with (
            patch.object(services, "access_expired", return_value=False),
            patch.object(models.Child.objects, "get"),
            patch.object(models.Temperature.objects, "filter", return_value=records),
        ):
            self.assertEqual(
                services.report_data(user, 1, "temperature")["data"][0]["y"], [98.6]
            )

    def test_import_normalizes_explicit_units_and_does_not_reuse_a_previous_scale(self):
        from core.measurement_import import MeasurementImportResource

        class Boundary:
            def before_import_row(self, row, **kwargs):
                return row

        class Importer(MeasurementImportResource, Boundary):
            quantity = "temperature"
            measurement_field = "temperature"

        importer = Importer()
        self.assertEqual(
            importer.before_import_row({"temperature": "98.6", "unit": "F"}),
            {"temperature": 310.15, "unit": "K"},
        )
        self.assertEqual(
            importer.before_import_row({"temperature": "37"}),
            {"temperature": "37", "unit": ""},
        )
        self.assertEqual(
            importer.before_import_row({"notes": "only"}), {"notes": "only"}
        )
        with self.assertRaises(ValueError):
            importer.before_import_row({"temperature": "-1", "unit": "K"})
        importer.quantity = "weight"
        importer.measurement_field = "weight"
        with self.assertRaises(ValueError):
            importer.before_import_row({"weight": "0", "unit": "kg"})

    def test_classic_timeline_and_import_resources_use_the_same_conversions(self):
        from core import timeline, admin

        entry = Record(
            pk=1,
            id=1,
            temperature=310.15,
            unit="K",
            notes="",
            time=datetime(2026, 1, 1, tzinfo=utc.utc),
            child=Record(first_name="Test"),
            model_name="temperature",
            tags=Record(all=lambda: []),
        )
        with (
            patch.object(timeline.Temperature.objects, "filter") as query,
            patch.object(timeline, "reverse", return_value="/temperature/1/"),
            translation.override("en"),
        ):
            query.return_value.order_by.return_value = [entry]
            events = []
            timeline._add_temperature_measurements(entry.time, entry.time, events, None)
            self.assertIn("37.0 °C", events[0]["details"][0])
        for resource, field, unit, value, expected in [
            (admin.WeightImportExportResource, "weight", "g", 4000, 4),
            (admin.HeightImportExportResource, "height", "in", 10, 25.4),
            (
                admin.HeadCircumferenceImportExportResource,
                "head_circumference",
                "in",
                10,
                25.4,
            ),
            (admin.TemperatureImportExportResource, "temperature", "F", 98.6, 310.15),
        ]:
            row = {field: value, "unit": unit}
            resource().before_import_row(row)
            self.assertEqual(row[field], expected)

    def test_classic_temperature_graph_omits_unclassified_values(self):
        from api_v2.tests.test_report_figures_unit import Query

        figure = graphs.temperature_change(
            Query(
                [
                    Record(
                        time=datetime(2026, 1, 1, tzinfo=utc.utc),
                        temperature=37,
                        unit="",
                    )
                ]
            ),
            as_figure=True,
        )
        self.assertEqual(list(figure.data[0].y), [])
