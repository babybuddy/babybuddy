# -*- coding: utf-8 -*-
from collections import Counter
from datetime import datetime

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.management import call_command
from django.db import connection
from django.test import TestCase
from django.test import Client as HttpClient
from django.test.html import parse_html
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from faker import Faker

from core import models


class ViewsTestCase(TestCase):
    @classmethod
    def setUpClass(cls):
        super(ViewsTestCase, cls).setUpClass()
        fake = Faker()
        call_command("migrate", verbosity=0)
        call_command("fake", verbosity=0)

        cls.c = HttpClient()

        fake_user = fake.simple_profile()
        cls.credentials = {
            "username": fake_user["username"],
            "password": fake.password(),
        }
        cls.user = get_user_model().objects.create_user(
            is_superuser=True, **cls.credentials
        )

        cls.c.login(**cls.credentials)

    def test_app_data_is_shown_in_the_admin_area_only(self):
        child = models.Child.objects.first()
        entry = models.AppData.objects.create(
            child=child,
            app="some-app",
            key="hidden-setting",
            value={"marker": "kept-out-of-sight"},
        )
        for url in (
            "/dashboard/",
            "/children/{}/".format(child.slug),
            "/children/{}/dashboard/".format(child.slug),
            "/children/{}/reports".format(child.slug),
            "/notes/",
            "/timeline/",
        ):
            with self.subTest(url=url):
                page = self.c.get(url, follow=True)
                self.assertEqual(page.status_code, 200)
                self.assertNotContains(page, "hidden-setting")
                self.assertNotContains(page, "kept-out-of-sight")

        get_user_model().objects.create_user(
            username="staff", password="staff", is_staff=True, is_superuser=True
        )
        staff = HttpClient()
        staff.login(username="staff", password="staff")
        page = staff.get("/admin/core/appdata/")
        self.assertContains(page, "hidden-setting")
        page = staff.get("/admin/core/appdata/{}/change/".format(entry.id))
        self.assertContains(page, "kept-out-of-sight")

    def test_bmi_views(self):
        page = self.c.get("/bmi/")
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/bmi/add/")
        self.assertEqual(page.status_code, 200)

        entry = models.BMI.objects.first()
        page = self.c.get("/bmi/{}/".format(entry.id))
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/bmi/{}/delete/".format(entry.id))
        self.assertEqual(page.status_code, 200)

    def test_child_views(self):
        page = self.c.get("/children/")
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/children/add/")
        self.assertEqual(page.status_code, 200)

        entry = models.Child.objects.first()
        page = self.c.get("/children/{}/".format(entry.slug))
        self.assertEqual(page.status_code, 200)
        page = self.c.get(
            "/children/{}/".format(entry.slug),
            {"date": timezone.localdate() - timezone.timedelta(days=1)},
        )
        self.assertEqual(page.status_code, 200)

        page = self.c.get("/children/{}/edit/".format(entry.slug))
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/children/{}/delete/".format(entry.slug))
        self.assertEqual(page.status_code, 200)

    def test_diaperchange_views(self):
        page = self.c.get("/changes/")
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/changes/add/")
        self.assertEqual(page.status_code, 200)

        entry = models.DiaperChange.objects.first()
        page = self.c.get("/changes/{}/".format(entry.id))
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/changes/{}/delete/".format(entry.id))
        self.assertEqual(page.status_code, 200)

    def test_feeding_views(self):
        page = self.c.get("/feedings/")
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/feedings/add/")
        self.assertEqual(page.status_code, 200)

        entry = models.Feeding.objects.first()
        page = self.c.get("/feedings/{}/".format(entry.id))
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/feedings/{}/delete/".format(entry.id))
        self.assertEqual(page.status_code, 200)

    def test_headcircumference_views(self):
        page = self.c.get("/head-circumference/")
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/head-circumference/add/")
        self.assertEqual(page.status_code, 200)

        entry = models.HeadCircumference.objects.first()
        page = self.c.get("/head-circumference/{}/".format(entry.id))
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/head-circumference/{}/delete/".format(entry.id))
        self.assertEqual(page.status_code, 200)

    def test_height_views(self):
        page = self.c.get("/height/")
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/height/add/")
        self.assertEqual(page.status_code, 200)

        entry = models.Height.objects.first()
        page = self.c.get("/height/{}/".format(entry.id))
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/height/{}/delete/".format(entry.id))
        self.assertEqual(page.status_code, 200)

    def test_note_views(self):
        page = self.c.get("/notes/")
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/notes/add/")
        self.assertEqual(page.status_code, 200)

        entry = models.Note.objects.first()
        page = self.c.get("/notes/{}/".format(entry.id))
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/notes/{}/delete/".format(entry.id))
        self.assertEqual(page.status_code, 200)

    def test_pumping_views(self):
        page = self.c.get("/pumping/")
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/pumping/add/")
        self.assertEqual(page.status_code, 200)

        entry = models.Pumping.objects.first()
        page = self.c.get("/pumping/{}/".format(entry.id))
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/pumping/{}/delete/".format(entry.id))
        self.assertEqual(page.status_code, 200)

    def test_sleep_views(self):
        page = self.c.get("/sleep/")
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/sleep/add/")
        self.assertEqual(page.status_code, 200)

        entry = models.Sleep.objects.first()
        page = self.c.get("/sleep/{}/".format(entry.id))
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/sleep/{}/delete/".format(entry.id))
        self.assertEqual(page.status_code, 200)

    def test_tags_views(self):
        page = self.c.get("/tags/")
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/tags/add/")
        self.assertEqual(page.status_code, 200)

        entry = models.Tag.objects.first()
        page = self.c.get("/tags/{}/".format(entry.slug))
        self.assertEqual(page.status_code, 200)
        entry = models.Tag.objects.first()
        page = self.c.get("/tags/{}/edit".format(entry.slug))
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/tags/{}/delete/".format(entry.slug))
        self.assertEqual(page.status_code, 200)

    def test_temperature_views(self):
        page = self.c.get("/temperature/")
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/temperature/add/")
        self.assertEqual(page.status_code, 200)

        entry = models.Temperature.objects.first()
        page = self.c.get("/temperature/{}/".format(entry.id))
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/temperature/{}/delete/".format(entry.id))
        self.assertEqual(page.status_code, 200)

    def test_medication_views(self):
        page = self.c.get("/medication/")
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/medication/add/")
        self.assertEqual(page.status_code, 200)

        entry = models.Medication.objects.first()
        page = self.c.get("/medication/{}/".format(entry.id))
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/medication/{}/delete/".format(entry.id))
        self.assertEqual(page.status_code, 200)

    def test_timer_views(self):
        page = self.c.get("/timers/")
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/timers/add/")
        self.assertEqual(page.status_code, 200)

        page = self.c.get("/timers/add/quick/")
        self.assertEqual(page.status_code, 405)
        page = self.c.post("/timers/add/quick/", follow=True)
        self.assertEqual(page.status_code, 200)

        entry = models.Timer.objects.first()
        page = self.c.get("/timers/{}/".format(entry.id))
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/timers/{}/edit/".format(entry.id))
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/timers/{}/delete/".format(entry.id))
        self.assertEqual(page.status_code, 200)

        page = self.c.get("/timers/{}/restart/".format(entry.id))
        self.assertEqual(page.status_code, 405)
        page = self.c.post("/timers/{}/restart/".format(entry.id), follow=True)
        self.assertEqual(page.status_code, 200)

    def test_timer_add_quick_assigns_posted_child(self):
        child = models.Child.objects.first()
        models.Child.objects.create(
            first_name="Second", last_name="Child", birth_date="2000-01-01"
        )
        response = self.c.post("/timers/add/quick/", {"child": child.pk}, follow=True)
        self.assertEqual(response.status_code, 200)
        timer = models.Timer.objects.latest("id")
        self.assertEqual(timer.child, child)

    def test_quick_timer_buttons_post_child_as_hidden_input(self):
        models.Child.objects.create(
            first_name="Second", last_name="Child", birth_date="2000-01-01"
        )
        page = self.c.get("/timers/")
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'type="hidden" name="child"')
        self.assertNotRegex(page.content.decode("utf-8"), r"<button[^>]*name=\"child\"")

    def test_compact_quick_timer_buttons_post_child_as_hidden_input(self):
        models.Child.objects.create(
            first_name="Second", last_name="Child", birth_date="2000-01-01"
        )
        child = models.Child.objects.first()
        page = self.c.get("/children/{}/".format(child.slug))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'id="quick-timer-menu-toggle"')
        self.assertContains(page, 'type="hidden" name="child"')
        self.assertNotRegex(page.content.decode("utf-8"), r"<button[^>]*name=\"child\"")

    def test_timeline_views(self):
        child = models.Child.objects.first()
        response = self.c.get("/timeline/")
        self.assertRedirects(response, "/children/{}/".format(child.slug))

        models.Child.objects.create(
            first_name="Second", last_name="Child", birth_date="2000-01-01"
        )
        response = self.c.get("/timeline/")
        self.assertEqual(response.status_code, 200)

    def test_tummytime_views(self):
        page = self.c.get("/tummy-time/")
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/tummy-time/add/")
        self.assertEqual(page.status_code, 200)

        entry = models.TummyTime.objects.first()
        page = self.c.get("/tummy-time/{}/".format(entry.id))
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/tummy-time/{}/delete/".format(entry.id))
        self.assertEqual(page.status_code, 200)

    def test_weight_views(self):
        page = self.c.get("/weight/")
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/weight/add/")
        self.assertEqual(page.status_code, 200)

        entry = models.Weight.objects.first()
        page = self.c.get("/weight/{}/".format(entry.id))
        self.assertEqual(page.status_code, 200)
        page = self.c.get("/weight/{}/delete/".format(entry.id))
        self.assertEqual(page.status_code, 200)


class PreviousEntryTestCase(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(
            username="parent", is_superuser=True
        )
        user.settings.pagination_count = 10
        user.settings.save()
        self.client.force_login(user)
        self.alice = models.Child.objects.create(
            first_name="Alice", birth_date="2024-01-01"
        )
        self.bob = models.Child.objects.create(
            first_name="Bob", birth_date="2024-01-01"
        )
        self.day = timezone.make_aware(datetime(2025, 1, 1))

    def _feeding(self, child, hour, feeding_type="formula", minute=0):
        start = self.day.replace(hour=hour, minute=minute)
        return models.Feeding.objects.create(
            child=child,
            start=start,
            end=start + timezone.timedelta(minutes=20),
            type=feeding_type,
            method="bottle",
        )

    def _previous_column(self, path, **params):
        response = self.client.get(path, params)
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        head, body = parse_html(html[html.index("<thead>") : html.index("</table>")])
        column = [cell[0] for cell in head[0]].index("Previous")
        return ["".join(row[column].children).replace("\xa0", " ") for row in body]

    def test_previous_is_for_the_same_child(self):
        for child, hour in [(self.alice, 8), (self.bob, 9), (self.alice, 10)]:
            feeding = self._feeding(child, hour)
            period = {"child": child, "start": feeding.start, "end": feeding.end}
            models.Sleep.objects.create(**period, nap=True)
            models.Pumping.objects.create(**period, amount=60)
            models.TummyTime.objects.create(**period)
            models.DiaperChange.objects.create(
                child=child, time=feeding.start, wet=True, solid=False
            )

        for path in ["/changes/", "/feedings/", "/pumping/", "/sleep/", "/tummy-time/"]:
            with self.subTest(path=path):
                self.assertEqual(self._previous_column(path), ["2 hours ago", "", ""])

    def test_previous_can_be_on_the_next_page(self):
        for hour in reversed(range(8, 19)):
            self._feeding(self.alice, hour)

        self.assertEqual(self._previous_column("/feedings/", page=2), [""])
        self.assertEqual(
            self._previous_column("/feedings/", page=1), ["1 hour ago"] * 10
        )

    def test_previous_includes_entries_hidden_by_filters(self):
        self._feeding(self.alice, 8)
        self._feeding(self.alice, 9, feeding_type="breast milk")
        self._feeding(self.alice, 10)

        self.assertEqual(
            self._previous_column("/feedings/", type="formula"), ["1 hour ago", ""]
        )

    def test_previous_uses_a_strictly_earlier_timestamp(self):
        for hour in [8, 10, 10]:
            models.DiaperChange.objects.create(
                child=self.alice,
                time=self.day.replace(hour=hour),
                wet=True,
                solid=False,
            )

        self.assertEqual(
            self._previous_column("/changes/"), ["2 hours ago", "2 hours ago", ""]
        )

    def test_previous_respects_feeding_end_setting(self):
        for child, hour in [(self.alice, 8), (self.bob, 9), (self.alice, 10)]:
            self._feeding(child, hour)
        models.Feeding.settings.feeding_diff_end = True
        self.assertEqual(
            self._previous_column("/feedings/"), ["1 hour, 40 minutes ago", "", ""]
        )

    def test_previous_can_end_when_the_next_feeding_starts(self):
        self._feeding(self.alice, 8)
        self._feeding(self.alice, 8, minute=20)
        models.Feeding.settings.feeding_diff_end = True
        self.assertEqual(self._previous_column("/feedings/"), ["0 minutes ago", ""])

    def test_previous_adds_no_queries_per_row(self):
        # Child and tag lookups are a separate per-row cost, so count only
        # the queries the Previous column could add.
        def queries(rows):
            models.Feeding.objects.all().delete()
            for hour in range(rows):
                self._feeding(self.alice, hour)
            with CaptureQueriesContext(connection) as context:
                previous = self._previous_column("/feedings/")
            self.assertEqual(len(previous), rows)
            return Counter(
                table
                for query in context.captured_queries
                for table in ("core_feeding", "dbsettings_setting")
                if f'"{table}"' in query["sql"]
            )

        self.assertEqual(queries(3), queries(10))


CARE_ENTRY_PERMISSIONS = (
    "view_child",
    "view_timer",
    "view_feeding",
    "view_diaperchange",
    "view_sleep",
)


class TimelinePermissionsTestCase(TestCase):
    """
    The timeline pulls events from every core model. It only includes the
    event types the user has the matching `view` permission for.
    """

    fixtures = ["tests.json"]

    def setUp(self):
        self.child = models.Child.objects.first()
        now = timezone.localtime()
        models.Medication.objects.create(
            child=self.child, name="Timeline Medication", time=now
        )
        models.Note.objects.create(
            child=self.child, note="Timeline private note", time=now
        )
        models.Temperature.objects.create(child=self.child, temperature=38.9, time=now)
        models.TummyTime.objects.create(
            child=self.child, start=now, end=now + timezone.timedelta(minutes=5)
        )
        models.Feeding.objects.create(
            child=self.child,
            start=now,
            end=now + timezone.timedelta(minutes=10),
            type="formula",
            method="bottle",
            amount=100,
        )
        self.c = HttpClient()
        self.url = "/children/{}/".format(self.child.slug)

    def _login(self, username, codenames=None, read_only=False):
        user = get_user_model().objects.create_user(
            username=username, password="password", is_active=True
        )
        if read_only:
            # The `read_only` group holds `view` on every core model. The
            # permissions are granted to the user directly, rather than by
            # looking the group up, so this keeps working whether or not the
            # group has been populated.
            codenames = tuple(
                Permission.objects.filter(
                    content_type__app_label="core", codename__startswith="view_"
                ).values_list("codename", flat=True)
            )
        if codenames:
            user.user_permissions.add(
                *Permission.objects.filter(
                    content_type__app_label="core", codename__in=codenames
                )
            )
        self.c.login(username=username, password="password")
        return user

    def _model_names(self, page):
        return {event.get("model_name") for event in page.context["timeline_objects"]}

    def test_timeline_excludes_models_without_permission(self):
        self._login("carer", codenames=CARE_ENTRY_PERMISSIONS)
        page = self.c.get(self.url)
        self.assertEqual(page.status_code, 200)

        model_names = self._model_names(page)
        self.assertIn("feeding", model_names)
        for excluded in ["medication", "note", "temperature", "tummytime"]:
            self.assertNotIn(excluded, model_names)

        content = page.content.decode()
        self.assertNotIn("Timeline Medication", content)
        self.assertNotIn("Timeline private note", content)

    def test_read_only_user_sees_the_whole_timeline(self):
        self._login("readonly", read_only=True)
        page = self.c.get(self.url)
        self.assertEqual(page.status_code, 200)

        model_names = self._model_names(page)
        self.assertIn("feeding", model_names)
        self.assertIn("medication", model_names)
        self.assertIn("note", model_names)

        content = page.content.decode()
        self.assertIn("Timeline Medication", content)
        self.assertIn("Timeline private note", content)


class ListQueriesTestCase(TestCase):
    """List pages load the child and the tags of their entries with the page."""

    fixtures = ["tests.json"]
    urls = ("/changes/", "/notes/", "/temperature/")

    def setUp(self):
        self.child = models.Child.objects.first()
        user = get_user_model().objects.create_user(
            username="list-queries", is_superuser=True
        )
        self.client.force_login(user)

    def add_entries(self, count):
        for _ in range(count):
            change = models.DiaperChange.objects.create(
                child=self.child, wet=True, solid=False
            )
            change.tags.add("list-queries")
            note = models.Note.objects.create(child=self.child, note="Note")
            note.tags.add("list-queries")
            temperature = models.Temperature.objects.create(
                child=self.child, temperature=37.0
            )
            temperature.tags.add("list-queries")

    def count_queries(self, url):
        with CaptureQueriesContext(connection) as queries:
            page = self.client.get(url)
        self.assertEqual(page.status_code, 200)
        return len(queries)

    def test_query_count_does_not_grow_with_the_entries(self):
        self.add_entries(2)
        # The first request also sets up the session and the user's settings.
        for url in self.urls:
            self.client.get(url)
        few = {url: self.count_queries(url) for url in self.urls}
        self.add_entries(4)
        many = {url: self.count_queries(url) for url in self.urls}
        self.assertEqual(few, many)
