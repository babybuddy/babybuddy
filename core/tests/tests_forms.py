# -*- coding: utf-8 -*-
import datetime
import html.parser
import inspect
import io
import tempfile
import zoneinfo
from unittest import mock

from django.contrib.auth import get_user_model
from django import forms
from django.core.exceptions import ValidationError
from django.core import signing
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.test import Client as HttpClient
from django.utils import timezone
from django.utils.formats import get_format, reset_format_cache
from django.utils.html import conditional_escape
from faker import Faker
from PIL import Image

from babybuddy.widgets import DateTimeInput
from core import forms as core_forms
from core import models
from core.fields import HINT_SALT, LocalDateTimeField, decode_hint, encode_hint


class FormsTestCaseBase(TestCase):
    c = None
    child = None
    user = None

    @classmethod
    def setUpClass(cls):
        super(FormsTestCaseBase, cls).setUpClass()
        fake = Faker()
        call_command("migrate", verbosity=0)

        cls.c = HttpClient()

        fake_user = fake.simple_profile()
        credentials = {"username": fake_user["username"], "password": fake.password()}
        cls.user = get_user_model().objects.create_user(
            is_superuser=True, **credentials
        )
        cls.c.login(**credentials)

        cls.child = models.Child.objects.create(
            first_name="Child", last_name="One", birth_date=timezone.localdate()
        )

    @staticmethod
    def localdate_string(datetime=None):
        """Converts an object to a local date string for form input."""
        reset_format_cache()
        date_format = get_format("DATE_INPUT_FORMATS")[0]
        return timezone.localdate(datetime).strftime(date_format)

    @staticmethod
    def localtime_string(datetime=None):
        """Converts an object to a local time string for form input."""
        reset_format_cache()
        datetime_format = get_format("DATETIME_INPUT_FORMATS")[0]
        return timezone.localtime(datetime).strftime(datetime_format)

    @staticmethod
    def image_upload(name="test.png", image_format="PNG"):
        file = io.BytesIO()
        Image.new("RGB", (10, 10), "blue").save(file, format=image_format)
        return SimpleUploadedFile(name, file.getvalue(), content_type="image/png")

    @staticmethod
    def invalid_image_upload(name="test.txt"):
        return SimpleUploadedFile(name, b"not an image", content_type="text/plain")


class InitialValuesTestCase(FormsTestCaseBase):
    @classmethod
    def setUpClass(cls):
        super(InitialValuesTestCase, cls).setUpClass()
        cls.timer = models.Timer.objects.create(
            user=cls.user, start=timezone.localtime() - timezone.timedelta(minutes=30)
        )

    def test_child_with_one_child(self):
        page = self.c.get("/sleep/add/")
        self.assertEqual(page.context["form"].initial["child"], self.child)

    def test_child_with_parameter(self):
        child_two = models.Child.objects.create(
            first_name="Child", last_name="Two", birth_date=timezone.localdate()
        )

        page = self.c.get("/sleep/add/")
        self.assertTrue("child" not in page.context["form"].initial)

        page = self.c.get("/sleep/add/?child={}".format(self.child.slug))
        self.assertEqual(page.context["form"].initial["child"], self.child)

        page = self.c.get("/sleep/add/?child={}".format(child_two.slug))
        self.assertEqual(page.context["form"].initial["child"], child_two)

    def test_feeding_type(self):
        child_two = models.Child.objects.create(
            first_name="Child", last_name="Two", birth_date=timezone.localdate()
        )
        child_three = models.Child.objects.create(
            first_name="Child", last_name="Three", birth_date=timezone.localdate()
        )
        start_time = timezone.localtime() - timezone.timedelta(hours=4)
        end_time = timezone.localtime() - timezone.timedelta(hours=3, minutes=30)
        f_one = models.Feeding.objects.create(
            child=self.child,
            start=start_time,
            end=end_time,
            type="breast milk",
            method="left breast",
        )
        f_two = models.Feeding.objects.create(
            child=child_two,
            start=start_time,
            end=end_time,
            type="formula",
            method="bottle",
        )
        f_three = models.Feeding.objects.create(
            child=child_three,
            start=start_time,
            end=end_time,
            type="fortified breast milk",
            method="bottle",
        )

        page = self.c.get("/feedings/add/")
        self.assertTrue("type" not in page.context["form"].initial)

        page = self.c.get("/feedings/add/?child={}".format(self.child.slug))
        self.assertEqual(page.context["form"].initial["type"], f_one.type)
        self.assertFalse("method" in page.context["form"].initial)

        page = self.c.get("/feedings/add/?child={}".format(child_two.slug))
        self.assertEqual(page.context["form"].initial["type"], f_two.type)
        self.assertEqual(page.context["form"].initial["method"], f_two.method)

        page = self.c.get("/feedings/add/?child={}".format(child_three.slug))
        self.assertEqual(page.context["form"].initial["type"], f_three.type)
        self.assertEqual(page.context["form"].initial["method"], f_three.method)

    def test_start_end_set_from_timer(self):
        page = self.c.get("/sleep/add/?timer={}".format(self.timer.id))
        self.assertTrue("start" in page.context["form"].initial)
        self.assertTrue("end" in page.context["form"].initial)

    def test_start_end_not_set_from_invalid_timer(self):
        page = self.c.get("/sleep/add/?timer={}".format(42))
        self.assertTrue("start" not in page.context["form"].initial)
        self.assertTrue("end" not in page.context["form"].initial)

    def test_timer_name_set_from_timer(self):
        timer = models.Timer.objects.create(
            user=self.user,
            name="Timer Test",
            start=timezone.localtime() - timezone.timedelta(minutes=30),
        )

        page = self.c.get("/sleep/add/?timer={}".format(timer.id))
        self.assertEqual(page.context["form"].initial["timer"], "Timer Test")
        self.assertEqual(page.context["form"].fields["timer"].label, "Timer")
        self.assertContains(page, 'id="id_timer"')
        self.assertContains(page, 'value="Timer Test"')

    def test_timer_name_placed_after_child(self):
        timer = models.Timer.objects.create(
            user=self.user,
            name="Timer Test",
            start=timezone.localtime() - timezone.timedelta(minutes=30),
        )

        page = self.c.get("/sleep/add/?timer={}".format(timer.id))
        field_names = list(page.context["form"].fields)
        self.assertEqual(field_names.index("timer"), field_names.index("child") + 1)

    def test_timer_name_not_set_without_timer(self):
        page = self.c.get("/sleep/add/")
        self.assertNotIn("timer", page.context["form"].fields)

    def test_timer_name_not_set_from_invalid_timer(self):
        page = self.c.get("/sleep/add/?timer={}".format(42))
        self.assertNotIn("timer", page.context["form"].fields)

    def test_timer_name_not_set_from_non_numeric_timer(self):
        page = self.c.get("/sleep/add/?timer=not-a-number")
        self.assertEqual(page.status_code, 200)
        self.assertNotIn("timer", page.context["form"].fields)


class BMIFormsTestCase(FormsTestCaseBase):
    @classmethod
    def setUpClass(cls):
        super(BMIFormsTestCase, cls).setUpClass()
        cls.bmi = models.BMI.objects.create(
            child=cls.child,
            bmi=30,
            date=timezone.localdate() - timezone.timedelta(days=2),
        )

    def test_add(self):
        params = {
            "child": self.child.id,
            "bmi": 35,
            "date": self.localdate_string(),
        }

        page = self.c.post("/bmi/add/", params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Bmi entry for {} added".format(str(self.child)))

    def test_edit(self):
        params = {
            "child": self.bmi.child.id,
            "bmi": self.bmi.bmi + 1,
            "date": self.bmi.date,
        }
        page = self.c.post("/bmi/{}/".format(self.bmi.id), params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.bmi.refresh_from_db()
        self.assertEqual(self.bmi.bmi, params["bmi"])
        self.assertContains(
            page, "Bmi entry for {} updated".format(str(self.bmi.child))
        )

    def test_delete(self):
        page = self.c.post("/bmi/{}/delete/".format(self.bmi.id), follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Bmi entry deleted")


class ChildFormsTestCase(FormsTestCaseBase):
    @classmethod
    def setUpClass(cls):
        super(ChildFormsTestCase, cls).setUpClass()
        cls.child = models.Child.objects.first()

    def test_add(self):
        params = {
            "first_name": "Child",
            "last_name": "Two",
            "birth_date": timezone.localdate(),
        }
        page = self.c.post("/children/add/", params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Child entry added")

    def test_add_with_picture(self):
        params = {
            "first_name": "Child",
            "last_name": "Two",
            "birth_date": timezone.localdate(),
            "picture": self.image_upload(),
        }
        with tempfile.TemporaryDirectory() as media_root, override_settings(
            MEDIA_ROOT=media_root
        ):
            page = self.c.post("/children/add/", params, follow=True)
            self.assertEqual(page.status_code, 200)
            child = models.Child.objects.get(first_name="Child", last_name="Two")
            self.assertTrue(child.picture.name.startswith("child/picture/"))
            self.assertContains(page, "Child entry added")

    def test_add_rejects_invalid_picture(self):
        params = {
            "first_name": "Child",
            "last_name": "Two",
            "birth_date": timezone.localdate(),
            "picture": self.invalid_image_upload(),
        }
        with tempfile.TemporaryDirectory() as media_root, override_settings(
            MEDIA_ROOT=media_root
        ):
            page = self.c.post("/children/add/", params)
            self.assertEqual(page.status_code, 200)
            self.assertIn(
                "Upload a valid image",
                page.context["form"].errors["picture"][0],
            )

    def test_edit(self):
        params = {
            "first_name": "Name",
            "last_name": "Changed",
            "birth_date": self.child.birth_date,
        }
        page = self.c.post(
            "/children/{}/edit/".format(self.child.slug), params, follow=True
        )
        self.assertEqual(page.status_code, 200)
        self.child.refresh_from_db()
        self.assertEqual(self.child.last_name, params["last_name"])
        self.assertContains(page, "Child entry updated")

    def test_delete(self):
        params = {"confirm_name": "Incorrect"}
        page = self.c.post(
            "/children/{}/delete/".format(self.child.slug), params, follow=True
        )
        self.assertEqual(page.status_code, 200)
        self.assertFormError(
            page.context["form"], "confirm_name", "Name does not match child name."
        )

        params["confirm_name"] = str(self.child)
        page = self.c.post(
            "/children/{}/delete/".format(self.child.slug), params, follow=True
        )
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Child entry deleted")


class DiaperChangeFormsTestCase(FormsTestCaseBase):
    @classmethod
    def setUpClass(cls):
        super(DiaperChangeFormsTestCase, cls).setUpClass()
        cls.change = models.DiaperChange.objects.create(
            child=cls.child,
            time=timezone.localtime(),
            wet=True,
            solid=True,
            color="black",
            amount=0.45,
        )

    def test_add(self):
        child = models.Child.objects.first()
        params = {
            "child": child.id,
            "time": self.localtime_string(),
            "color": "black",
            "amount": 0.45,
        }
        page = self.c.post("/changes/add/", params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Diaper Change entry for {} added".format(str(child)))

    def test_edit(self):
        params = {
            "child": self.change.child.id,
            "time": self.localtime_string(),
            "wet": self.change.wet,
            "solid": self.change.solid,
            "color": self.change.color,
            "amount": 1.23,
        }
        page = self.c.post("/changes/{}/".format(self.change.id), params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.change.refresh_from_db()
        self.assertEqual(self.change.amount, params["amount"])
        self.assertContains(
            page, "Diaper Change entry for {} updated".format(str(self.change.child))
        )

    def test_delete(self):
        page = self.c.post("/changes/{}/delete/".format(self.change.id), follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Diaper Change entry deleted")


class FeedingFormsTestCase(FormsTestCaseBase):
    @classmethod
    def setUpClass(cls):
        super(FeedingFormsTestCase, cls).setUpClass()
        cls.feeding = models.Feeding.objects.create(
            child=cls.child,
            start=timezone.localtime() - timezone.timedelta(hours=2),
            end=timezone.localtime() - timezone.timedelta(hours=1, minutes=30),
            type="breast milk",
            method="left breast",
            amount=2.5,
        )

    def test_add(self):
        end = timezone.localtime()
        start = end - timezone.timedelta(minutes=30)
        params = {
            "child": self.child.id,
            "start": self.localtime_string(start),
            "end": self.localtime_string(end),
            "type": "formula",
            "method": "bottle",
            "amount": 0,
        }
        page = self.c.post("/feedings/add/", params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Feeding entry for {} added".format(str(self.child)))

    def test_edit(self):
        end = timezone.localtime()
        start = end - timezone.timedelta(minutes=30)
        params = {
            "child": self.feeding.child.id,
            "start": self.localtime_string(start),
            "end": self.localtime_string(end),
            "type": self.feeding.type,
            "method": self.feeding.method,
            "amount": 100,
        }
        page = self.c.post("/feedings/{}/".format(self.feeding.id), params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.feeding.refresh_from_db()
        self.assertEqual(self.feeding.amount, params["amount"])
        self.assertContains(
            page, "Feeding entry for {} updated".format(str(self.feeding.child))
        )

    def test_delete(self):
        page = self.c.post("/feedings/{}/delete/".format(self.feeding.id), follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Feeding entry deleted")

    def test_bottle_feeding_no_overlap_with_past_entry(self):
        """Bottle feeding logged late should not overlap with later feedings."""
        # Create an existing feeding 30 minutes ago
        existing = models.Feeding.objects.create(
            child=self.child,
            start=timezone.localtime() - timezone.timedelta(minutes=30),
            end=timezone.localtime() - timezone.timedelta(minutes=15),
            type="breast milk",
            method="left breast",
        )
        # Add a bottle feeding from 60 minutes ago (before the existing one).
        # Without the fix, end would default to "now" and overlap.
        start = timezone.localtime() - timezone.timedelta(minutes=60)
        params = {
            "child": self.child.id,
            "start": self.localtime_string(start),
            "type": "formula",
            "amount": 4,
        }
        page = self.c.post("/feedings/bottle/add/", params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Feeding entry for {} added".format(str(self.child)))
        self.assertNotContains(page, "intersects the specified time period")


class HeadCircumferenceFormsTestCase(FormsTestCaseBase):
    @classmethod
    def setUpClass(cls):
        super(HeadCircumferenceFormsTestCase, cls).setUpClass()
        cls.head_circumference = models.HeadCircumference.objects.create(
            child=cls.child,
            head_circumference=15,
            date=timezone.localdate() - timezone.timedelta(days=2),
        )

    def test_add(self):
        params = {
            "child": self.child.id,
            "head_circumference": 20,
            "date": self.localdate_string(),
        }

        page = self.c.post("/head-circumference/add/", params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(
            page, "Head Circumference entry for {} added".format(str(self.child))
        )

    def test_edit(self):
        params = {
            "child": self.head_circumference.child.id,
            "head_circumference": self.head_circumference.head_circumference + 1,
            "date": self.head_circumference.date,
        }
        page = self.c.post(
            "/head-circumference/{}/".format(self.head_circumference.id),
            params,
            follow=True,
        )
        self.assertEqual(page.status_code, 200)
        self.head_circumference.refresh_from_db()
        self.assertEqual(
            self.head_circumference.head_circumference, params["head_circumference"]
        )
        self.assertContains(
            page,
            "Head Circumference entry for {} updated".format(
                str(self.head_circumference.child)
            ),
        )

    def test_delete(self):
        page = self.c.post(
            "/head-circumference/{}/delete/".format(self.head_circumference.id),
            follow=True,
        )
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Head Circumference entry deleted")


class HeightFormsTestCase(FormsTestCaseBase):
    @classmethod
    def setUpClass(cls):
        super(HeightFormsTestCase, cls).setUpClass()
        cls.height = models.Height.objects.create(
            child=cls.child,
            height=12.5,
            date=timezone.localdate() - timezone.timedelta(days=2),
        )

    def test_add(self):
        params = {
            "child": self.child.id,
            "height": 13.5,
            "date": self.localdate_string(),
        }

        page = self.c.post("/height/add/", params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Height entry for {} added".format(str(self.child)))

    def test_edit(self):
        params = {
            "child": self.height.child.id,
            "height": self.height.height + 1,
            "date": self.height.date,
        }
        page = self.c.post("/height/{}/".format(self.height.id), params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.height.refresh_from_db()
        self.assertEqual(self.height.height, params["height"])
        self.assertContains(
            page, "Height entry for {} updated".format(str(self.height.child))
        )

    def test_delete(self):
        page = self.c.post("/height/{}/delete/".format(self.height.id), follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Height entry deleted")


class NoteFormsTestCase(FormsTestCaseBase):
    @classmethod
    def setUpClass(cls):
        super(NoteFormsTestCase, cls).setUpClass()
        cls.note = models.Note.objects.create(
            child=cls.child,
            note="Test note!",
            time=timezone.localtime() - timezone.timedelta(days=2),
        )

    def test_add(self):
        params = {
            "child": self.child.id,
            "note": "New note",
            "time": self.localtime_string(),
        }

        page = self.c.post("/notes/add/", params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Note entry for {} added".format(str(self.child)))

    def test_add_with_image(self):
        params = {
            "child": self.child.id,
            "note": "New note",
            "image": self.image_upload(),
            "time": self.localtime_string(),
        }
        with tempfile.TemporaryDirectory() as media_root, override_settings(
            MEDIA_ROOT=media_root
        ):
            page = self.c.post("/notes/add/", params, follow=True)
            self.assertEqual(page.status_code, 200)
            note = models.Note.objects.exclude(image="").latest("id")
            self.assertTrue(note.image.name.startswith("notes/images/"))
            self.assertContains(page, "Note entry for {} added".format(str(self.child)))

    def test_add_rejects_invalid_image(self):
        params = {
            "child": self.child.id,
            "note": "New note",
            "image": self.invalid_image_upload(),
            "time": self.localtime_string(),
        }
        with tempfile.TemporaryDirectory() as media_root, override_settings(
            MEDIA_ROOT=media_root
        ):
            page = self.c.post("/notes/add/", params)
            self.assertEqual(page.status_code, 200)
            self.assertIn(
                "Upload a valid image", page.context["form"].errors["image"][0]
            )

    def test_edit(self):
        params = {
            "child": self.note.child.id,
            "note": "changed note",
            "time": self.note.time,
        }
        page = self.c.post("/notes/{}/".format(self.note.id), params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.note.refresh_from_db()
        self.assertEqual(self.note.note, params["note"])
        self.assertContains(
            page, "Note entry for {} updated".format(str(self.note.child))
        )

    def test_delete(self):
        page = self.c.post("/notes/{}/delete/".format(self.note.id), follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Note entry deleted")


class PumpingFormsTestCase(FormsTestCaseBase):
    @classmethod
    def setUpClass(cls):
        super(PumpingFormsTestCase, cls).setUpClass()
        start = timezone.localtime() - timezone.timedelta(days=1)
        end = start + timezone.timedelta(minutes=3)
        cls.bp = models.Pumping.objects.create(
            child=cls.child,
            amount=50.0,
            start=start,
            end=end,
        )

    def test_add(self):
        start = timezone.localtime() - timezone.timedelta(days=3)
        end = start + timezone.timedelta(minutes=5)
        params = {
            "child": self.child.id,
            "amount": "50.0",
            "start": self.localtime_string(start),
            "end": self.localtime_string(end),
        }

        page = self.c.post("/pumping/add/", params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Pumping entry for {} added".format(str(self.child)))

    def test_edit(self):
        params = {
            "child": self.bp.child.id,
            "amount": self.bp.amount + 2,
            "start": self.localtime_string(self.bp.start),
            "end": self.localtime_string(self.bp.end + timezone.timedelta(minutes=15)),
        }
        page = self.c.post("/pumping/{}/".format(self.bp.id), params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.bp.refresh_from_db()
        self.assertEqual(self.bp.amount, params["amount"])
        self.assertContains(
            page, "Pumping entry for {} updated".format(str(self.bp.child))
        )

    def test_delete(self):
        page = self.c.post("/pumping/{}/delete/".format(self.bp.id), follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Pumping entry deleted")


class SleepFormsTestCase(FormsTestCaseBase):
    @classmethod
    def setUpClass(cls):
        super(SleepFormsTestCase, cls).setUpClass()
        cls.sleep = models.Sleep.objects.create(
            child=cls.child,
            start=timezone.localtime() - timezone.timedelta(hours=6),
            end=timezone.localtime() - timezone.timedelta(hours=4),
        )

    def test_add(self):
        # Prevent potential sleep entry intersection errors.
        models.Sleep.objects.all().delete()

        end = timezone.localtime()
        start = end - timezone.timedelta(minutes=2)
        params = {
            "child": self.child.id,
            "start": self.localtime_string(start),
            "end": self.localtime_string(end),
        }

        page = self.c.post("/sleep/add/", params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Sleep entry for {} added".format(str(self.child)))

    def test_edit(self):
        end = timezone.localtime()
        start = end - timezone.timedelta(minutes=2)
        params = {
            "child": self.sleep.child.id,
            "start": self.localtime_string(start),
            "end": self.localtime_string(end),
        }
        page = self.c.post("/sleep/{}/".format(self.sleep.id), params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.sleep.refresh_from_db()
        self.assertEqual(self.localtime_string(self.sleep.end), params["end"])
        self.assertContains(
            page, "Sleep entry for {} updated".format(str(self.sleep.child))
        )

    def test_delete(self):
        page = self.c.post("/sleep/{}/delete/".format(self.sleep.id), follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Sleep entry deleted")

    def test_nap_default(self):
        models.Sleep.settings.nap_start_min = datetime.time(0, 0, 0)
        models.Sleep.settings.nap_start_max = datetime.time(23, 59, 59)
        response = self.c.get("/sleep/add/")
        self.assertTrue(response.context["form"].initial["nap"])

    def test_not_nap_default(self):
        models.Sleep.settings.nap_start_min = datetime.time(0, 0, 0)
        models.Sleep.settings.nap_start_max = datetime.time(0, 0, 0)
        response = self.c.get("/sleep/add/")
        self.assertFalse(response.context["form"].initial["nap"])


class TaggedFormsTestCase(FormsTestCaseBase):
    @classmethod
    def setUpClass(cls):
        super(TaggedFormsTestCase, cls).setUpClass()

        cls.note = models.Note.objects.create(
            child=cls.child,
            note="Setup note",
            time=timezone.now() - timezone.timedelta(days=2),
        )
        cls.note.tags.add("oldtag")
        cls.oldtag = models.Tag.objects.filter(slug="oldtag").first()

    def test_add_no_tags(self):
        params = {
            "child": self.child.id,
            "note": "note with no tags",
            "time": (timezone.now() - timezone.timedelta(minutes=1)).isoformat(),
        }

        page = self.c.post("/notes/add/", params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "note with no tags")

    def test_add_with_tags(self):
        params = {
            "child": self.child.id,
            "note": "this note has tags",
            "time": (timezone.now() - timezone.timedelta(minutes=1)).isoformat(),
            "tags": 'A,B,"setup tag"',
        }

        old_notes = list(models.Note.objects.all())

        page = self.c.post("/notes/add/", params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "this note has tags")

        new_notes = list(models.Note.objects.all())

        # Find the new tag and extract its tags
        old_pks = [n.pk for n in old_notes]
        new_note = [n for n in new_notes if n.pk not in old_pks][0]
        new_note_tag_names = [t.name for t in new_note.tags.all()]

        self.assertSetEqual(set(new_note_tag_names), {"A", "B", "setup tag"})

    def test_edit(self):
        old_tag_last_used = self.oldtag.last_used

        params = {
            "child": self.note.child.id,
            "note": "Edited note",
            "time": self.localdate_string(),
            "tags": "oldtag,newtag",
        }
        page = self.c.post("/notes/{}/".format(self.note.id), params, follow=True)
        self.assertEqual(page.status_code, 200)

        self.note.refresh_from_db()
        self.oldtag.refresh_from_db()
        self.assertEqual(self.note.note, params["note"])
        self.assertContains(
            page, "Note entry for {} updated".format(str(self.note.child))
        )

        self.assertSetEqual(
            set(t.name for t in self.note.tags.all()), {"oldtag", "newtag"}
        )

        # Old tag remains old, because it was not added
        self.assertEqual(old_tag_last_used, self.oldtag.last_used)

        # Second phase: Remove all tags then add "oldtag" through posting
        # which should update the last_used tag
        self.note.tags.clear()
        self.note.save()

        params = {
            "child": self.note.child.id,
            "note": "Edited note (2)",
            "time": self.localdate_string(),
            "tags": "oldtag",
        }
        page = self.c.post("/notes/{}/".format(self.note.id), params, follow=True)
        self.assertEqual(page.status_code, 200)

        self.note.refresh_from_db()
        self.oldtag.refresh_from_db()

        self.assertLess(old_tag_last_used, self.oldtag.last_used)

    def test_delete(self):
        page = self.c.post("/notes/{}/delete/".format(self.note.id), follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Note entry deleted")


class TemperatureFormsTestCase(FormsTestCaseBase):
    @classmethod
    def setUpClass(cls):
        super(TemperatureFormsTestCase, cls).setUpClass()
        cls.temp = models.Temperature.objects.create(
            child=cls.child,
            temperature=98.6,
            time=timezone.localtime() - timezone.timedelta(days=1),
        )

    def test_add(self):
        params = {
            "child": self.child.id,
            "temperature": "98.6",
            "time": self.localtime_string(),
        }

        page = self.c.post("/temperature/add/", params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(
            page, "Temperature entry for {} added".format(str(self.child))
        )

    def test_edit(self):
        params = {
            "child": self.temp.child.id,
            "temperature": self.temp.temperature + 2,
            "time": self.localtime_string(),
        }
        page = self.c.post("/temperature/{}/".format(self.temp.id), params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.temp.refresh_from_db()
        self.assertEqual(self.temp.temperature, params["temperature"])
        self.assertContains(
            page, "Temperature entry for {} updated".format(str(self.temp.child))
        )

    def test_delete(self):
        page = self.c.post("/temperature/{}/delete/".format(self.temp.id), follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Temperature entry deleted")


class TummyTimeFormsTestCase(FormsTestCaseBase):
    @classmethod
    def setUpClass(cls):
        super(TummyTimeFormsTestCase, cls).setUpClass()
        cls.tt = models.TummyTime.objects.create(
            child=cls.child,
            start=timezone.localtime() - timezone.timedelta(hours=2),
            end=timezone.localtime() - timezone.timedelta(hours=1, minutes=50),
        )

    def test_add(self):
        end = timezone.localtime()
        start = end - timezone.timedelta(minutes=2)
        params = {
            "child": self.child.id,
            "start": self.localtime_string(start),
            "end": self.localtime_string(end),
            "milestone": "",
        }

        page = self.c.post("/tummy-time/add/", params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(
            page, "Tummy Time entry for {} added".format(str(self.child))
        )

    def test_edit(self):
        end = timezone.localtime()
        start = end - timezone.timedelta(minutes=1, seconds=32)
        params = {
            "child": self.tt.child.id,
            "start": self.localtime_string(start),
            "end": self.localtime_string(end),
            "milestone": "Moved head!",
            "notes": "Seemed to enjoy it.",
        }
        page = self.c.post("/tummy-time/{}/".format(self.tt.id), params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.tt.refresh_from_db()
        self.assertEqual(self.tt.milestone, params["milestone"])
        self.assertEqual(self.tt.notes, params["notes"])
        self.assertContains(
            page, "Tummy Time entry for {} updated".format(str(self.tt.child))
        )

    def test_delete(self):
        page = self.c.post("/tummy-time/{}/delete/".format(self.tt.id), follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Tummy Time entry deleted")


class TimerFormsTestCase(FormsTestCaseBase):
    @classmethod
    def setUpClass(cls):
        super(TimerFormsTestCase, cls).setUpClass()
        cls.timer = models.Timer.objects.create(user=cls.user)

    def test_add(self):
        params = {
            "child": self.child.id,
            "name": "Test Timer",
            "start": self.localtime_string(),
        }
        page = self.c.post("/timers/add/", params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, params["name"])
        self.assertContains(page, params["child"])

    def test_edit(self):
        start_time = self.timer.start - timezone.timedelta(hours=1)
        params = {"name": "New Timer Name", "start": self.localtime_string(start_time)}
        page = self.c.post(
            "/timers/{}/edit/".format(self.timer.id), params, follow=True
        )
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, params["name"])
        self.timer.refresh_from_db()
        self.assertEqual(self.localtime_string(self.timer.start), params["start"])

    def test_edit_without_child_message(self):
        timer = models.Timer.objects.create(user=self.user)
        params = {
            "child": "",
            "name": "Childless Timer",
            "start": self.localtime_string(timer.start),
        }
        page = self.c.post("/timers/{}/edit/".format(timer.id), params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertNotContains(page, "Timer entry for None updated.")
        self.assertContains(page, "Timer entry updated.")


class ValidationsTestCase(FormsTestCaseBase):
    def test_validate_date(self):
        future = timezone.localtime() + timezone.timedelta(days=10)
        params = {
            "child": self.child,
            "weight": "8.5",
            "date": self.localdate_string(future),
        }
        entry = models.Weight.objects.create(**params)

        page = self.c.post("/weight/{}/".format(entry.id), params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertFormError(
            page.context["form"], "date", "Date can not be in the future."
        )

    def test_validate_duration(self):
        end = timezone.localtime() - timezone.timedelta(minutes=10)
        start = end + timezone.timedelta(minutes=5)
        params = {
            "child": self.child,
            "start": self.localtime_string(start),
            "end": self.localtime_string(end),
            "milestone": "",
        }

        page = self.c.post("/tummy-time/add/", params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertFormError(
            page.context["form"], None, "Start time must come before end time."
        )

        start = end - timezone.timedelta(weeks=53)
        params["start"] = self.localtime_string(start)
        page = self.c.post("/tummy-time/add/", params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertFormError(page.context["form"], None, "Duration too long.")

    def test_validate_time(self):
        future = timezone.localtime() + timezone.timedelta(hours=1)
        params = {
            "child": self.child,
            "start": self.localtime_string(),
            "end": self.localtime_string(future),
            "milestone": "",
        }

        page = self.c.post("/tummy-time/add/", params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertFormError(
            page.context["form"], "end", "Date/time can not be in the future."
        )

    def test_validate_unique_period(self):
        entry = models.TummyTime.objects.create(
            child=self.child,
            start=timezone.localtime() - timezone.timedelta(minutes=10),
            end=timezone.localtime() - timezone.timedelta(minutes=5),
        )

        start = entry.start - timezone.timedelta(minutes=2)
        end = entry.end + timezone.timedelta(minutes=2)
        params = {
            "child": entry.child.id,
            "start": self.localtime_string(start),
            "end": self.localtime_string(end),
            "milestone": "",
        }

        page = self.c.post("/tummy-time/add/", params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(
            page,
            "Another entry intersects the specified time period.",
        )
        self.assertContains(
            page,
            "Conflicting entry:",
        )
        self.assertContains(
            page,
            "/tummy-time/{}/".format(entry.id),
        )

    def test_validate_unique_period_without_child(self):
        end = timezone.localtime() - timezone.timedelta(minutes=5)
        start = end - timezone.timedelta(minutes=10)
        params = {
            "start": self.localtime_string(start),
            "end": self.localtime_string(end),
            "amount": "50.0",
            "type": "formula",
            "method": "bottle",
            "milestone": "",
        }

        for path in [
            "/feedings/add/",
            "/pumping/add/",
            "/sleep/add/",
            "/tummy-time/add/",
        ]:
            with self.subTest(path=path):
                page = self.c.post(path, params, follow=True)
                self.assertEqual(page.status_code, 200)
                self.assertFormError(
                    page.context["form"], "child", "This field is required."
                )


class WeightFormsTestCase(FormsTestCaseBase):
    @classmethod
    def setUpClass(cls):
        super(WeightFormsTestCase, cls).setUpClass()
        cls.weight = models.Weight.objects.create(
            child=cls.child,
            weight=8,
            date=timezone.localdate() - timezone.timedelta(days=2),
        )

    def test_add_decimal_comma(self):
        params = {
            "child": self.child.id,
            "weight": "3,5",
            "date": self.localdate_string(),
        }

        page = self.c.post("/weight/add/", params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertEqual(models.Weight.objects.latest("id").weight, 3.5)

    def test_add(self):
        params = {
            "child": self.child.id,
            "weight": 8.5,
            "date": self.localdate_string(),
        }

        page = self.c.post("/weight/add/", params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Weight entry for {} added".format(str(self.child)))

    def test_edit(self):
        params = {
            "child": self.weight.child.id,
            "weight": self.weight.weight + 1,
            "date": self.localdate_string(),
        }
        page = self.c.post("/weight/{}/".format(self.weight.id), params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.weight.refresh_from_db()
        self.assertEqual(self.weight.weight, params["weight"])
        self.assertContains(
            page, "Weight entry for {} updated".format(str(self.weight.child))
        )

    def test_delete(self):
        page = self.c.post("/weight/{}/delete/".format(self.weight.id), follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Weight entry deleted")


class MedicationFormsTestCase(FormsTestCaseBase):
    @classmethod
    def setUpClass(cls):
        super(MedicationFormsTestCase, cls).setUpClass()
        cls.medication = models.Medication.objects.create(
            child=cls.child,
            name="Tylenol",
            dosage=5.0,
            dosage_unit="ml",
            time=timezone.localtime() - timezone.timedelta(hours=2),
            next_dose_interval=timezone.timedelta(hours=4),
            notes="Test medication",
        )

    def test_add(self):
        params = {
            "child": self.child.id,
            "name": "Ibuprofen",
            "dosage": "2.5",
            "dosage_unit": "ml",
            "time": self.localtime_string(),
            "next_dose_interval": "4",
            "notes": "New medication entry",
        }

        page = self.c.post("/medication/add/", params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(
            page, "Medication entry for {} added".format(str(self.child))
        )

    def test_add_without_interval(self):
        params = {
            "child": self.child.id,
            "name": "Vitamin D",
            "dosage": "1",
            "dosage_unit": "drops",
            "time": self.localtime_string(),
            "notes": "Daily vitamin",
        }

        page = self.c.post("/medication/add/", params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(
            page, "Medication entry for {} added".format(str(self.child))
        )

    def test_add_with_tags(self):
        params = {
            "child": self.child.id,
            "name": "Acetaminophen",
            "dosage": "3.0",
            "dosage_unit": "ml",
            "time": self.localtime_string(),
            "next_dose_interval": "6",
            "tags": "fever,pain",
        }

        page = self.c.post("/medication/add/", params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(
            page, "Medication entry for {} added".format(str(self.child))
        )

    def test_edit(self):
        params = {
            "child": self.medication.child.id,
            "name": self.medication.name,
            "dosage": self.medication.dosage + 1.0,
            "dosage_unit": self.medication.dosage_unit,
            "time": self.localtime_string(self.medication.time),
            "next_dose_interval": "8",
            "notes": "Updated medication entry",
        }
        page = self.c.post(
            "/medication/{}/".format(self.medication.id), params, follow=True
        )
        self.assertEqual(page.status_code, 200)
        self.medication.refresh_from_db()
        self.assertEqual(self.medication.dosage, params["dosage"])
        self.assertEqual(self.medication.notes, params["notes"])
        self.assertContains(
            page, "Medication entry for {} updated".format(str(self.medication.child))
        )

    def test_edit_change_interval(self):
        params = {
            "child": self.medication.child.id,
            "name": self.medication.name,
            "dosage": self.medication.dosage,
            "dosage_unit": self.medication.dosage_unit,
            "time": self.localtime_string(self.medication.time),
            "next_dose_interval": "12",
            "notes": self.medication.notes,
        }
        page = self.c.post(
            "/medication/{}/".format(self.medication.id), params, follow=True
        )
        self.assertEqual(page.status_code, 200)
        self.medication.refresh_from_db()
        self.assertContains(
            page, "Medication entry for {} updated".format(str(self.medication.child))
        )

    def test_edit_remove_interval(self):
        params = {
            "child": self.medication.child.id,
            "name": self.medication.name,
            "dosage": self.medication.dosage,
            "dosage_unit": self.medication.dosage_unit,
            "time": self.localtime_string(self.medication.time),
            "notes": self.medication.notes,
        }
        page = self.c.post(
            "/medication/{}/".format(self.medication.id), params, follow=True
        )
        self.assertEqual(page.status_code, 200)
        self.medication.refresh_from_db()
        self.assertIsNone(self.medication.next_dose_interval)

    def test_delete(self):
        page = self.c.post(
            "/medication/{}/delete/".format(self.medication.id), follow=True
        )
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Medication entry deleted")

    def test_form_without_dosage(self):
        # Dosage is now optional — form should be valid without it
        params = {
            "child": self.child.id,
            "name": "Vitamin D",
            "time": self.localtime_string(),
        }

        page = self.c.post("/medication/add/", params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(
            page, "Medication entry for {} added".format(str(self.child))
        )

    def test_form_validation_future_time(self):
        future_time = timezone.localtime() + timezone.timedelta(hours=1)
        params = {
            "child": self.child.id,
            "name": "Test Medication",
            "dosage": "5.0",
            "dosage_unit": "ml",
            "time": self.localtime_string(future_time),
        }

        page = self.c.post("/medication/add/", params, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertFormError(
            page.context["form"], "time", "Date/time can not be in the future."
        )


class DSTAmbiguousTimeTestCase(FormsTestCaseBase):
    tz = zoneinfo.ZoneInfo("America/Chicago")

    def clean_time(self, value, now, field=None):
        field = field or LocalDateTimeField()
        with timezone.override(self.tz), mock.patch(
            "django.utils.timezone.now", return_value=now
        ):
            try:
                return field.clean(value)
            except ValidationError as e:
                self.fail(f"{value} was rejected: {e.messages}")

    @staticmethod
    def utc(*args):
        return datetime.datetime(*args, tzinfo=datetime.timezone.utc)

    def test_base_field_error_shape(self):
        with timezone.override(self.tz):
            with self.assertRaises(ValidationError) as cm:
                forms.DateTimeField().clean("2020-11-01T01:06:00")
        self.assertEqual(cm.exception.code, "ambiguous_timezone")
        self.assertEqual(
            cm.exception.params["datetime"], datetime.datetime(2020, 11, 1, 1, 6)
        )

    def test_ambiguous_after_both_occurrences(self):
        result = self.clean_time("2020-11-01T01:06:00", self.utc(2020, 11, 1, 8))
        self.assertEqual(result, self.utc(2020, 11, 1, 7, 6))

    def test_ambiguous_during_first_pass(self):
        result = self.clean_time("2020-11-01T01:06:00", self.utc(2020, 11, 1, 6, 10))
        self.assertEqual(result, self.utc(2020, 11, 1, 6, 6))

    def test_ambiguous_now_equals_later_occurrence(self):
        result = self.clean_time("2020-11-01T01:06:00", self.utc(2020, 11, 1, 7, 6))
        self.assertEqual(result, self.utc(2020, 11, 1, 7, 6))

    def test_nonexistent(self):
        result = self.clean_time("2020-03-08T02:30:00", self.utc(2020, 3, 9))
        self.assertEqual(result, self.utc(2020, 3, 8, 8, 30))
        local = result.astimezone(self.tz)
        self.assertEqual((local.hour, local.minute), (3, 30))
        self.assertEqual(local.tzname(), "CDT")

    def test_unambiguous_unchanged(self):
        result = self.clean_time("2020-11-01T03:06:00", self.utc(2020, 11, 2))
        self.assertEqual(result, self.utc(2020, 11, 1, 9, 6))

    def test_invalid_and_empty(self):
        with timezone.override(self.tz):
            with self.assertRaises(ValidationError) as cm:
                LocalDateTimeField().clean("not a time")
            self.assertIsNone(LocalDateTimeField(required=False).clean(""))
        self.assertEqual(cm.exception.code, "invalid")

    def test_post_diaper_change(self):
        self.user.settings.timezone = "America/Chicago"
        self.user.settings.save()
        with mock.patch(
            "django.utils.timezone.now", return_value=self.utc(2020, 11, 1, 8)
        ):
            response = self.c.post(
                "/changes/add/",
                {
                    "child": self.child.id,
                    "time": "2020-11-01T01:06:00",
                    "wet": True,
                    "solid": False,
                },
                follow=True,
            )
        self.assertEqual(response.status_code, 200)
        self.assertRedirects(response, "/changes/")
        change = models.DiaperChange.objects.get(child=self.child)
        self.assertEqual(change.time, self.utc(2020, 11, 1, 7, 6))

    def test_ambiguous_matching_initial_keeps_its_occurrence(self):
        field = LocalDateTimeField()
        field.initial_hint = self.utc(2020, 11, 1, 6, 15, 0, 500)
        now = self.utc(2020, 11, 1, 10)
        self.assertEqual(
            self.clean_time("2020-11-01T01:15:00", now, field),
            self.utc(2020, 11, 1, 6, 15),
        )
        self.assertEqual(
            self.clean_time("2020-11-01T01:06:00", now, field),
            self.utc(2020, 11, 1, 7, 6),
        )

    def test_post_timer_stop_keeps_first_pass_start(self):
        self.user.settings.timezone = "America/Chicago"
        self.user.settings.save()
        timer = models.Timer.objects.create(
            user=self.user, start=self.utc(2020, 11, 1, 6, 15)
        )
        with mock.patch(
            "django.utils.timezone.now", return_value=self.utc(2020, 11, 1, 10)
        ):
            response = self.c.post(
                "/sleep/add/?timer={}".format(timer.id),
                {
                    "child": self.child.id,
                    "start": "2020-11-01T01:15:00",
                    "end": "2020-11-01T03:59:00",
                },
                follow=True,
            )
        self.assertEqual(response.status_code, 200)
        self.assertRedirects(response, "/sleep/")
        sleep = models.Sleep.objects.get(child=self.child)
        self.assertEqual(sleep.start, self.utc(2020, 11, 1, 6, 15))
        self.assertEqual(sleep.end, self.utc(2020, 11, 1, 9, 59))

    def test_post_edit_unchanged_keeps_first_pass_time(self):
        self.user.settings.timezone = "America/Chicago"
        self.user.settings.save()
        change = models.DiaperChange.objects.create(
            child=self.child, time=self.utc(2020, 11, 1, 6, 6), wet=True, solid=False
        )
        with mock.patch(
            "django.utils.timezone.now", return_value=self.utc(2020, 11, 1, 8)
        ):
            response = self.c.post(
                "/changes/{}/".format(change.id),
                {
                    "child": self.child.id,
                    "time": "2020-11-01T01:06:00",
                    "wet": True,
                    "solid": False,
                },
                follow=True,
            )
        self.assertEqual(response.status_code, 200)
        self.assertRedirects(response, "/changes/")
        change.refresh_from_db()
        self.assertEqual(change.time, self.utc(2020, 11, 1, 6, 6))

    def test_all_core_datetime_fields_wired(self):
        checked = 0
        for _name, form_class in inspect.getmembers(core_forms, inspect.isclass):
            if not issubclass(form_class, forms.ModelForm):
                continue
            if form_class.__module__ != core_forms.__name__:
                continue
            for name, field in form_class.base_fields.items():
                if isinstance(field.widget, DateTimeInput):
                    checked += 1
                    self.assertIsInstance(
                        field, LocalDateTimeField, f"{form_class.__name__}.{name}"
                    )
        self.assertGreater(checked, 10)


class RenderedInputs(html.parser.HTMLParser):
    """Collect (name, value, type) for every <input> in a rendered page."""

    def __init__(self, page):
        super().__init__()
        self.inputs = []
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        if tag == "input":
            attrs = dict(attrs)
            if attrs.get("name"):
                self.inputs.append(
                    (attrs["name"], attrs.get("value", ""), attrs.get("type"))
                )

    def hints(self):
        return {n: v for n, v, t in self.inputs if t == "hidden" and "-hint" in n}

    def hidden(self):
        return {n: v for n, v, t in self.inputs if t == "hidden"}

    def value(self, name):
        return next(v for n, v, _t in self.inputs if n == name)


class DSTRenderedInstantTestCase(FormsTestCaseBase):
    """GET a form, then POST what it rendered after the clock moved."""

    CDT_0106 = datetime.datetime(2026, 11, 1, 6, 6, tzinfo=datetime.timezone.utc)
    CST_0107 = datetime.datetime(2026, 11, 1, 7, 7, tzinfo=datetime.timezone.utc)

    def setUp(self):
        self.user.settings.timezone = "America/Chicago"
        self.user.settings.save()

    def get(self, url, now):
        with mock.patch("django.utils.timezone.now", return_value=now):
            response = self.c.get(url)
        self.assertEqual(response.status_code, 200)
        return RenderedInputs(response.content.decode())

    def post(self, url, data, now, follow=True):
        with mock.patch("django.utils.timezone.now", return_value=now):
            return self.c.post(url, data, follow=follow)

    def diaper_data(self, page, **extra):
        data = page.hidden()
        data.update(
            {"child": self.child.id, "time": page.value("time"), "wet": True}, **extra
        )
        return data

    def test_timer_stop_unchanged_end_keeps_rendered_instant(self):
        start = datetime.datetime(2026, 11, 1, 5, 30, tzinfo=datetime.timezone.utc)
        timer = models.Timer.objects.create(user=self.user, start=start)
        url = "/sleep/add/?timer={}".format(timer.id)
        page = self.get(url, self.CDT_0106)
        data = page.hidden()
        data.update(
            {
                "child": self.child.id,
                "start": page.value("start"),
                "end": page.value("end"),
            }
        )
        self.assertEqual(data["end"], "2026-11-01T01:06:00")
        response = self.post(url, data, self.CST_0107)
        self.assertRedirects(response, "/sleep/")
        sleep = models.Sleep.objects.get(child=self.child)
        self.assertEqual(sleep.start, start)
        self.assertEqual(sleep.end, self.CDT_0106)

    def test_add_form_default_time_keeps_rendered_instant(self):
        page = self.get("/changes/add/", self.CDT_0106)
        response = self.post("/changes/add/", self.diaper_data(page), self.CST_0107)
        self.assertRedirects(response, "/changes/")
        change = models.DiaperChange.objects.get(child=self.child)
        self.assertEqual(change.time, self.CDT_0106)

    def test_rendered_precision_with_microseconds(self):
        now = self.CDT_0106.replace(second=30, microsecond=500000)
        page = self.get("/changes/add/", now)
        self.assertEqual(page.value("time"), "2026-11-01T01:06:30")
        self.post("/changes/add/", self.diaper_data(page), self.CST_0107)
        change = models.DiaperChange.objects.get(child=self.child)
        self.assertEqual(change.time, self.CDT_0106.replace(second=30))

    def test_tampered_token_falls_back(self):
        page = self.get("/changes/add/", self.CDT_0106)
        data = self.diaper_data(page)
        for name, value in page.hints().items():
            data[name] = value[:-1] + ("A" if value[-1] != "A" else "B")
        self.post("/changes/add/", data, self.CST_0107)
        change = models.DiaperChange.objects.get(child=self.child)
        self.assertEqual(change.time, self.CST_0107.replace(minute=6))

    def test_missing_token_falls_back(self):
        page = self.get("/changes/add/", self.CDT_0106)
        data = self.diaper_data(page)
        for name in page.hints():
            del data[name]
        response = self.post("/changes/add/", data, self.CST_0107)
        self.assertRedirects(response, "/changes/")
        change = models.DiaperChange.objects.get(child=self.child)
        self.assertEqual(change.time, self.CST_0107.replace(minute=6))

    def test_edited_time_ignores_token(self):
        page = self.get("/changes/add/", self.CDT_0106)
        data = self.diaper_data(page, time="2026-11-01T01:20:00")
        now = self.CST_0107.replace(minute=30)
        self.post("/changes/add/", data, now)
        change = models.DiaperChange.objects.get(child=self.child)
        # The token's occurrence would give 06:20 UTC; the plain rule gives 07:20.
        self.assertEqual(change.time, self.CST_0107.replace(minute=20))

    def test_invalid_post_rerenders_same_instant(self):
        page = self.get("/changes/add/", self.CDT_0106)
        data = self.diaper_data(page)
        del data["child"]
        response = self.post("/changes/add/", data, self.CST_0107)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(models.DiaperChange.objects.exists())
        again = RenderedInputs(response.content.decode())
        self.assertEqual(
            {decode_hint(v) for v in again.hints().values()}, {self.CDT_0106}
        )
        response = self.post(
            "/changes/add/", self.diaper_data(again), self.CST_0107.replace(minute=9)
        )
        self.assertRedirects(response, "/changes/")
        change = models.DiaperChange.objects.get(child=self.child)
        self.assertEqual(change.time, self.CDT_0106)

    def test_outside_dst_unchanged(self):
        rendered = datetime.datetime(2026, 11, 2, 15, 0, tzinfo=datetime.timezone.utc)
        page = self.get("/changes/add/", rendered)
        self.post("/changes/add/", self.diaper_data(page), rendered.replace(minute=1))
        change = models.DiaperChange.objects.get(child=self.child)
        self.assertEqual(change.time, rendered)

    def test_hidden_inputs_rendered_once_per_field(self):
        page = self.get("/changes/add/", self.CDT_0106)
        self.assertEqual(len(page.hints()), 1)
        self.assertIn("initial-time", page.hidden())
        change = models.DiaperChange.objects.create(
            child=self.child, time=self.CDT_0106, wet=True, solid=False
        )
        page = self.get("/changes/{}/".format(change.id), self.CST_0107)
        self.assertEqual(len(page.hints()), 1)


class HintTokenTestCase(TestCase):
    CDT_0106 = datetime.datetime(2026, 11, 1, 6, 6, tzinfo=datetime.timezone.utc)

    def test_round_trip(self):
        self.assertEqual(decode_hint(encode_hint(self.CDT_0106)), self.CDT_0106)

    def test_unusable_tokens_decode_to_none(self):
        naive = signing.dumps("2026-11-01T01:06:00", salt=HINT_SALT)
        tokens = [
            None,
            "",
            "garbage",
            encode_hint(self.CDT_0106)[:-1] + "x",
            signing.dumps("2026-11-01T06:06:00+00:00", salt="other"),
            signing.dumps(12345, salt=HINT_SALT),
            signing.dumps("not a date", salt=HINT_SALT),
            naive,
        ]
        for token in tokens:
            self.assertIsNone(decode_hint(token), token)

    def test_hint_input_rendered_by_html_protocol(self):
        form = core_forms.DiaperChangeForm(initial={"time": self.CDT_0106})
        self.assertIn("initial-time-hint", conditional_escape(form["time"]))

    def test_no_hint_input_without_aware_initial(self):
        form = core_forms.DiaperChangeForm(initial={"time": None})
        self.assertNotIn("-hint", str(form["time"]))

    def test_prefixed_forms_resolve_their_own_instant(self):
        tz = zoneinfo.ZoneInfo("America/Chicago")
        instants = {
            "a": self.CDT_0106,
            "b": self.CDT_0106 + datetime.timedelta(hours=1),
        }
        data = {}
        with timezone.override(tz):
            for prefix, instant in instants.items():
                form = core_forms.DiaperChangeForm(
                    initial={"time": instant}, prefix=prefix
                )
                page = RenderedInputs(str(form["time"]))
                self.assertEqual(list(page.hints()), [f"initial-{prefix}-time-hint"])
                data.update(page.hidden())
                data[f"{prefix}-time"] = "2026-11-01T01:06:00"
            for prefix, instant in instants.items():
                form = core_forms.DiaperChangeForm(data=dict(data), prefix=prefix)
                with mock.patch(
                    "django.utils.timezone.now",
                    return_value=instant + datetime.timedelta(hours=3),
                ):
                    self.assertEqual(
                        form.fields["time"].clean(data[f"{prefix}-time"]), instant
                    )
