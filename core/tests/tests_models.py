# -*- coding: utf-8 -*-
import datetime
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.forms import modelform_factory
from django.test import TestCase
from django.utils import timezone, translation

from core import models


class AppDataTestCase(TestCase):
    def setUp(self):
        call_command("migrate", verbosity=0)
        self.child = models.Child.objects.create(
            first_name="First", last_name="Last", birth_date=timezone.localdate()
        )

    def test_app_data_create(self):
        entry = models.AppData.objects.create(
            child=self.child, app="my-app", key="sleep-plan", value={"naps": 3}
        )
        self.assertEqual(entry, models.AppData.objects.first())
        self.assertEqual(str(entry), "my-app: sleep-plan")
        self.assertEqual(entry.value, {"naps": 3})
        self.assertIsNotNone(entry.created)
        self.assertIsNotNone(entry.updated)

    def test_one_value_per_child_app_and_key(self):
        models.AppData.objects.create(
            child=self.child, app="my-app", key="sleep-plan", value=1
        )
        with self.assertRaises(IntegrityError), transaction.atomic():
            models.AppData.objects.create(
                child=self.child, app="my-app", key="sleep-plan", value=2
            )
        self.assertEqual(models.AppData.objects.get().value, 1)

    def test_a_value_over_the_limit_does_not_validate(self):
        # The limit lives in the model, so the admin area keeps to it as well.
        entry = models.AppData(
            child=self.child,
            app="my-app",
            key="big",
            value="x" * models.AppData.max_value_size,
        )
        with self.assertRaises(ValidationError) as context:
            entry.full_clean()
        self.assertIn("value", context.exception.message_dict)

    def test_an_empty_value_validates(self):
        for value in ({}, [], ""):
            with self.subTest(value=value):
                models.AppData(
                    child=self.child, app="my-app", key="empty", value=value
                ).full_clean()

    def test_null_and_lone_surrogates_do_not_validate(self):
        for value in (None, "\ud800", "\udfff", {"\ud800": "text"}, ["\udfff"]):
            with self.subTest(value=repr(value)):
                entry = models.AppData(
                    child=self.child, app="my-app", key="invalid", value=value
                )
                with self.assertRaises(ValidationError) as context:
                    entry.full_clean()
                self.assertIn("value", context.exception.message_dict)

    def test_admin_form_rejects_blank_null_and_lone_surrogates(self):
        form_class = modelform_factory(models.AppData, fields="__all__")
        for value in ("", "null", '"\\ud800"', '{"key": "\\udfff"}'):
            with self.subTest(value=value):
                form = form_class(
                    data={
                        "child": self.child.pk,
                        "app": "my-app",
                        "key": "invalid",
                        "value": value,
                    }
                )
                self.assertFalse(form.is_valid())
                self.assertIn("value", form.errors)
        self.assertFalse(models.AppData.objects.exists())

    def test_admin_form_accepts_empty_json_values(self):
        form_class = modelform_factory(models.AppData, fields="__all__")
        for index, value in enumerate(("{}", "[]", '""', "false", "0")):
            with self.subTest(value=value):
                form = form_class(
                    data={
                        "child": self.child.pk,
                        "app": "my-app",
                        "key": f"empty-{index}",
                        "value": value,
                    }
                )
                self.assertTrue(form.is_valid(), form.errors)
                form.save()

    def test_deleting_a_child_deletes_its_app_data(self):
        models.AppData.objects.create(
            child=self.child, app="my-app", key="sleep-plan", value=1
        )
        self.child.delete()
        self.assertFalse(models.AppData.objects.exists())


class BMITestCase(TestCase):
    def setUp(self):
        call_command("migrate", verbosity=0)
        self.child = models.Child.objects.create(
            first_name="First", last_name="Last", birth_date=timezone.localdate()
        )
        self.bmi = models.BMI.objects.create(
            child=self.child,
            date=timezone.localdate(),
            bmi=63.2,
        )

    def test_weight_create(self):
        self.assertEqual(self.bmi, models.BMI.objects.first())
        self.assertEqual(str(self.bmi), "BMI")
        self.assertEqual(self.bmi.bmi, 63.2)


class ChildTestCase(TestCase):
    def setUp(self):
        call_command("migrate", verbosity=0)

    def test_child_create(self):
        child = models.Child.objects.create(
            first_name="First", last_name="Last", birth_date=timezone.localdate()
        )
        self.assertEqual(child, models.Child.objects.get(first_name="First"))
        self.assertEqual(child.slug, "first-last")
        self.assertEqual(str(child), "First Last")
        self.assertEqual(child.name(), "First Last")
        self.assertEqual(child.name(reverse=True), "Last, First")

    def test_child_due_date_optional(self):
        # Due date is optional and defaults to None.
        child = models.Child.objects.create(
            first_name="No", last_name="Duedate", birth_date=timezone.localdate()
        )
        self.assertIsNone(child.due_date)

    def test_child_due_date_stored(self):
        birth_date = datetime.date(2025, 6, 1)
        due_date = datetime.date(2025, 6, 24)
        child = models.Child.objects.create(
            first_name="Preterm",
            last_name="Child",
            birth_date=birth_date,
            due_date=due_date,
        )
        child.refresh_from_db()
        self.assertEqual(child.due_date, due_date)

    def test_child_create_without_last_name(self):
        child = models.Child.objects.create(
            first_name="Nolastname", birth_date=timezone.localdate()
        )
        self.assertEqual(child, models.Child.objects.get(first_name="Nolastname"))
        self.assertEqual(child.slug, "nolastname")
        self.assertEqual(str(child), "Nolastname")
        self.assertEqual(child.name(), "Nolastname")
        self.assertEqual(child.name(reverse=True), "Nolastname")

    def test_child_count(self):
        self.assertEqual(models.Child.count(), 0)
        models.Child.objects.create(
            first_name="First 1", last_name="Last 1", birth_date=timezone.localdate()
        )
        self.assertEqual(models.Child.count(), 1)
        child = models.Child.objects.create(
            first_name="First 2", last_name="Last 2", birth_date=timezone.localdate()
        )
        self.assertEqual(models.Child.count(), 2)
        child.delete()
        self.assertEqual(models.Child.count(), 1)

    def test_child_birth_datetime(self):
        birth_date = timezone.localdate()
        models.Child.objects.create(
            first_name="First", last_name="Last", birth_date=birth_date
        )
        self.assertEqual(models.Child.objects.last().birth_datetime(), birth_date)
        birth_time = datetime.datetime.now().time()
        models.Child.objects.create(
            first_name="Second",
            last_name="Last",
            birth_date=birth_date,
            birth_time=birth_time,
        )
        self.assertEqual(
            models.Child.objects.last().birth_datetime(),
            timezone.make_aware(datetime.datetime.combine(birth_date, birth_time)),
        )


class DiaperChangeTestCase(TestCase):
    def setUp(self):
        call_command("migrate", verbosity=0)
        self.child = models.Child.objects.create(
            first_name="First", last_name="Last", birth_date=timezone.localdate()
        )
        self.change = models.DiaperChange.objects.create(
            child=self.child,
            time=timezone.localtime() - timezone.timedelta(days=1),
            wet=1,
            solid=1,
            color="black",
            amount=1.25,
        )

    def test_diaperchange_create(self):
        self.assertEqual(self.change, models.DiaperChange.objects.first())
        self.assertEqual(str(self.change), "Diaper Change")
        self.assertEqual(self.change.child, self.child)
        self.assertTrue(self.change.wet)
        self.assertTrue(self.change.solid)
        self.assertEqual(self.change.color, "black")
        self.assertEqual(self.change.amount, 1.25)

    def test_diaperchange_attributes(self):
        self.assertListEqual(self.change.attributes(), ["Wet", "Solid", "Black"])

    def test_diaperchange_color_choices(self):
        colors = [
            choice[0] for choice in models.DiaperChange._meta.get_field("color").choices
        ]
        # Create a fresh child so the setUp fixture's DiaperChange doesn't
        # interfere with the count.
        child = models.Child.objects.create(
            first_name="Color", last_name="Test", birth_date=timezone.localdate()
        )
        for color in colors:
            models.DiaperChange.objects.create(
                child=child,
                time=timezone.localtime(),
                wet=False,
                solid=False,
                color=color,
            )
        self.assertEqual(
            models.DiaperChange.objects.filter(child=child).count(), len(colors)
        )


class FeedingTestCase(TestCase):
    def setUp(self):
        call_command("migrate", verbosity=0)
        self.child = models.Child.objects.create(
            first_name="First", last_name="Last", birth_date=timezone.localdate()
        )

    def test_feeding_create(self):
        feeding = models.Feeding.objects.create(
            child=self.child,
            start=timezone.localtime() - timezone.timedelta(minutes=30),
            end=timezone.localtime(),
            type="formula",
            method="bottle",
            amount=2,
        )
        self.assertEqual(feeding, models.Feeding.objects.first())
        self.assertEqual(str(feeding), "Feeding")
        self.assertEqual(feeding.duration, feeding.end - feeding.start)

    def test_method_both_breasts(self):
        feeding = models.Feeding.objects.create(
            child=self.child,
            start=timezone.localtime() - timezone.timedelta(minutes=30),
            end=timezone.localtime(),
            type="breast milk",
            method="both breasts",
        )
        self.assertEqual(feeding, models.Feeding.objects.first())
        self.assertEqual(str(feeding), "Feeding")
        self.assertEqual(feeding.method, "both breasts")


class HeadCircumferenceTestCase(TestCase):
    def setUp(self):
        call_command("migrate", verbosity=0)
        self.child = models.Child.objects.create(
            first_name="First", last_name="Last", birth_date=timezone.localdate()
        )
        self.hc = models.HeadCircumference.objects.create(
            child=self.child,
            date=timezone.localdate(),
            head_circumference=13.25,
        )

    def test_weight_create(self):
        self.assertEqual(self.hc, models.HeadCircumference.objects.first())
        self.assertEqual(str(self.hc), "Head Circumference")
        self.assertEqual(self.hc.head_circumference, 13.25)


class HeightTestCase(TestCase):
    def setUp(self):
        call_command("migrate", verbosity=0)
        self.child = models.Child.objects.create(
            first_name="First", last_name="Last", birth_date=timezone.localdate()
        )
        self.height = models.Height.objects.create(
            child=self.child,
            date=timezone.localdate(),
            height=34.5,
        )

    def test_weight_create(self):
        self.assertEqual(self.height, models.Height.objects.first())
        self.assertEqual(str(self.height), "Height")
        self.assertEqual(self.height.height, 34.5)


class NoteTestCase(TestCase):
    def setUp(self):
        call_command("migrate", verbosity=0)
        self.child = models.Child.objects.create(
            first_name="First", last_name="Last", birth_date=timezone.localdate()
        )

    def test_note_create(self):
        note = models.Note.objects.create(
            child=self.child, note="Note", time=timezone.localtime()
        )
        self.assertEqual(note, models.Note.objects.first())
        self.assertEqual(str(note), "Note")


class PumpingTestCase(TestCase):
    def setUp(self):
        call_command("migrate", verbosity=0)
        self.child = models.Child.objects.create(
            first_name="First", last_name="Last", birth_date=timezone.localdate()
        )
        start = timezone.localtime() - timezone.timedelta(days=1)
        end = start + timezone.timedelta(minutes=14)
        self.pumping = models.Pumping.objects.create(
            child=self.child,
            start=start,
            end=end,
            amount=98.6,
        )

    def test_pumping_create(self):
        self.assertEqual(self.pumping, models.Pumping.objects.first())
        self.assertEqual(str(self.pumping), "Pumping")
        self.assertEqual(self.pumping.amount, 98.6)


class SleepTestCase(TestCase):
    def setUp(self):
        call_command("migrate", verbosity=0)
        self.child = models.Child.objects.create(
            first_name="First", last_name="Last", birth_date=timezone.localdate()
        )

    def test_sleep_create(self):
        sleep = models.Sleep.objects.create(
            child=self.child,
            start=timezone.localtime() - timezone.timedelta(minutes=30),
            end=timezone.localtime(),
        )
        self.assertEqual(sleep, models.Sleep.objects.first())
        self.assertEqual(str(sleep), "Sleep")
        self.assertEqual(sleep.duration, sleep.end - sleep.start)

    def test_sleep_nap(self):
        models.Sleep.settings.nap_start_min = datetime.time(0, 0, 0)
        models.Sleep.settings.nap_start_max = datetime.time(23, 59, 59)
        sleep = models.Sleep.objects.create(
            child=self.child,
            start=timezone.now(),
            end=(timezone.now() + timezone.timedelta(hours=2)),
        )
        self.assertTrue(sleep.nap)

    def test_sleep_not_nap(self):
        models.Sleep.settings.nap_start_min = datetime.time(0, 0, 0)
        models.Sleep.settings.nap_start_max = datetime.time(0, 0, 0)
        sleep = models.Sleep.objects.create(
            child=self.child,
            start=timezone.now(),
            end=(timezone.now() + timezone.timedelta(hours=8)),
        )
        self.assertFalse(sleep.nap)

        sleep = models.Sleep.objects.create(
            child=self.child,
            start=timezone.now(),
            end=(timezone.now() + timezone.timedelta(hours=8)),
            nap=True,
        )
        self.assertTrue(sleep.nap)


class TagTestCase(TestCase):
    def setUp(self):
        call_command("migrate", verbosity=0)
        self.child = models.Child.objects.create(
            first_name="First", last_name="Last", birth_date=timezone.localdate()
        )

    def test_create_tag(self):
        tag1 = models.Tag.objects.create(name="Tag 1")
        self.assertEqual(tag1, models.Tag.objects.first())

        tag2 = models.Tag.objects.create(name="Tag 2")
        self.assertEqual(tag2, models.Tag.objects.filter(name="Tag 2").get())

    def test_tag_complementary_color(self):
        light_tag = models.Tag.objects.create(name="Light Tag", color="#ffffff")
        self.assertEqual(light_tag.complementary_color, models.Tag.DARK_COLOR)

        dark_tag = models.Tag.objects.create(name="Dark Tag", color="#000000")
        self.assertEqual(dark_tag.complementary_color, models.Tag.LIGHT_COLOR)

    def test_model_tagging(self):
        temp = models.Temperature.objects.create(
            child=self.child,
            time=timezone.localtime() - timezone.timedelta(days=1),
            temperature=98.6,
        )
        temp.tags.add("Tag 1")
        self.assertEqual(
            temp.tags.all().get(), models.Tag.objects.filter(name="Tag 1").get()
        )


class TemperatureTestCase(TestCase):
    def setUp(self):
        call_command("migrate", verbosity=0)
        self.child = models.Child.objects.create(
            first_name="First", last_name="Last", birth_date=timezone.localdate()
        )
        self.temp = models.Temperature.objects.create(
            child=self.child,
            time=timezone.localtime() - timezone.timedelta(days=1),
            temperature=98.6,
        )

    def test_temperature_create(self):
        self.assertEqual(self.temp, models.Temperature.objects.first())
        self.assertEqual(str(self.temp), "Temperature")
        self.assertEqual(self.temp.temperature, 98.6)


class TimerTestCase(TestCase):
    def setUp(self):
        call_command("migrate", verbosity=0)
        child = models.Child.objects.create(
            first_name="First", last_name="Last", birth_date=timezone.localdate()
        )
        self.user = get_user_model().objects.first()
        self.named = models.Timer.objects.create(
            name="Named", user=self.user, child=child
        )
        self.unnamed = models.Timer.objects.create(user=self.user)

    def test_timer_create(self):
        self.assertEqual(self.named, models.Timer.objects.get(name="Named"))
        self.assertEqual(str(self.named), "Named")
        self.assertEqual(self.unnamed, models.Timer.objects.get(name=None))
        self.assertEqual(str(self.unnamed), "Timer #{}".format(self.unnamed.id))

    def test_timer_title_with_child(self):
        self.assertEqual(self.named.title_with_child, str(self.named))

        models.Child.objects.create(
            first_name="Child", last_name="Two", birth_date=timezone.localdate()
        )
        self.assertEqual(
            self.named.title_with_child,
            "{} ({})".format(str(self.named), str(self.named.child)),
        )

    def test_timer_user_username(self):
        self.assertEqual(self.named.user_username, self.user.get_username())
        self.user.first_name = "User"
        self.user.last_name = "Name"
        self.user.save()
        self.assertEqual(self.named.user_username, self.user.get_full_name())

    def test_timer_restart(self):
        self.named.restart()
        self.assertGreaterEqual(timezone.localtime(), self.named.start)

    def test_timer_duration(self):
        timer = models.Timer.objects.create(user=get_user_model().objects.first())
        timer.start = timezone.localtime() - timezone.timedelta(minutes=30)
        timer.save()
        timer.refresh_from_db()

        self.assertEqual(
            timer.duration().seconds, timezone.timedelta(minutes=30).seconds
        )

    def test_timer_pause_resume(self):
        start = timezone.now() - timezone.timedelta(minutes=30)
        timer = models.Timer.objects.create(user=self.user, start=start)
        minute = timezone.timedelta(minutes=1)

        with patch("core.models.timezone.now", return_value=start + 10 * minute):
            timer.pause()
        with patch("core.models.timezone.now", return_value=start + 12 * minute):
            timer.pause()
            self.assertTrue(timer.is_paused)
            self.assertEqual(timer.end, start + 10 * minute)
            self.assertEqual(timer.duration(), 10 * minute)

        # A copy loaded before the timer was resumed does not count it twice.
        stale = models.Timer.objects.get(pk=timer.pk)
        with patch("core.models.timezone.now", return_value=start + 15 * minute):
            timer.resume()
        with patch("core.models.timezone.now", return_value=start + 20 * minute):
            stale.resume()
            self.assertFalse(stale.is_paused)
            self.assertEqual(stale.paused_duration, 5 * minute)
            self.assertEqual(stale.end, start + 20 * minute)
            self.assertEqual(stale.duration(), 15 * minute)

        stale.pause()
        stale.restart()
        self.assertFalse(stale.is_paused)
        self.assertEqual(stale.paused_duration, timezone.timedelta())

    def test_timer_start_can_not_be_moved_past_pauses(self):
        now = timezone.now()
        timer = models.Timer.objects.create(
            user=self.user,
            start=now - timezone.timedelta(minutes=30),
            paused_duration=timezone.timedelta(minutes=10),
        )
        timer.clean()
        timer.start = now - timezone.timedelta(minutes=5)
        with self.assertRaises(ValidationError):
            timer.clean()


class TummyTimeTestCase(TestCase):
    def setUp(self):
        call_command("migrate", verbosity=0)
        self.child = models.Child.objects.create(
            first_name="First", last_name="Last", birth_date=timezone.localdate()
        )

    def test_tummytime_create(self):
        tummy_time = models.TummyTime.objects.create(
            child=self.child,
            start=timezone.localtime() - timezone.timedelta(minutes=30),
            end=timezone.localtime(),
        )
        self.assertEqual(tummy_time, models.TummyTime.objects.first())
        self.assertEqual(str(tummy_time), "Tummy Time")
        self.assertEqual(tummy_time.duration, tummy_time.end - tummy_time.start)

    def test_tummytime_paused_duration(self):
        end = timezone.localtime()
        tummy_time = models.TummyTime(
            child=self.child,
            start=end - timezone.timedelta(minutes=30),
            end=end,
            paused_duration=timezone.timedelta(minutes=10),
        )
        tummy_time.clean()
        tummy_time.save()
        self.assertEqual(tummy_time.duration, timezone.timedelta(minutes=20))

        for minutes in (-1, 31):
            tummy_time.paused_duration = timezone.timedelta(minutes=minutes)
            with self.assertRaises(ValidationError):
                tummy_time.clean()


class WeightTestCase(TestCase):
    def setUp(self):
        call_command("migrate", verbosity=0)
        self.child = models.Child.objects.create(
            first_name="First", last_name="Last", birth_date=timezone.localdate()
        )
        self.weight = models.Weight.objects.create(
            child=self.child,
            date=timezone.localdate(),
            weight=23,
        )

    def test_weight_create(self):
        self.assertEqual(self.weight, models.Weight.objects.first())
        self.assertEqual(str(self.weight), "Weight")
        self.assertEqual(self.weight.weight, 23)


class MedicationTestCase(TestCase):
    def setUp(self):
        call_command("migrate", verbosity=0)
        self.child = models.Child.objects.create(
            first_name="First", last_name="Last", birth_date=timezone.localdate()
        )
        self.medication = models.Medication.objects.create(
            child=self.child,
            name="Tylenol",
            dosage=5.0,
            dosage_unit="ml",
            time=timezone.localtime() - timezone.timedelta(hours=1),
            next_dose_interval=timezone.timedelta(hours=4),
        )

    def test_medication_create(self):
        self.assertEqual(self.medication, models.Medication.objects.first())
        self.assertEqual(str(self.medication), "Medication")
        self.assertEqual(self.medication.name, "Tylenol")
        self.assertEqual(self.medication.dosage, 5.0)
        self.assertEqual(self.medication.dosage_unit, "ml")

    def test_medication_with_interval(self):
        self.assertEqual(
            self.medication.next_dose_interval, timezone.timedelta(hours=4)
        )

    def test_medication_without_dosage(self):
        # Dosage is optional
        medication = models.Medication.objects.create(
            child=self.child,
            name="Vitamin D",
            time=timezone.localtime(),
        )
        self.assertIsNone(medication.dosage)
        self.assertEqual(medication.dosage_unit, "")

    def test_medication_with_tags(self):
        self.medication.tags.add("fever", "morning")
        self.assertEqual(self.medication.tags.count(), 2)
        self.assertTrue(self.medication.tags.filter(name="fever").exists())

    def test_medication_field_labels_translated(self):
        # Fails if locale/fr/LC_MESSAGES/django.mo is not recompiled.
        labels = {"time": "Time Taken", "dosage_unit": "Dosage Unit"}
        with translation.override("fr"):
            for field, english in labels.items():
                label = models.Medication._meta.get_field(field).verbose_name
                self.assertNotEqual(str(label), english)

    def test_medication_validation_future_time(self):
        from django.core.exceptions import ValidationError

        future_time = timezone.localtime() + timezone.timedelta(hours=1)
        medication = models.Medication(
            child=self.child,
            name="Future Medication",
            dosage=5.0,
            dosage_unit="ml",
            time=future_time,
        )
        with self.assertRaises(ValidationError):
            medication.full_clean()
