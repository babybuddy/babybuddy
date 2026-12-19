# -*- coding: utf-8 -*-
import operator
import zoneinfo

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from django.utils.functional import lazy
from django.utils.text import format_lazy
from django.utils.translation import gettext_lazy as _
from django.utils.translation import ngettext_lazy

from rest_framework.authtoken.models import Token


class Settings(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    dashboard_refresh_rate = models.DurationField(
        verbose_name=_("Refresh rate"),
        help_text=_(
            "If supported by browser, the dashboard will only refresh when visible, and also when receiving focus."
        ),
        blank=True,
        null=True,
        default=timezone.timedelta(minutes=1),
        choices=[
            (None, _("disabled")),
            (
                timezone.timedelta(minutes=1),
                ngettext_lazy("%(minutes)d minute", "%(minutes)d minutes", 1)
                % {"minutes": 1},
            ),
            (
                timezone.timedelta(minutes=2),
                ngettext_lazy("%(minutes)d minute", "%(minutes)d minutes", 2)
                % {"minutes": 2},
            ),
            (
                timezone.timedelta(minutes=3),
                ngettext_lazy("%(minutes)d minute", "%(minutes)d minutes", 3)
                % {"minutes": 3},
            ),
            (
                timezone.timedelta(minutes=4),
                ngettext_lazy("%(minutes)d minute", "%(minutes)d minutes", 4)
                % {"minutes": 4},
            ),
            (
                timezone.timedelta(minutes=5),
                ngettext_lazy("%(minutes)d minute", "%(minutes)d minutes", 5)
                % {"minutes": 5},
            ),
            (
                timezone.timedelta(minutes=10),
                ngettext_lazy("%(minutes)d minute", "%(minutes)d minutes", 10)
                % {"minutes": 10},
            ),
            (
                timezone.timedelta(minutes=15),
                ngettext_lazy("%(minutes)d minute", "%(minutes)d minutes", 15)
                % {"minutes": 15},
            ),
            (
                timezone.timedelta(minutes=30),
                ngettext_lazy("%(minutes)d minute", "%(minutes)d minutes", 30)
                % {"minutes": 30},
            ),
        ],
    )
    dashboard_hide_empty = models.BooleanField(
        verbose_name=_("Hide Empty Dashboard Cards"), default=False, editable=True
    )
    dashboard_hide_age = models.DurationField(
        verbose_name=_("Hide data older than"),
        help_text=_(
            "This setting controls which data will be shown " "in the dashboard."
        ),
        blank=True,
        null=True,
        default=None,
        choices=[
            (None, _("show all data")),
            (
                timezone.timedelta(days=1),
                ngettext_lazy("%(days)d day", "%(days)d days", 1) % {"days": 1},
            ),
            (
                timezone.timedelta(days=2),
                ngettext_lazy("%(days)d day", "%(days)d days", 2) % {"days": 2},
            ),
            (
                timezone.timedelta(days=3),
                ngettext_lazy("%(days)d day", "%(days)d days", 3) % {"days": 3},
            ),
            (
                timezone.timedelta(weeks=1),
                ngettext_lazy("%(weeks)d week", "%(weeks)d weeks", 1) % {"weeks": 1},
            ),
            (
                timezone.timedelta(weeks=4),
                ngettext_lazy("%(weeks)d week", "%(weeks)d weeks", 4) % {"weeks": 4},
            ),
        ],
    )
    statistics_combine_window = models.DurationField(
        verbose_name=_("Statistics combine window"),
        help_text=_(
            "Feedings and diaper changes within this much time of each other "
            "are combined when calculating the average frequencies shown in "
            "the Statistics card, e.g. a bottle feeding followed shortly by "
            "a breastfeeding. Disabled by default: each entry counts on its "
            "own unless a window is chosen."
        ),
        blank=True,
        null=True,
        default=None,
        choices=[
            (None, _("disabled")),
            (
                timezone.timedelta(minutes=5),
                lazy(operator.mod, str)(
                    ngettext_lazy("%(minutes)d minute", "%(minutes)d minutes", 5),
                    {"minutes": 5},
                ),
            ),
            (
                timezone.timedelta(minutes=10),
                lazy(operator.mod, str)(
                    ngettext_lazy("%(minutes)d minute", "%(minutes)d minutes", 10),
                    {"minutes": 10},
                ),
            ),
            (
                timezone.timedelta(minutes=15),
                lazy(operator.mod, str)(
                    ngettext_lazy("%(minutes)d minute", "%(minutes)d minutes", 15),
                    {"minutes": 15},
                ),
            ),
            (
                timezone.timedelta(minutes=20),
                lazy(operator.mod, str)(
                    ngettext_lazy("%(minutes)d minute", "%(minutes)d minutes", 20),
                    {"minutes": 20},
                ),
            ),
            (
                timezone.timedelta(minutes=30),
                lazy(operator.mod, str)(
                    ngettext_lazy("%(minutes)d minute", "%(minutes)d minutes", 30),
                    {"minutes": 30},
                ),
            ),
            (
                timezone.timedelta(minutes=45),
                lazy(operator.mod, str)(
                    ngettext_lazy("%(minutes)d minute", "%(minutes)d minutes", 45),
                    {"minutes": 45},
                ),
            ),
            (
                timezone.timedelta(hours=1),
                lazy(operator.mod, str)(
                    ngettext_lazy("%(hours)d hour", "%(hours)d hours", 1),
                    {"hours": 1},
                ),
            ),
            (
                timezone.timedelta(hours=2),
                lazy(operator.mod, str)(
                    ngettext_lazy("%(hours)d hour", "%(hours)d hours", 2),
                    {"hours": 2},
                ),
            ),
        ],
    )
    language = models.CharField(
        choices=settings.LANGUAGES,
        default=settings.LANGUAGE_CODE,
        max_length=255,
        verbose_name=_("Language"),
    )
    timezone = models.CharField(
        choices=sorted(
            tuple(zip(zoneinfo.available_timezones(), zoneinfo.available_timezones()))
        ),
        default=timezone.get_default_timezone_name(),
        max_length=100,
        verbose_name=_("Timezone"),
    )
    pagination_count = models.PositiveIntegerField(
        choices=[
            (10, _("%(count)d Per Page") % {"count": 10}),
            (25, _("%(count)d Per Page") % {"count": 25}),
            (50, _("%(count)d Per Page") % {"count": 50}),
            (100, _("%(count)d Per Page") % {"count": 100}),
            (250, _("%(count)d Per Page") % {"count": 250}),
            (0, _("Show All")),
        ],
        default=25,
        verbose_name=_("Items Per Page"),
    )
    access_expires = models.DateTimeField(
        blank=True,
        null=True,
        help_text=_(
            "Optional. After this time the user can no longer sign in or use "
            "the API."
        ),
        verbose_name=_("Access expires"),
    )

    def __str__(self):
        return str(format_lazy(_("{user}'s Settings"), user=self.user))

    def api_key(self, reset=False):
        """
        Get or create an API key for the associated user.
        :param reset: If True, delete the existing key and create a new one.
        :return: The user's API key.
        """
        if reset:
            Token.objects.get(user=self.user).delete()
        return Token.objects.get_or_create(user=self.user)[0]

    @property
    def access_expired(self):
        return self.access_expires is not None and self.access_expires <= timezone.now()

    @property
    def dashboard_refresh_rate_milliseconds(self):
        """
        Convert seconds to milliseconds to be used in a Javascript setInterval
        function call.
        :return: the refresh rate in milliseconds or None.
        """
        if self.dashboard_refresh_rate:
            return self.dashboard_refresh_rate.seconds * 1000
        return None


def access_expired(user):
    """
    Check if a user's access has expired.
    :param user: The user to check.
    :return: True if the user has an access expiry time that has passed.
    """
    try:
        return user.settings.access_expired
    except Settings.DoesNotExist:
        return False


@receiver(post_save, sender=get_user_model())
def create_user_settings(sender, instance, created, **kwargs):
    if created:
        Settings.objects.create(user=instance)


@receiver(post_save, sender=get_user_model())
def save_user_settings(sender, instance, **kwargs):
    instance.settings.save()
