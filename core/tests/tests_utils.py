# -*- coding: utf-8 -*-
import datetime

from django.test import TestCase
from django.utils import timezone

from core import models, utils


class UtilsTestCase(TestCase):
    def test_annotate_previous_orders_ties_by_primary_key(self):
        child = models.Child.objects.create(first_name="Alice", birth_date="2024-01-01")
        now = timezone.now()

        def change(time):
            return models.DiaperChange.objects.create(
                child=child, time=time, wet=True, solid=False
            )

        first = change(now)
        second = change(now)
        earlier = change(now - timezone.timedelta(hours=1))

        with self.assertNumQueries(1):
            changes = models.DiaperChange.objects.filter(time=now)
            entries = list(utils.annotate_previous(changes, "time"))

        self.assertEqual(entries, [second, first])
        self.assertEqual([entry.previous_time for entry in entries], [earlier.time] * 2)

    def test_duration_string(self):
        duration = timezone.timedelta(hours=1, minutes=30, seconds=45)
        self.assertEqual(
            utils.duration_string(duration), "1 hour, 30 minutes, 45 seconds"
        )
        self.assertEqual(utils.duration_string(duration, "m"), "1 hour, 30 minutes")
        self.assertEqual(utils.duration_string(duration, "h"), "1 hour")
        self.assertRaises(TypeError, lambda: utils.duration_string("1 hour"))

    def test_duration_parts(self):
        duration = timezone.timedelta(hours=1, minutes=30, seconds=45)
        self.assertEqual(utils.duration_parts(duration), (1, 30, 45))
        self.assertRaises(TypeError, lambda: utils.duration_parts("1 hour"))

    def test_random_color(self):
        color = utils.random_color()
        self.assertIsInstance(color, str)
        self.assertIn(color, utils.COLORS)

    def test_timezone_aware_duration(self):
        start = timezone.localtime().fromisoformat("2024-10-26T20:30:00.000000+01:00")
        end = timezone.localtime().fromisoformat("2024-10-27T08:30:00.000000+00:00")
        self.assertEqual(
            datetime.timedelta(hours=13), utils.timezone_aware_duration(start, end)
        )
