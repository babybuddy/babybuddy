# -*- coding: utf-8 -*-
import datetime

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from babybuddy.models import Settings
from core import models
from dashboard.templatetags import cards

from unittest import mock


class MockUserRequest:
    def __init__(self, user):
        self.user = user


class TemplateTagsTestCase(TestCase):
    fixtures = ["tests.json"]

    @classmethod
    def setUpClass(cls):
        super(TemplateTagsTestCase, cls).setUpClass()
        cls.child = models.Child.objects.first()
        cls.context = {"request": MockUserRequest(get_user_model().objects.first())}

        # Ensure timezone matches the one defined by fixtures.
        user_timezone = Settings.objects.first().timezone
        timezone.activate(user_timezone)

        # Test file data uses a basis date of 2017-11-18.
        date = timezone.localtime().strptime("2017-11-18", "%Y-%m-%d")
        cls.date = timezone.make_aware(date)

    def test_hide_empty(self):
        request = MockUserRequest(get_user_model().objects.first())
        request.user.settings.dashboard_hide_empty = True
        context = {"request": request}
        hide_empty = cards._hide_empty(context)
        self.assertTrue(hide_empty)

    def test_filter_data_age_none(self):
        request = MockUserRequest(get_user_model().objects.first())
        request.user.settings.dashboard_hide_age = None
        context = {"request": request}
        filter_data_age = cards._filter_data_age(context)
        self.assertFalse(len(filter_data_age))

    @mock.patch("dashboard.templatetags.cards.timezone")
    def test_filter_data_age_one_day(self, mocked_timezone):
        request = MockUserRequest(get_user_model().objects.first())
        request.user.settings.dashboard_hide_age = timezone.timedelta(days=1)
        context = {"request": request}
        mocked_timezone.localtime.return_value = timezone.localtime().strptime(
            "2017-11-18", "%Y-%m-%d"
        )

        filter_data_age = cards._filter_data_age(context, keyword="time")

        self.assertIn("time__range", filter_data_age)
        self.assertEqual(
            filter_data_age["time__range"][0],
            timezone.localtime().strptime("2017-11-17", "%Y-%m-%d"),
        )
        self.assertEqual(
            filter_data_age["time__range"][1],
            timezone.localtime().strptime("2017-11-18", "%Y-%m-%d"),
        )

    def test_card_diaperchange_last(self):
        data = cards.card_diaperchange_last(self.context, self.child)
        self.assertEqual(data["type"], "diaperchange")
        self.assertFalse(data["empty"])
        self.assertFalse(data["hide_empty"])
        self.assertIsInstance(data["change"], models.DiaperChange)
        self.assertEqual(data["change"], models.DiaperChange.objects.first())

    @mock.patch("dashboard.templatetags.cards.timezone")
    def test_card_diaperchange_last_filter_age(self, mocked_timezone):
        request = MockUserRequest(get_user_model().objects.first())
        request.user.settings.dashboard_hide_age = timezone.timedelta(days=1)
        context = {"request": request}
        time = timezone.localtime().strptime("2017-11-10", "%Y-%m-%d")
        mocked_timezone.localtime.return_value = timezone.make_aware(time)

        data = cards.card_diaperchange_last(context, self.child)
        self.assertTrue(data["empty"])

    def test_card_diaperchange_types(self):
        data = cards.card_diaperchange_types(self.context, self.child, self.date)
        self.assertEqual(data["type"], "diaperchange")
        stats = {
            0: {
                "wet_pct": 50.0,
                "solid_pct": 50.0,
                "empty_pct": 0.0,
                "solid": 1,
                "wet": 1,
                "empty": 0.0,
                "changes": 2.0,
            },
            1: {
                "wet_pct": 0.0,
                "solid_pct": 100.0,
                "empty_pct": 0.0,
                "solid": 2,
                "wet": 0,
                "empty": 0.0,
                "changes": 2.0,
            },
            2: {
                "wet_pct": 100.0,
                "solid_pct": 0.0,
                "empty_pct": 0.0,
                "solid": 0,
                "wet": 2,
                "empty": 0.0,
                "changes": 2.0,
            },
            3: {
                "wet_pct": 75.0,
                "solid_pct": 25.0,
                "empty_pct": 0.0,
                "solid": 1,
                "wet": 3,
                "empty": 0.0,
                "changes": 4.0,
            },
            4: {
                "wet_pct": 100.0,
                "solid_pct": 0.0,
                "empty_pct": 0.0,
                "solid": 0,
                "wet": 1,
                "empty": 0.0,
                "changes": 1.0,
            },
            5: {
                "wet_pct": 100.0,
                "solid_pct": 0.0,
                "empty_pct": 0.0,
                "solid": 0,
                "wet": 2,
                "empty": 0.0,
                "changes": 2.0,
            },
            6: {
                "wet_pct": 100.0,
                "solid_pct": 0.0,
                "empty_pct": 0.0,
                "solid": 0,
                "wet": 1,
                "empty": 0.0,
                "changes": 1.0,
            },
        }
        self.assertEqual(data["stats"], stats)

    def test_card_feeding_recent(self):
        data = cards.card_feeding_recent(self.context, self.child, self.date)

        self.assertEqual(data["type"], "feeding")
        self.assertFalse(data["empty"])
        self.assertFalse(data["hide_empty"])

        # most recent day
        self.assertEqual(data["feedings"][0]["total"], 2.5)
        self.assertEqual(data["feedings"][0]["count"], 3)

        # yesterday
        self.assertEqual(data["feedings"][1]["total"], 0.25)
        self.assertEqual(data["feedings"][1]["count"], 1)

        # last day
        self.assertEqual(data["feedings"][-1]["total"], 20.0)
        self.assertEqual(data["feedings"][-1]["count"], 2)

    def test_card_feeding_last(self):
        data = cards.card_feeding_last(self.context, self.child)
        self.assertEqual(data["type"], "feeding")
        self.assertFalse(data["empty"])
        self.assertFalse(data["hide_empty"])
        self.assertIsInstance(data["feeding"], models.Feeding)
        self.assertEqual(data["feeding"], models.Feeding.objects.first())
        self.assertEqual(
            data["feeding_diff_base"], models.Feeding.objects.first().start
        )

    def test_card_feeding_last_method(self):
        data = cards.card_feeding_last_method(self.context, self.child)
        self.assertEqual(data["type"], "feeding")
        self.assertFalse(data["empty"])
        self.assertFalse(data["hide_empty"])
        self.assertEqual(len(data["feedings"]), 3)
        for feeding in data["feedings"]:
            self.assertIsInstance(feeding, models.Feeding)
        self.assertEqual(
            data["feedings"][2].method, models.Feeding.objects.first().method
        )

    def test_card_pumping_last(self):
        data = cards.card_pumping_last(self.context, self.child)
        self.assertEqual(data["type"], "pumping")
        self.assertFalse(data["empty"])
        self.assertFalse(data["hide_empty"])
        self.assertIsInstance(data["pumping"], models.Pumping)
        self.assertEqual(data["pumping"], models.Pumping.objects.first())

    def test_card_pumping_recent(self):
        data = cards.card_pumping_recent(self.context, self.child, self.date)
        self.assertEqual(data["type"], "pumping")
        self.assertFalse(data["empty"])
        self.assertFalse(data["hide_empty"])

        # 8 days of data returned
        self.assertEqual(len(data["pumpings"]), 8)

        # Fixture has 2 pumpings on 2017-11-17 (amounts 5.0 and 9.0).
        # self.date is 2017-11-18, so 2017-11-17 is index 1 (yesterday).
        self.assertEqual(data["pumpings"][1]["total"], 14.0)
        self.assertEqual(data["pumpings"][1]["count"], 2)

        # Today (2017-11-18) should have no pumpings.
        self.assertEqual(data["pumpings"][0]["total"], 0)
        self.assertEqual(data["pumpings"][0]["count"], 0)

    def test_card_pumping_recent_empty(self):
        models.Pumping.objects.all().delete()
        data = cards.card_pumping_recent(self.context, self.child, self.date)
        self.assertEqual(data["type"], "pumping")
        self.assertTrue(data["empty"])
        self.assertFalse(data["hide_empty"])

    def test_card_sleep_last(self):
        data = cards.card_sleep_last(self.context, self.child)
        self.assertEqual(data["type"], "sleep")
        self.assertFalse(data["empty"])
        self.assertFalse(data["hide_empty"])
        self.assertIsInstance(data["sleep"], models.Sleep)
        self.assertEqual(data["sleep"], models.Sleep.objects.first())

    def test_card_sleep_last_empty(self):
        models.Sleep.objects.all().delete()
        data = cards.card_sleep_last(self.context, self.child)
        self.assertEqual(data["type"], "sleep")
        self.assertTrue(data["empty"])
        self.assertFalse(data["hide_empty"])

    def test_card_sleep_day(self):
        data = cards.card_sleep_recent(self.context, self.child, self.date)
        self.assertEqual(data["type"], "sleep")
        self.assertFalse(data["empty"])
        self.assertFalse(data["hide_empty"])
        self.assertEqual(data["sleeps"][0]["total"], timezone.timedelta(seconds=43200))
        self.assertEqual(data["sleeps"][0]["count"], 3)

        self.assertEqual(data["sleeps"][1]["total"], timezone.timedelta(seconds=30600))
        self.assertEqual(data["sleeps"][1]["count"], 1)

    def test_card_sleep_naps_day(self):
        data = cards.card_sleep_naps_day(self.context, self.child, self.date)
        self.assertEqual(data["type"], "sleep")
        self.assertFalse(data["empty"])
        self.assertFalse(data["hide_empty"])
        self.assertEqual(data["total"], timezone.timedelta(0, 7200))
        self.assertEqual(data["count"], 1)

    def test_card_statistics(self):
        data = cards.card_statistics(self.context, self.child)
        stats = [
            # Statistics date basis is not particularly strong to these diaper change
            # examples.
            # TODO: Improve testing of diaper change frequency statistics.
            {
                "type": "duration",
                "stat": 0.0,
                "title": "Diaper change frequency (past 3 days)",
            },
            {
                "type": "duration",
                "stat": 0.0,
                "title": "Diaper change frequency (past 2 weeks)",
            },
            {
                "title": "Diaper change frequency",
                "stat": timezone.timedelta(0, 44228, 571429),
                "type": "duration",
            },
            # Statistics date basis is not particularly strong to these feeding
            # examples.
            # TODO: Improve testing of feeding frequency statistics.
            {
                "type": "duration",
                "stat": 0.0,
                "title": "Feeding frequency (past 3 days)",
            },
            {
                "type": "duration",
                "stat": 0.0,
                "title": "Feeding frequency (past 2 weeks)",
            },
            {
                "type": "duration",
                "stat": timezone.timedelta(days=1, seconds=39780),
                "title": "Feeding frequency",
            },
            {
                "title": "Average nap duration",
                "stat": timezone.timedelta(0, 6300),
                "type": "duration",
            },
            {"title": "Average naps per day", "stat": 1.0, "type": "float"},
            {
                "title": "Average sleep duration",
                "stat": timezone.timedelta(0, 19800),
                "type": "duration",
            },
            {
                "title": "Average awake duration",
                "stat": timezone.timedelta(0, 18000),
                "type": "duration",
            },
            {"title": "Weight change per week", "stat": 1.0, "type": "float"},
            {"title": "Height change per week", "stat": 1.0, "type": "float"},
            {
                "title": "Head circumference change per week",
                "stat": 1.0,
                "type": "float",
            },
            {"title": "BMI change per week", "stat": 1.0, "type": "float"},
        ]

        self.assertEqual(data["stats"], stats)
        self.assertFalse(data["empty"])
        self.assertFalse(data["hide_empty"])

    def _statistics_context(self, combine_window):
        """
        Build a card_statistics context whose user has the given combine
        window configured. None leaves the setting at its disabled default.
        """
        request = MockUserRequest(get_user_model().objects.first())
        request.user.settings.statistics_combine_window = combine_window
        return {"request": request}

    def _stat(self, data, title):
        for item in data["stats"]:
            if item["title"] == title:
                return item["stat"]
        self.fail(f"no statistic titled {title!r} in {data['stats']!r}")

    def test_card_statistics_combine_feedings_within_window(self):
        """
        A bottle feeding followed shortly by a breastfeeding, then a feeding
        much later: the two close feedings are combined into one event, so
        the short interval is not counted and the average reflects the real
        gap between feedings.
        """
        models.Feeding.objects.all().delete()
        now = timezone.now()
        models.Feeding.objects.create(
            child=self.child,
            start=now - timezone.timedelta(hours=3),
            end=now - timezone.timedelta(hours=2, minutes=45),
            type="formula",
            method="bottle",
        )
        models.Feeding.objects.create(
            child=self.child,
            start=now - timezone.timedelta(hours=2, minutes=40),
            end=now - timezone.timedelta(hours=2, minutes=25),
            type="breast milk",
            method="left breast",
        )
        models.Feeding.objects.create(
            child=self.child,
            start=now - timezone.timedelta(hours=1),
            end=now - timezone.timedelta(minutes=45),
            type="formula",
            method="bottle",
        )

        # Without a combine window both intervals count: 5m + 85m over 2.
        data = cards.card_statistics(self.context, self.child)
        self.assertEqual(
            self._stat(data, "Feeding frequency"),
            timezone.timedelta(minutes=45),
        )

        # With a 15 minute window the 5m interval is combined away, leaving
        # only the 85m interval.
        context = self._statistics_context(timezone.timedelta(minutes=15))
        data = cards.card_statistics(context, self.child)
        self.assertEqual(
            self._stat(data, "Feeding frequency"),
            timezone.timedelta(minutes=85),
        )
        # Every instance is recent, so all timespans agree.
        self.assertEqual(
            self._stat(data, "Feeding frequency (past 3 days)"),
            timezone.timedelta(minutes=85),
        )
        self.assertEqual(
            self._stat(data, "Feeding frequency (past 2 weeks)"),
            timezone.timedelta(minutes=85),
        )

    def test_card_statistics_combine_feedings_beyond_window(self):
        """
        Feedings farther apart than the window are not combined.
        """
        models.Feeding.objects.all().delete()
        now = timezone.now()
        models.Feeding.objects.create(
            child=self.child,
            start=now - timezone.timedelta(hours=2),
            end=now - timezone.timedelta(hours=1, minutes=45),
            type="formula",
            method="bottle",
        )
        models.Feeding.objects.create(
            child=self.child,
            start=now - timezone.timedelta(hours=1),
            end=now - timezone.timedelta(minutes=45),
            type="formula",
            method="bottle",
        )

        context = self._statistics_context(timezone.timedelta(minutes=15))
        data = cards.card_statistics(context, self.child)
        # The 45m gap exceeds the window, so it is counted on its own.
        self.assertEqual(
            self._stat(data, "Feeding frequency"),
            timezone.timedelta(minutes=45),
        )

    def test_card_statistics_combine_feedings_boundary(self):
        """
        A feeding gap exactly equal to the window is within it and combined;
        a larger gap is counted. Mirrors the diaper-change boundary test on
        the feeding side of the same condition.
        """
        models.Feeding.objects.all().delete()
        now = timezone.now()
        # F1 ends 2h45m ago; F2 starts exactly 15m later -> combined.
        models.Feeding.objects.create(
            child=self.child,
            start=now - timezone.timedelta(hours=3),
            end=now - timezone.timedelta(hours=2, minutes=45),
            type="formula",
            method="bottle",
        )
        models.Feeding.objects.create(
            child=self.child,
            start=now - timezone.timedelta(hours=2, minutes=30),
            end=now - timezone.timedelta(hours=2, minutes=20),
            type="formula",
            method="bottle",
        )
        # F3 starts 80m after F2 ends -> counted.
        models.Feeding.objects.create(
            child=self.child,
            start=now - timezone.timedelta(hours=1),
            end=now - timezone.timedelta(minutes=50),
            type="formula",
            method="bottle",
        )

        context = self._statistics_context(timezone.timedelta(minutes=15))
        data = cards.card_statistics(context, self.child)
        # The exactly-15m interval is combined; the 80m interval counts.
        self.assertEqual(
            self._stat(data, "Feeding frequency"),
            timezone.timedelta(minutes=80),
        )

    def test_card_statistics_disabled_mode_counts_overlapping_feedings(self):
        """
        With combining disabled (the default), the statistics behave exactly
        as they did before this feature: even overlapping feedings contribute
        their non-positive interval to the average.
        """
        models.Feeding.objects.all().delete()
        now = timezone.now()
        # F2 starts before F1 ends, so the gap between them is negative.
        models.Feeding.objects.create(
            child=self.child,
            start=now - timezone.timedelta(hours=2),
            end=now - timezone.timedelta(hours=1, minutes=30),
            type="formula",
            method="bottle",
        )
        models.Feeding.objects.create(
            child=self.child,
            start=now - timezone.timedelta(hours=1, minutes=45),
            end=now - timezone.timedelta(hours=1, minutes=35),
            type="formula",
            method="bottle",
        )

        # self.context has no combine window (disabled = pre-feature).
        data = cards.card_statistics(self.context, self.child)
        # The negative interval is counted, exactly as before this feature.
        self.assertEqual(
            self._stat(data, "Feeding frequency"),
            timezone.timedelta(minutes=-15),
        )

    def test_card_statistics_combine_feedings_overlapping(self):
        """
        A feeding that starts before the previous one ends is within any
        window and is combined.
        """
        models.Feeding.objects.all().delete()
        now = timezone.now()
        models.Feeding.objects.create(
            child=self.child,
            start=now - timezone.timedelta(hours=2),
            end=now - timezone.timedelta(hours=1, minutes=30),
            type="breast milk",
            method="left breast",
        )
        models.Feeding.objects.create(
            child=self.child,
            start=now - timezone.timedelta(hours=1, minutes=45),
            end=now - timezone.timedelta(hours=1, minutes=35),
            type="formula",
            method="bottle",
        )

        context = self._statistics_context(timezone.timedelta(minutes=15))
        data = cards.card_statistics(context, self.child)
        # Both feedings form one session: no interval is counted.
        self.assertEqual(self._stat(data, "Feeding frequency"), 0.0)

    def test_card_statistics_combine_feedings_chained(self):
        """
        Combining is transitive: each feeding within the window of the
        previous one joins the same session.
        """
        models.Feeding.objects.all().delete()
        now = timezone.now()
        for minutes_ago in (180, 170, 160):
            models.Feeding.objects.create(
                child=self.child,
                start=now - timezone.timedelta(minutes=minutes_ago),
                end=now - timezone.timedelta(minutes=minutes_ago - 5),
                type="formula",
                method="bottle",
            )

        context = self._statistics_context(timezone.timedelta(minutes=15))
        data = cards.card_statistics(context, self.child)
        # All three feedings are one session: no interval is counted.
        self.assertEqual(self._stat(data, "Feeding frequency"), 0.0)

    def test_card_statistics_combine_feedings_nested_session(self):
        """
        A short feeding logged inside a longer one must not pull the session's
        reference end backward: the next feeding is measured from the
        session's LATEST end, so it is combined.
        """
        models.Feeding.objects.all().delete()
        base = timezone.make_aware(datetime.datetime(2020, 1, 1, 10, 0))
        # Breast 10:00-10:40; a bottle 10:05-10:10 nested inside it; then a
        # feeding at 10:50, which is 10m after the session's latest end (10:40).
        models.Feeding.objects.create(
            child=self.child,
            start=base,
            end=base + timezone.timedelta(minutes=40),
            type="breast milk",
            method="left breast",
        )
        models.Feeding.objects.create(
            child=self.child,
            start=base + timezone.timedelta(minutes=5),
            end=base + timezone.timedelta(minutes=10),
            type="formula",
            method="bottle",
        )
        models.Feeding.objects.create(
            child=self.child,
            start=base + timezone.timedelta(minutes=50),
            end=base + timezone.timedelta(minutes=55),
            type="formula",
            method="bottle",
        )
        # A far-later feeding so exactly one interval is counted.
        models.Feeding.objects.create(
            child=self.child,
            start=base + timezone.timedelta(hours=3),
            end=base + timezone.timedelta(hours=3, minutes=10),
            type="formula",
            method="bottle",
        )
        context = self._statistics_context(timezone.timedelta(minutes=15))
        data = cards.card_statistics(context, self.child)
        # The nested bottle and the 10:50 feeding combine with the breastfeed
        # (session end holds at 10:40, then 10:55); only the 13:00 feeding is
        # counted, 2h05m after the session end.
        self.assertEqual(
            self._stat(data, "Feeding frequency"),
            timezone.timedelta(hours=2, minutes=5),
        )

    def test_card_statistics_combine_feedings_fractional_gap_rounds_to_whole_hour(self):
        """
        A combined average whose true value sits half a microsecond below a
        whole hour must render as that hour, not the minute beneath it. The
        counted gaps (1h - 1µs) and (1h) average to exactly one hour under
        true division; the 5m gap inside the window is combined away first.
        """
        models.Feeding.objects.all().delete()
        base = timezone.make_aware(datetime.datetime(2020, 1, 1, 0, 0))
        # One-second feedings; the meaningful values are the gaps between
        # them: 5m (combined), 1h - 1µs (counted), 1h (counted).
        duration = timezone.timedelta(seconds=1)
        f1_start = base
        f1_end = f1_start + duration
        f2_start = f1_end + timezone.timedelta(minutes=5)
        f2_end = f2_start + duration
        f3_start = f2_end + timezone.timedelta(hours=1, microseconds=-1)
        f3_end = f3_start + duration
        f4_start = f3_end + timezone.timedelta(hours=1)
        f4_end = f4_start + duration
        for start, end in (
            (f1_start, f1_end),
            (f2_start, f2_end),
            (f3_start, f3_end),
            (f4_start, f4_end),
        ):
            models.Feeding.objects.create(
                child=self.child,
                start=start,
                end=end,
                type="formula",
                method="bottle",
            )

        context = self._statistics_context(timezone.timedelta(minutes=15))
        data = cards.card_statistics(context, self.child)
        # The 5m gap is combined away; the two counted gaps
        # ((1h - 1µs) + 1h) / 2 round to exactly one hour.
        self.assertEqual(
            self._stat(data, "Feeding frequency"),
            timezone.timedelta(hours=1),
        )

    def test_card_statistics_combine_feedings_dst_spring_forward(self):
        """
        A real 10-minute gap straddling the spring-forward change is 10
        minutes of elapsed time (combined under a 15m window), not the
        70-minute wall-clock difference a localized subtraction reports.
        """
        models.Feeding.objects.all().delete()
        utc = datetime.timezone.utc
        with timezone.override("America/New_York"):
            # 2020-03-08 spring forward: 02:00 EST -> 03:00 EDT at 07:00 UTC.
            models.Feeding.objects.create(
                child=self.child,
                start=datetime.datetime(2020, 3, 8, 6, 50, tzinfo=utc),
                end=datetime.datetime(2020, 3, 8, 6, 55, tzinfo=utc),
                type="formula",
                method="bottle",
            )
            models.Feeding.objects.create(
                child=self.child,
                start=datetime.datetime(2020, 3, 8, 7, 5, tzinfo=utc),
                end=datetime.datetime(2020, 3, 8, 7, 10, tzinfo=utc),
                type="formula",
                method="bottle",
            )
            context = self._statistics_context(timezone.timedelta(minutes=15))
            data = cards.card_statistics(context, self.child)
        # Elapsed gap = 06:55 -> 07:05 UTC = 10m -> combined.
        self.assertEqual(self._stat(data, "Feeding frequency"), 0.0)

    def test_card_statistics_combine_feedings_dst_fall_back(self):
        """
        A real 70-minute gap straddling the fall-back change is 70 minutes of
        elapsed time (NOT combined under a 15m window), not the 10-minute
        wall-clock difference a localized subtraction reports.
        """
        models.Feeding.objects.all().delete()
        utc = datetime.timezone.utc
        with timezone.override("America/New_York"):
            # 2020-11-01 fall back: 02:00 EDT -> 01:00 EST at 06:00 UTC.
            models.Feeding.objects.create(
                child=self.child,
                start=datetime.datetime(2020, 11, 1, 5, 30, tzinfo=utc),
                end=datetime.datetime(2020, 11, 1, 5, 35, tzinfo=utc),
                type="formula",
                method="bottle",
            )
            models.Feeding.objects.create(
                child=self.child,
                start=datetime.datetime(2020, 11, 1, 6, 45, tzinfo=utc),
                end=datetime.datetime(2020, 11, 1, 6, 50, tzinfo=utc),
                type="formula",
                method="bottle",
            )
            context = self._statistics_context(timezone.timedelta(minutes=15))
            data = cards.card_statistics(context, self.child)
        # Elapsed gap = 05:35 -> 06:45 UTC = 70m -> NOT combined.
        self.assertEqual(
            self._stat(data, "Feeding frequency"),
            timezone.timedelta(minutes=70),
        )

    def test_card_statistics_combine_diaper_changes_dst(self):
        """
        Diaper changes use the same UTC-based elapsed gap: a real 10-minute
        spring-forward pair is combined and a real 70-minute fall-back pair is
        not, regardless of the wall-clock difference across the change.
        """
        models.DiaperChange.objects.all().delete()
        utc = datetime.timezone.utc
        with timezone.override("America/New_York"):
            # Spring forward: 06:55 -> 07:05 UTC is a real 10m gap.
            models.DiaperChange.objects.create(
                child=self.child,
                time=datetime.datetime(2020, 3, 8, 6, 55, tzinfo=utc),
                wet=True,
                solid=False,
            )
            models.DiaperChange.objects.create(
                child=self.child,
                time=datetime.datetime(2020, 3, 8, 7, 5, tzinfo=utc),
                wet=True,
                solid=False,
            )
            context = self._statistics_context(timezone.timedelta(minutes=15))
            data = cards.card_statistics(context, self.child)
        self.assertEqual(self._stat(data, "Diaper change frequency"), 0.0)

        models.DiaperChange.objects.all().delete()
        with timezone.override("America/New_York"):
            # Fall back: 05:35 -> 06:45 UTC is a real 70m gap.
            models.DiaperChange.objects.create(
                child=self.child,
                time=datetime.datetime(2020, 11, 1, 5, 35, tzinfo=utc),
                wet=True,
                solid=False,
            )
            models.DiaperChange.objects.create(
                child=self.child,
                time=datetime.datetime(2020, 11, 1, 6, 45, tzinfo=utc),
                wet=True,
                solid=False,
            )
            context = self._statistics_context(timezone.timedelta(minutes=15))
            data = cards.card_statistics(context, self.child)
        self.assertEqual(
            self._stat(data, "Diaper change frequency"),
            timezone.timedelta(minutes=70),
        )

    def test_card_statistics_combine_diaper_changes_within_window(self):
        """
        Diaper changes within the window are combined into one event.
        """
        models.DiaperChange.objects.all().delete()
        now = timezone.now()
        models.DiaperChange.objects.create(
            child=self.child,
            time=now - timezone.timedelta(hours=3),
            wet=True,
            solid=False,
        )
        models.DiaperChange.objects.create(
            child=self.child,
            time=now - timezone.timedelta(hours=2, minutes=50),
            wet=True,
            solid=False,
        )
        models.DiaperChange.objects.create(
            child=self.child,
            time=now - timezone.timedelta(hours=2),
            wet=True,
            solid=False,
        )

        # Without a combine window both intervals count: 10m + 50m over 2.
        data = cards.card_statistics(self.context, self.child)
        self.assertEqual(
            self._stat(data, "Diaper change frequency"),
            timezone.timedelta(minutes=30),
        )

        # With a 15 minute window the 10m interval is combined away.
        context = self._statistics_context(timezone.timedelta(minutes=15))
        data = cards.card_statistics(context, self.child)
        self.assertEqual(
            self._stat(data, "Diaper change frequency"),
            timezone.timedelta(minutes=50),
        )

    def test_card_statistics_combine_diaper_changes_boundary(self):
        """
        A gap exactly equal to the window is within it and combined; a larger
        gap is counted. The companion test below pins the other side of the
        boundary (a gap one minute larger than the window).
        """
        models.DiaperChange.objects.all().delete()
        now = timezone.now()
        models.DiaperChange.objects.create(
            child=self.child,
            time=now - timezone.timedelta(hours=3),
            wet=True,
            solid=False,
        )
        models.DiaperChange.objects.create(
            child=self.child,
            time=now - timezone.timedelta(hours=2, minutes=45),
            wet=True,
            solid=False,
        )
        models.DiaperChange.objects.create(
            child=self.child,
            time=now - timezone.timedelta(hours=1, minutes=45),
            wet=True,
            solid=False,
        )

        context = self._statistics_context(timezone.timedelta(minutes=15))
        data = cards.card_statistics(context, self.child)
        # The exactly-15m interval is combined; the 60m interval counts.
        self.assertEqual(
            self._stat(data, "Diaper change frequency"),
            timezone.timedelta(minutes=60),
        )

    def test_card_statistics_combine_diaper_changes_just_beyond_window(self):
        """
        A gap one minute larger than the window is not combined.
        """
        models.DiaperChange.objects.all().delete()
        now = timezone.now()
        models.DiaperChange.objects.create(
            child=self.child,
            time=now - timezone.timedelta(hours=3),
            wet=True,
            solid=False,
        )
        models.DiaperChange.objects.create(
            child=self.child,
            time=now - timezone.timedelta(hours=2, minutes=44),
            wet=True,
            solid=False,
        )

        context = self._statistics_context(timezone.timedelta(minutes=15))
        data = cards.card_statistics(context, self.child)
        # The 16m gap exceeds the 15m window, so it is counted.
        self.assertEqual(
            self._stat(data, "Diaper change frequency"),
            timezone.timedelta(minutes=16),
        )

    def test_card_statistics_combine_timespan_interaction(self):
        """
        Combining interacts with the past-3-days filter: a short interval
        whose events fall inside the span is dropped even though the
        timespan would otherwise count it.
        """
        models.Feeding.objects.all().delete()
        now = timezone.now()
        # Two feedings 5m apart, placed a full day inside the past-3-days
        # span. Keeping them well clear of the boundary means the result does
        # not depend on the exact boundary instant, which shifts across a
        # daylight-saving change.
        pair_start = now - timezone.timedelta(days=2)
        models.Feeding.objects.create(
            child=self.child,
            start=pair_start,
            end=pair_start + timezone.timedelta(minutes=10),
            type="formula",
            method="bottle",
        )
        models.Feeding.objects.create(
            child=self.child,
            start=pair_start + timezone.timedelta(minutes=15),
            end=pair_start + timezone.timedelta(minutes=25),
            type="formula",
            method="bottle",
        )
        # A third feeding far later, so the remaining interval is large.
        models.Feeding.objects.create(
            child=self.child,
            start=now - timezone.timedelta(hours=2),
            end=now - timezone.timedelta(hours=1, minutes=50),
            type="formula",
            method="bottle",
        )

        # Without a window the 5m interval counts: (5m + 45h35m) / 2.
        data = cards.card_statistics(self.context, self.child)
        self.assertEqual(
            self._stat(data, "Feeding frequency (past 3 days)"),
            timezone.timedelta(hours=22, minutes=50),
        )

        # With a 15m window the 5m interval is combined away, leaving the
        # 45h35m interval alone.
        context = self._statistics_context(timezone.timedelta(minutes=15))
        data = cards.card_statistics(context, self.child)
        self.assertEqual(
            self._stat(data, "Feeding frequency (past 3 days)"),
            timezone.timedelta(hours=45, minutes=35),
        )

    def test_card_statistics_combine_window_disabled_by_default(self):
        """
        The setting defaults to disabled: every entry counts on its own.
        """
        request = MockUserRequest(get_user_model().objects.first())
        self.assertIsNone(request.user.settings.statistics_combine_window)
        self.assertIsNone(cards._combine_window({"request": request}))

    def test_weight_change_weekly_same_date_returns_none(self):
        models.Weight.objects.filter(child=self.child).delete()
        day = timezone.localtime().date()
        models.Weight.objects.create(child=self.child, weight=2490.0, date=day)
        models.Weight.objects.create(child=self.child, weight=2420.0, date=day)

        stats = cards._weight_statistics(self.child)
        self.assertIsNotNone(stats)
        self.assertIsNone(stats["change_weekly"])

    def test_weight_change_weekly_single_entry_returns_none(self):
        models.Weight.objects.filter(child=self.child).delete()
        models.Weight.objects.create(
            child=self.child,
            weight=2490.0,
            date=timezone.localtime().date(),
        )

        stats = cards._weight_statistics(self.child)
        self.assertIsNotNone(stats)
        self.assertIsNone(stats["change_weekly"])

    def test_weight_change_weekly_requires_one_week_span(self):
        """
        Dashboard weekly change must not project a full week from a short
        span between measurements (#587).
        """
        models.Weight.objects.filter(child=self.child).delete()
        day = timezone.localtime().date()

        models.Weight.objects.create(
            child=self.child, weight=2490.0, date=day - timezone.timedelta(days=1)
        )
        models.Weight.objects.create(child=self.child, weight=2420.0, date=day)

        stats = cards._weight_statistics(self.child)
        self.assertIsNotNone(stats)
        self.assertIsNone(stats["change_weekly"])

        models.Weight.objects.create(
            child=self.child, weight=2400.0, date=day + timezone.timedelta(days=7)
        )
        stats = cards._weight_statistics(self.child)
        # oldest 2490 -> newest 2400 over 8 days = -90g / (8/7) week
        self.assertIsNotNone(stats["change_weekly"])
        self.assertAlmostEqual(stats["change_weekly"], -90 / (8 / 7))

    def test_card_timer_list(self):
        user = get_user_model().objects.first()
        child = models.Child.objects.first()
        child_two = models.Child.objects.create(
            first_name="Child", last_name="Two", birth_date=timezone.localdate()
        )
        timers = {
            "no_child": models.Timer.objects.create(
                user=user, start=timezone.localtime() - timezone.timedelta(hours=3)
            ),
            "child": models.Timer.objects.create(
                user=user,
                child=child,
                start=timezone.localtime() - timezone.timedelta(hours=2),
            ),
            "child_two": models.Timer.objects.create(
                user=user,
                child=child_two,
                start=timezone.localtime() - timezone.timedelta(hours=1),
            ),
        }

        data = cards.card_timer_list(self.context)
        self.assertIsInstance(data["instances"][0], models.Timer)
        self.assertEqual(len(data["instances"]), 4)

        data = cards.card_timer_list(self.context, child)
        self.assertIsInstance(data["instances"][0], models.Timer)
        self.assertTrue(timers["no_child"] in data["instances"])
        self.assertTrue(timers["child"] in data["instances"])
        self.assertFalse(timers["child_two"] in data["instances"])

        data = cards.card_timer_list(self.context, child_two)
        self.assertIsInstance(data["instances"][0], models.Timer)
        self.assertTrue(timers["no_child"] in data["instances"])
        self.assertTrue(timers["child_two"] in data["instances"])
        self.assertFalse(timers["child"] in data["instances"])

    def test_card_tummytime_last(self):
        data = cards.card_tummytime_last(self.context, self.child)
        self.assertEqual(data["type"], "tummytime")
        self.assertFalse(data["empty"])
        self.assertFalse(data["hide_empty"])
        self.assertIsInstance(data["tummytime"], models.TummyTime)
        self.assertEqual(data["tummytime"], models.TummyTime.objects.first())

    def test_card_tummytime_day(self):
        data = cards.card_tummytime_day(self.context, self.child, self.date)
        self.assertEqual(data["type"], "tummytime")
        self.assertFalse(data["empty"])
        self.assertFalse(data["hide_empty"])
        self.assertIsInstance(data["instances"].first(), models.TummyTime)
        self.assertIsInstance(data["last"], models.TummyTime)
        stats = {"count": 3, "total": timezone.timedelta(0, 300)}
        self.assertEqual(data["stats"], stats)

    def test_card_notes_recent(self):
        data = cards.card_notes_recent(self.context, self.child)
        self.assertEqual(data["type"], "note")
        self.assertFalse(data["empty"])
        self.assertFalse(data["hide_empty"])
        self.assertIsInstance(data["notes"][0], models.Note)
        self.assertEqual(data["notes"][0], models.Note.objects.first())

    @mock.patch("dashboard.templatetags.cards.timezone")
    def test_card_notes_recent_filter_age(self, mocked_timezone):
        # The fixture note is dated 2017-11-18, so a "now" a week later leaves it
        # outside the window the dashboard_hide_age setting asks for.
        request = MockUserRequest(get_user_model().objects.first())
        request.user.settings.dashboard_hide_age = timezone.timedelta(days=1)
        context = {"request": request}
        now = timezone.localtime().strptime("2017-11-25", "%Y-%m-%d")
        mocked_timezone.localtime.return_value = timezone.make_aware(now)

        data = cards.card_notes_recent(context, self.child)
        self.assertTrue(data["empty"])
        self.assertEqual(data["notes"], [])
