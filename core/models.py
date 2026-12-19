from core.diaper_brand_validation import validate_limits as validate_diaper_limits
from core.offline_models import OfflineOperation
from core.food_models import Food, FeedingFood
from core.diaper_inventory_tracking import DiaperInventoryTracking

# -*- coding: utf-8 -*-
import datetime
import json
import re

from core.breast_side_models import BreastSideMixin, normalize

from django.core.cache import cache
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models
from core.incident_models import Incident, IncidentType
from core.bath_models import Bath
from core.milestone_models import MilestoneAchievement, DevelopmentalMilestone
from django.db.models.functions import Lower
from django.urls import reverse
from django.utils import formats, timezone
from django.utils.safestring import mark_safe
from django.utils.text import format_lazy, slugify
from django.utils.translation import gettext_lazy as _
from taggit.managers import TaggableManager as TaggitTaggableManager
from taggit.models import GenericTaggedItemBase, TagBase

from babybuddy.site_settings import NapSettings, FeedingSettings
from core.note_attachments import NoteAttachment
from core.tag_categories import TagCategory
from core.utils import random_color, timezone_aware_duration


def validate_date(date, field_name):
    """
    Confirm that a date is not in the future.
    :param date: a timezone aware date instance.
    :param field_name: the name of the field being checked.
    :return:
    """
    if date and date > timezone.localdate():
        raise ValidationError(
            {field_name: _("Date can not be in the future.")}, code="date_invalid"
        )


def validate_duration(model, max_duration=datetime.timedelta(hours=24)):
    """
    Basic sanity checks for models with a duration
    :param model: a model instance with 'start' and 'end' attributes
    :param max_duration: maximum allowed duration between start and end time
    :return:
    """
    if model.start and model.end:
        # Compare and calculate in UTC to account for DST changes between dates.
        start = model.start.astimezone(datetime.timezone.utc)
        end = model.end.astimezone(datetime.timezone.utc)
        if start > end:
            raise ValidationError(
                _("Start time must come before end time."), code="end_before_start"
            )
        if end - start > max_duration:
            raise ValidationError(_("Duration too long."), code="max_duration")


def _format_dt(dt):
    return formats.date_format(timezone.localtime(dt), "SHORT_DATETIME_FORMAT")


def validate_unique_period(queryset, model):
    """
    Confirm that model's start and end date do not intersect with other
    instances.
    :param queryset: a queryset of instances to check against.
    :param model: a model instance with 'start' and 'end' attributes
    :return:
    """
    if model.id:
        queryset = queryset.exclude(id=model.id)
    if model.start and model.end:
        conflicting = queryset.filter(start__lt=model.end, end__gt=model.start).first()
        if conflicting:
            url = reverse(
                f"core:{conflicting.model_name}-update",
                args=[conflicting.id],
            )
            link = (
                f'<a href="{url}">{conflicting} '
                f"({_format_dt(conflicting.start)} - "
                f"{_format_dt(conflicting.end)})</a>"
            )
            raise ValidationError(
                mark_safe(
                    f'{_("Another entry intersects the specified time period.")} '
                    f'{_("Conflicting entry")}: {link}'
                ),
                code="period_intersection",
            )


def validate_time(time, field_name):
    """
    Confirm that a time is not in the future.
    :param time: a timezone aware datetime instance.
    :param field_name: the name of the field being checked.
    :return:
    """
    if time and time > timezone.localtime():
        raise ValidationError(
            {field_name: _("Date/time can not be in the future.")}, code="time_invalid"
        )


class Tag(TagBase):
    category = models.ForeignKey(
        TagCategory,
        verbose_name=_("Category"),
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="tags",
    )
    model_name = "tag"
    DARK_COLOR = "#101010"
    LIGHT_COLOR = "#EFEFEF"

    color = models.CharField(
        verbose_name=_("Color"),
        max_length=32,
        default=random_color,
        validators=[RegexValidator(r"^#[0-9a-fA-F]{6}$")],
    )
    last_used = models.DateTimeField(
        verbose_name=_("Last used"),
        default=timezone.now,
        blank=False,
    )

    class Meta:
        default_permissions = ("view", "add", "change", "delete")
        ordering = [Lower("name")]
        verbose_name = _("Tag")
        verbose_name_plural = _("Tags")

    @classmethod
    def check_assignment_permissions(cls, user, names, current=()):
        if set(names) == set(current):
            return
        if user is None or not user.has_perm("core.change_tag"):
            raise PermissionDenied(_("You do not have permission to change tags."))
        existing = cls.objects.filter(name__in=names).values_list("name", flat=True)
        if set(names) - set(existing) and not user.has_perm("core.add_tag"):
            raise PermissionDenied(_("You do not have permission to create tags."))

    @property
    def complementary_color(self):
        if not self.color:
            return self.DARK_COLOR

        r, g, b = [int(x, 16) for x in re.match("#(..)(..)(..)", self.color).groups()]
        yiq = ((r * 299) + (g * 587) + (b * 114)) // 1000
        if yiq >= 128:
            return self.DARK_COLOR
        else:
            return self.LIGHT_COLOR


class Tagged(GenericTaggedItemBase):
    tag = models.ForeignKey(
        Tag,
        verbose_name=_("Tag"),
        on_delete=models.CASCADE,
        related_name="%(app_label)s_%(class)s_items",
    )

    def save_base(self, *args, **kwargs):
        """
        Update last_used of the used tag, whenever it is used in a
        save-operation.
        """
        self.tag.last_used = timezone.now()
        self.tag.save()
        return super().save_base(*args, **kwargs)


class TaggableManager(TaggitTaggableManager):
    pass


class BMI(models.Model):
    model_name = "bmi"
    child = models.ForeignKey(
        "Child", on_delete=models.CASCADE, related_name="bmi", verbose_name=_("Child")
    )
    bmi = models.FloatField(blank=False, null=False, verbose_name=_("BMI"))
    date = models.DateField(
        blank=False, default=timezone.localdate, null=False, verbose_name=_("Date")
    )
    notes = models.TextField(blank=True, null=True, verbose_name=_("Notes"))
    tags = TaggableManager(blank=True, through=Tagged)

    objects = models.Manager()

    class Meta:
        default_permissions = ("view", "add", "change", "delete")
        ordering = ["-date", "-id"]
        verbose_name = _("BMI")
        verbose_name_plural = _("BMI")

    def __str__(self):
        return str(_("BMI"))

    def clean(self):
        validate_date(self.date, "date")


class Child(models.Model):
    diaper_brand = models.CharField(
        max_length=120,
        blank=True,
        default="",
        verbose_name=_("Diaper brand/model"),
        help_text=_("Optional. Use the weight ranges printed on your diaper package."),
    )
    diaper_size_limits = models.JSONField(
        default=dict, blank=True, validators=[validate_diaper_limits]
    )
    sex = models.CharField(
        max_length=4,
        blank=True,
        default="",
        verbose_name=_("Sex"),
        choices=[("", _("Not specified")), ("boy", _("Boy")), ("girl", _("Girl"))],
        help_text=_("Used to select WHO growth reference curves."),
    )
    diaper_daily_target = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        verbose_name=_("Diaper changes per day"),
        help_text=_(
            "The interval is 24 hours divided by this target. For example, 8 changes per day means 3 hours."
        ),
    )
    feeding_interval_minutes = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        verbose_name=_("Feeding interval (minutes)"),
        help_text=_(
            "Optional. The card turns yellow at 80% of this interval and red after it. Leave blank to disable."
        ),
    )
    diaper_interval_minutes = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        verbose_name=_("Diaper change interval (minutes)"),
        help_text=_(
            "The indicator turns yellow at 80% of this interval and red after it."
        ),
    )
    model_name = "child"
    first_name = models.CharField(max_length=255, verbose_name=_("First name"))
    last_name = models.CharField(
        blank=True, max_length=255, verbose_name=_("Last name")
    )
    birth_date = models.DateField(blank=False, null=False, verbose_name=_("Birth date"))
    birth_time = models.TimeField(blank=True, null=True, verbose_name=_("Birth time"))
    due_date = models.DateField(
        blank=True,
        null=True,
        verbose_name=_("Due date"),
        help_text=_(
            "Estimated due date. When set and later than the birth date (i.e. "
            "the child was born preterm), growth percentiles are plotted "
            "against corrected age."
        ),
    )
    slug = models.SlugField(
        allow_unicode=True,
        blank=False,
        editable=False,
        max_length=100,
        unique=True,
        verbose_name=_("Slug"),
    )
    picture = models.ImageField(
        blank=True, null=True, upload_to="child/picture/", verbose_name=_("Picture")
    )

    objects = models.Manager()

    cache_key_count = "core.child.count"

    class Meta:
        default_permissions = ("view", "add", "change", "delete")
        ordering = ["last_name", "first_name"]
        verbose_name = _("Child")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(feeding_interval_minutes__isnull=True)
                | models.Q(feeding_interval_minutes__gte=1),
                name="child_feeding_interval_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(diaper_interval_minutes__isnull=True)
                | models.Q(diaper_interval_minutes__gte=1),
                name="child_diaper_interval_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(diaper_daily_target__isnull=True)
                | models.Q(diaper_daily_target__gte=1),
                name="child_diaper_target_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(diaper_daily_target__isnull=True)
                | models.Q(diaper_interval_minutes__isnull=True),
                name="child_diaper_interval_or_target",
            ),
        ]
        verbose_name_plural = _("Children")

    def __str__(self):
        return self.name()

    def save(self, *args, **kwargs):
        self.slug = slugify(self, allow_unicode=True)
        super(Child, self).save(*args, **kwargs)
        cache.set(self.cache_key_count, Child.objects.count(), None)

    def delete(self, using=None, keep_parents=False):
        super(Child, self).delete(using, keep_parents)
        cache.set(self.cache_key_count, Child.objects.count(), None)

    def name(self, reverse=False):
        if not self.last_name:
            return self.first_name
        if reverse:
            return "{}, {}".format(self.last_name, self.first_name)
        return "{} {}".format(self.first_name, self.last_name)

    def birth_datetime(self):
        if self.birth_time:
            return timezone.make_aware(
                datetime.datetime.combine(self.birth_date, self.birth_time)
            )
        return self.birth_date

    @classmethod
    def count(cls):
        """Get a (cached) count of total number of Child instances."""
        return cache.get_or_set(cls.cache_key_count, Child.objects.count, None)


class DiaperChange(DiaperInventoryTracking, models.Model):
    inventory_stock = models.ForeignKey(
        "core.DiaperStock",
        null=True,
        blank=True,
        editable=False,
        on_delete=models.SET_NULL,
        related_name="changes",
    )
    model_name = "diaperchange"
    child = models.ForeignKey(
        "Child",
        on_delete=models.CASCADE,
        related_name="diaper_change",
        verbose_name=_("Child"),
    )
    time = models.DateTimeField(
        blank=False, default=timezone.localtime, null=False, verbose_name=_("Time")
    )
    wet = models.BooleanField(verbose_name=_("Wet"))
    solid = models.BooleanField(verbose_name=_("Solid"))
    reusable = models.BooleanField(_("Reusable diaper"), default=False)
    rash_cream = models.BooleanField(
        blank=True, null=True, verbose_name=_("Used diaper rash cream?")
    )
    rash_severity = models.CharField(
        max_length=8,
        blank=True,
        default="",
        choices=[
            ("mild", _("Mild")),
            ("moderate", _("Moderate")),
            ("severe", _("Severe")),
        ],
        verbose_name=_("Diaper rash"),
    )
    color = models.CharField(
        blank=True,
        choices=[
            ("black", _("Black")),
            ("brown", _("Brown")),
            ("gray", _("Gray")),
            ("green", _("Green")),
            ("orange", _("Orange")),
            ("red", _("Red")),
            ("white", _("White")),
            ("yellow", _("Yellow")),
        ],
        max_length=255,
        verbose_name=_("Color"),
    )
    amount = models.FloatField(blank=True, null=True, verbose_name=_("Amount"))
    notes = models.TextField(blank=True, null=True, verbose_name=_("Notes"))
    tags = TaggableManager(blank=True, through=Tagged)

    objects = models.Manager()

    class Meta:
        default_permissions = ("view", "add", "change", "delete")
        ordering = ["-time"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    rash_severity__in=("", "mild", "moderate", "severe")
                ),
                name="diaper_valid_rash_severity",
            )
        ]
        verbose_name = _("Diaper Change")
        verbose_name_plural = _("Diaper Changes")

    def __str__(self):
        return str(_("Diaper Change"))

    def attributes(self):
        attributes = []
        if self.wet:
            attributes.append(self._meta.get_field("wet").verbose_name)
        if self.solid:
            attributes.append(self._meta.get_field("solid").verbose_name)
        if self.color:
            attributes.append(self.get_color_display())
        return attributes

    def clean(self):
        validate_time(self.time, "time")


class Feeding(BreastSideMixin, models.Model):
    model_name = "feeding"
    child = models.ForeignKey(
        "Child",
        on_delete=models.CASCADE,
        related_name="feeding",
        verbose_name=_("Child"),
    )
    start = models.DateTimeField(
        blank=False,
        default=timezone.localtime,
        null=False,
        verbose_name=_("Start time"),
    )
    end = models.DateTimeField(
        blank=False,
        default=timezone.localtime,
        null=False,
        verbose_name=_("End time"),
    )
    duration = models.DurationField(
        editable=False, null=True, verbose_name=_("Duration")
    )
    type = models.CharField(
        choices=[
            ("breast milk", _("Breast milk")),
            ("formula", _("Formula")),
            ("fortified breast milk", _("Fortified breast milk")),
            ("solid food", _("Food")),
        ],
        max_length=255,
        verbose_name=_("Type"),
    )
    method = models.CharField(
        choices=[
            ("bottle", _("Bottle")),
            ("left breast", _("Left breast")),
            ("right breast", _("Right breast")),
            ("both breasts", _("Both breasts")),
            ("parent fed", _("Parent fed")),
            ("self fed", _("Self fed")),
        ],
        max_length=255,
        verbose_name=_("Method"),
    )
    last_breast = models.CharField(
        max_length=5,
        blank=True,
        null=True,
        default=None,
        choices=[("left", _("Left breast")), ("right", _("Right breast"))],
        verbose_name=_("Last breast"),
    )
    amount = models.FloatField(blank=True, null=True, verbose_name=_("Amount"))
    amount_kind = models.CharField(
        max_length=8,
        blank=True,
        default="",
        choices=[
            ("", _("Unit not specified")),
            ("volume", _("Volume")),
            ("weight", _("Weight")),
        ],
        verbose_name=_("Measurement type"),
    )
    foods = models.ManyToManyField(
        "core.Food", through="core.FeedingFood", blank=True, verbose_name=_("Foods")
    )
    notes = models.TextField(blank=True, null=True, verbose_name=_("Notes"))
    tags = TaggableManager(blank=True, through=Tagged)

    settings = FeedingSettings()

    objects = models.Manager()

    class Meta:
        default_permissions = ("view", "add", "change", "delete")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(last_breast__isnull=True)
                | models.Q(method="left breast", last_breast="left")
                | models.Q(method="right breast", last_breast="right")
                | models.Q(method="both breasts", last_breast__in=["left", "right"]),
                name="feeding_last_breast_matches_method",
            )
        ]
        ordering = ["-start"]
        verbose_name = _("Feeding")
        verbose_name_plural = _("Feedings")

    def __str__(self):
        return str(_("Feeding"))

    def save(self, *args, **kwargs):
        if self.start and self.end:
            self.duration = timezone_aware_duration(self.start, self.end)
        super(Feeding, self).save(*args, **kwargs)

    def clean(self):
        normalize(self)
        validate_time(self.start, "start")
        validate_duration(self)
        validate_unique_period(Feeding.objects.filter(child_id=self.child_id), self)


class HeadCircumference(models.Model):
    model_name = "head_circumference"
    child = models.ForeignKey(
        "Child",
        on_delete=models.CASCADE,
        related_name="head_circumference",
        verbose_name=_("Child"),
    )
    head_circumference = models.FloatField(
        blank=False, null=False, verbose_name=_("Head Circumference")
    )
    date = models.DateField(
        blank=False, default=timezone.localdate, null=False, verbose_name=_("Date")
    )
    unit = models.CharField(
        max_length=2,
        blank=True,
        default="",
        choices=[("", _("Unit not specified")), ("cm", "cm")],
        verbose_name=_("Stored unit"),
    )
    notes = models.TextField(blank=True, null=True, verbose_name=_("Notes"))
    tags = TaggableManager(blank=True, through=Tagged)

    objects = models.Manager()

    class Meta:
        default_permissions = ("view", "add", "change", "delete")
        ordering = ["-date", "-id"]
        verbose_name = _("Head Circumference")
        verbose_name_plural = _("Head Circumference")

    def __str__(self):
        return str(_("Head Circumference"))

    def clean(self):
        validate_date(self.date, "date")


class Height(models.Model):
    model_name = "height"
    child = models.ForeignKey(
        "Child",
        on_delete=models.CASCADE,
        related_name="height",
        verbose_name=_("Child"),
    )
    height = models.FloatField(blank=False, null=False, verbose_name=_("Height"))
    date = models.DateField(
        blank=False, default=timezone.localdate, null=False, verbose_name=_("Date")
    )
    unit = models.CharField(
        max_length=2,
        blank=True,
        default="",
        choices=[("", _("Unit not specified")), ("cm", "cm")],
        verbose_name=_("Stored unit"),
    )
    notes = models.TextField(blank=True, null=True, verbose_name=_("Notes"))
    tags = TaggableManager(blank=True, through=Tagged)

    objects = models.Manager()

    class Meta:
        default_permissions = ("view", "add", "change", "delete")
        ordering = ["-date", "-id"]
        verbose_name = _("Height")
        verbose_name_plural = _("Height")

    def __str__(self):
        return str(_("Height"))

    def clean(self):
        validate_date(self.date, "date")


class HeightPercentile(models.Model):
    model_name = "height percentile"
    age_in_days = models.DurationField(null=False)
    p3_height = models.FloatField(null=False)
    p15_height = models.FloatField(null=False)
    p50_height = models.FloatField(null=False)
    p85_height = models.FloatField(null=False)
    p97_height = models.FloatField(null=False)
    sex = models.CharField(
        null=False,
        max_length=255,
        choices=[
            ("girl", _("Girl")),
            ("boy", _("Boy")),
        ],
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["age_in_days", "sex"], name="unique_age_sex_height"
            )
        ]


class Note(models.Model):
    model_name = "note"
    child = models.ForeignKey(
        "Child", on_delete=models.CASCADE, related_name="note", verbose_name=_("Child")
    )
    note = models.TextField(verbose_name=_("Note"))
    time = models.DateTimeField(
        blank=False, default=timezone.localtime, verbose_name=_("Time")
    )
    image = models.ImageField(
        blank=True, null=True, upload_to="notes/images/", verbose_name=_("Image")
    )
    tags = TaggableManager(blank=True, through=Tagged)

    objects = models.Manager()

    class Meta:
        default_permissions = ("view", "add", "change", "delete")
        ordering = ["-time"]
        verbose_name = _("Note")
        verbose_name_plural = _("Notes")

    def __str__(self):
        return str(_("Note"))


class Pumping(BreastSideMixin, models.Model):
    model_name = "pumping"
    feeding = models.OneToOneField(
        "Feeding",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="milk_expression",
        verbose_name=_("Associated breastfeeding"),
    )
    expression_method = models.CharField(
        max_length=7,
        blank=True,
        default="",
        verbose_name=_("Expression method"),
        choices=[
            ("", _("Unknown")),
            ("active", _("Active expression")),
            ("passive", _("Passive expression")),
        ],
    )
    amount_unit = models.CharField(
        max_length=2,
        blank=True,
        default="",
        verbose_name=_("Amount unit"),
        choices=[("", _("Unit not specified")), ("ml", "mL")],
    )
    child = models.ForeignKey(
        "Child",
        on_delete=models.CASCADE,
        related_name="pumping",
        verbose_name=_("Child"),
    )
    start = models.DateTimeField(
        blank=False,
        default=timezone.localtime,
        null=False,
        verbose_name=_("Start time"),
    )
    end = models.DateTimeField(
        blank=False,
        default=timezone.localtime,
        null=False,
        verbose_name=_("End time"),
    )
    duration = models.DurationField(
        editable=False,
        null=True,
        verbose_name=_("Duration"),
    )
    amount = models.FloatField(blank=False, null=False, verbose_name=_("Amount"))
    left_amount = models.FloatField(
        blank=True, null=True, verbose_name=_("Left breast amount")
    )
    right_amount = models.FloatField(
        blank=True, null=True, verbose_name=_("Right breast amount")
    )
    notes = models.TextField(blank=True, null=True, verbose_name=_("Notes"))
    tags = TaggableManager(blank=True, through=Tagged)

    objects = models.Manager()

    class Meta:
        default_permissions = ("view", "add", "change", "delete")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(left_amount__isnull=True, right_amount__isnull=True)
                | models.Q(
                    left_amount__isnull=False,
                    right_amount__isnull=False,
                    left_amount__gte=0,
                    right_amount__gte=0,
                    amount__gt=0,
                    amount=models.F("left_amount") + models.F("right_amount"),
                ),
                name="pumping_breast_amounts_match_total",
            )
        ]
        ordering = ["-start"]
        verbose_name = _("Pumping")
        verbose_name_plural = _("Pumping")

    def __str__(self):
        return str(_("Pumping"))

    def save(self, *args, **kwargs):
        from core.simultaneous_pumping_service import validate_linked_pumping

        validate_linked_pumping(self)
        if self.start and self.end:
            self.duration = timezone_aware_duration(self.start, self.end)
        super(Pumping, self).save(*args, **kwargs)

    def clean(self):
        normalize(self)
        validate_time(self.start, "start")
        validate_duration(self)
        from core.simultaneous_pumping_service import validate_linked_pumping

        validate_linked_pumping(self)
        validate_unique_period(Pumping.objects.filter(child_id=self.child_id), self)


class Sleep(models.Model):
    model_name = "sleep"
    child = models.ForeignKey(
        "Child", on_delete=models.CASCADE, related_name="sleep", verbose_name=_("Child")
    )
    start = models.DateTimeField(
        blank=False,
        default=timezone.localtime,
        null=False,
        verbose_name=_("Start time"),
    )
    end = models.DateTimeField(
        blank=False, default=timezone.localtime, null=False, verbose_name=_("End time")
    )
    nap = models.BooleanField(null=False, blank=True, verbose_name=_("Nap"))
    duration = models.DurationField(
        editable=False, null=True, verbose_name=_("Duration")
    )
    notes = models.TextField(blank=True, null=True, verbose_name=_("Notes"))
    tags = TaggableManager(blank=True, through=Tagged)

    objects = models.Manager()
    settings = NapSettings(_("Nap settings"))

    class Meta:
        default_permissions = ("view", "add", "change", "delete")
        ordering = ["-start"]
        verbose_name = _("Sleep")
        verbose_name_plural = _("Sleep")

    def __str__(self):
        return str(_("Sleep"))

    def save(self, *args, **kwargs):
        if self.nap is None:
            self.nap = (
                Sleep.settings.nap_start_min
                <= timezone.localtime(self.start).time()
                <= Sleep.settings.nap_start_max
            )
        if self.start and self.end:
            self.duration = timezone_aware_duration(self.start, self.end)
        super(Sleep, self).save(*args, **kwargs)

    def clean(self):
        validate_time(self.start, "start")
        validate_time(self.end, "end")
        validate_duration(self)
        validate_unique_period(Sleep.objects.filter(child_id=self.child_id), self)


class Temperature(models.Model):
    model_name = "temperature"
    child = models.ForeignKey(
        "Child",
        on_delete=models.CASCADE,
        related_name="temperature",
        verbose_name=_("Child"),
    )
    temperature = models.FloatField(
        blank=False, null=False, verbose_name=_("Temperature")
    )
    time = models.DateTimeField(
        blank=False, default=timezone.localtime, null=False, verbose_name=_("Time")
    )
    unit = models.CharField(
        max_length=2,
        blank=True,
        default="",
        choices=[("", _("Unit not specified")), ("K", "K")],
        verbose_name=_("Stored unit"),
    )
    notes = models.TextField(blank=True, null=True, verbose_name=_("Notes"))
    tags = TaggableManager(blank=True, through=Tagged)

    objects = models.Manager()

    class Meta:
        default_permissions = ("view", "add", "change", "delete")
        ordering = ["-time"]
        verbose_name = _("Temperature")
        verbose_name_plural = _("Temperature")

    def __str__(self):
        return str(_("Temperature"))

    def clean(self):
        validate_time(self.time, "time")


class Timer(models.Model):
    model_name = "timer"
    child = models.ForeignKey(
        "Child",
        blank=True,
        null=True,
        on_delete=models.CASCADE,
        related_name="timers",
        verbose_name=_("Child"),
    )
    name = models.CharField(
        blank=True, max_length=255, null=True, verbose_name=_("Name")
    )
    start = models.DateTimeField(
        default=timezone.now, blank=False, verbose_name=_("Start time")
    )
    active = models.BooleanField(default=True, editable=False, verbose_name=_("Active"))
    user = models.ForeignKey(
        "auth.User",
        on_delete=models.CASCADE,
        related_name="timers",
        verbose_name=_("User"),
    )

    objects = models.Manager()

    class Meta:
        default_permissions = ("view", "add", "change", "delete")
        ordering = ["-start"]
        verbose_name = _("Timer")
        verbose_name_plural = _("Timers")

    def __str__(self):
        return self.name or str(format_lazy(_("Timer #{id}"), id=self.id))

    @property
    def title_with_child(self):
        """Get Timer title with child name in parenthesis."""
        title = str(self)
        # Only actually add the name if there is more than one Child instance.
        if title and self.child and Child.count() > 1:
            title = format_lazy("{title} ({child})", title=title, child=self.child)
        return title

    @property
    def user_username(self):
        """Get Timer user's name with a preference for the full name."""
        if self.user.get_full_name():
            return self.user.get_full_name()
        return self.user.get_username()

    def duration(self):
        return timezone.now() - self.start

    def restart(self):
        """Restart the timer."""
        self.start = timezone.now()
        self.save()

    def stop(self):
        """Stop (delete) the timer."""
        self.delete()

    def can_be_consumed_by(self, user):
        """
        Check if a user may convert the timer into an entry. Doing so deletes the
        timer, so it requires `core.delete_timer` unless the user owns the timer.
        """
        return self.user_id == user.pk or user.has_perm("core.delete_timer")

    def save(self, *args, **kwargs):
        self.name = self.name or None
        super(Timer, self).save(*args, **kwargs)

    def clean(self):
        validate_time(self.start, "start")


class TummyTime(models.Model):
    model_name = "tummytime"
    child = models.ForeignKey(
        "Child",
        on_delete=models.CASCADE,
        related_name="tummy_time",
        verbose_name=_("Child"),
    )
    start = models.DateTimeField(
        blank=False,
        default=timezone.localtime,
        null=False,
        verbose_name=_("Start time"),
    )
    end = models.DateTimeField(
        blank=False, default=timezone.localtime, null=False, verbose_name=_("End time")
    )
    duration = models.DurationField(
        editable=False, null=True, verbose_name=_("Duration")
    )
    milestone = models.CharField(
        blank=True, max_length=255, verbose_name=_("Milestone")
    )
    notes = models.TextField(blank=True, null=True, verbose_name=_("Notes"))
    tags = TaggableManager(blank=True, through=Tagged)

    objects = models.Manager()

    class Meta:
        default_permissions = ("view", "add", "change", "delete")
        ordering = ["-start"]
        verbose_name = _("Tummy Time")
        verbose_name_plural = _("Tummy Time")

    def __str__(self):
        return str(_("Tummy Time"))

    def save(self, *args, **kwargs):
        if self.start and self.end:
            self.duration = timezone_aware_duration(self.start, self.end)
        super(TummyTime, self).save(*args, **kwargs)

    def clean(self):
        validate_time(self.start, "start")
        validate_time(self.end, "end")
        validate_duration(self)
        validate_unique_period(TummyTime.objects.filter(child_id=self.child_id), self)


class Weight(models.Model):
    model_name = "weight"
    child = models.ForeignKey(
        "Child",
        on_delete=models.CASCADE,
        related_name="weight",
        verbose_name=_("Child"),
    )
    weight = models.FloatField(blank=False, null=False, verbose_name=_("Weight"))
    date = models.DateField(
        blank=False, default=timezone.localdate, null=False, verbose_name=_("Date")
    )
    measured_time = models.TimeField(
        blank=True,
        null=True,
        verbose_name=_("Measurement time"),
        help_text=_("Optional. Leave blank if the time is unknown."),
    )
    unit = models.CharField(
        max_length=2,
        blank=True,
        default="",
        choices=[("", _("Unit not specified")), ("kg", "kg")],
        verbose_name=_("Stored unit"),
    )
    notes = models.TextField(blank=True, null=True, verbose_name=_("Notes"))
    tags = TaggableManager(blank=True, through=Tagged)

    objects = models.Manager()

    class Meta:
        default_permissions = ("view", "add", "change", "delete")
        ordering = ["-date", "-id"]
        verbose_name = _("Weight")
        verbose_name_plural = _("Weight")

    def __str__(self):
        return str(_("Weight"))

    def clean(self):
        validate_date(self.date, "date")


class Medication(models.Model):
    model_name = "medication"

    child = models.ForeignKey(
        "Child",
        on_delete=models.CASCADE,
        related_name="medication",
        verbose_name=_("Child"),
        blank=False,
        null=False,
    )
    name = models.CharField(
        max_length=255,
        blank=False,
        null=False,
        verbose_name=_("Medication Name"),
        help_text=_("Name of the medication administered"),
        db_index=True,
    )
    dosage = models.FloatField(
        blank=True,
        null=True,
        verbose_name=_("Dosage"),
        help_text=_("Amount of medication given"),
    )
    dosage_unit = models.CharField(
        max_length=20,
        choices=[
            ("mg", _("MG")),
            ("ml", _("ML")),
            ("tablets", _("Tablets")),
            ("drops", _("Drops")),
        ],
        blank=True,
        null=False,
        default="",
        verbose_name=_("Dosage Unit"),
    )
    time = models.DateTimeField(
        blank=False,
        default=timezone.localtime,
        null=False,
        verbose_name=_("Time Taken"),
        db_index=True,
    )
    next_dose_interval = models.DurationField(
        blank=True,
        null=True,
        verbose_name=_("Next Dose Interval"),
        help_text=_("Time until next dose can be given"),
    )
    notes = models.TextField(blank=True, null=True, verbose_name=_("Notes"))
    tags = TaggableManager(blank=True, through=Tagged)

    objects = models.Manager()

    class Meta:
        ordering = ["-time"]
        verbose_name = _("Medication")
        verbose_name_plural = _("Medications")
        default_permissions = ("view", "add", "change", "delete")

    @property
    def next_dose_time(self):
        """
        Calculate when the next dose can be given based on the time this dose
        was administered and the configured interval.
        :returns: a DateTime instance or None if no interval is set.
        """
        if self.next_dose_interval:
            return self.time + self.next_dose_interval
        return None

    @property
    def next_dose_ready(self):
        """
        Whether the next dose can be given (current time >= next_dose_time).
        :returns: True if next dose is ready, False otherwise, None if no interval set.
        """
        if self.next_dose_time:
            return timezone.now() >= self.next_dose_time
        return None

    def clean(self):
        validate_time(self.time, "time")

    def __str__(self):
        return str(_("Medication"))


class WeightPercentile(models.Model):
    model_name = "weight percentile"
    age_in_days = models.DurationField(null=False)
    p3_weight = models.FloatField(null=False)
    p15_weight = models.FloatField(null=False)
    p50_weight = models.FloatField(null=False)
    p85_weight = models.FloatField(null=False)
    p97_weight = models.FloatField(null=False)
    sex = models.CharField(
        null=False,
        max_length=255,
        choices=[
            ("girl", _("Girl")),
            ("boy", _("Boy")),
        ],
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["age_in_days", "sex"], name="unique_age_sex"
            )
        ]

    def __str__(self):
        return f"Sex: {self.sex}, Age: {self.age_in_days} days, p3: {self.p3_weight} kg, p15: {self.p15_weight} kg, p50: {self.p50_weight} kg, p85: {self.p85_weight} kg, p97: {self.p97_weight} kg"


class AppData(models.Model):
    """
    A value an application keeps about a child for itself.

    Settings that an application shares between the devices it runs on -- a
    schedule, a preference -- are not something that happened to a child. Kept
    as a note, they would show up wherever notes do. These are reachable
    through the API and the admin area and are shown nowhere else.

    Each application writes under its own ``app`` name, and a ``key`` holds
    one value for one child. Baby Buddy does not look inside the value.
    """

    model_name = "app_data"
    child = models.ForeignKey(
        "Child",
        on_delete=models.CASCADE,
        related_name="app_data",
        verbose_name=_("Child"),
    )
    app = models.SlugField(
        max_length=100,
        verbose_name=_("App"),
        help_text=_('The application the value belongs to, e.g. "my-app".'),
    )
    key = models.SlugField(max_length=255, verbose_name=_("Key"))
    # `blank` lets an empty object or list be stored; clean() still refuses null.
    value = models.JSONField(
        blank=True,
        verbose_name=_("Value"),
        help_text=_("Any JSON value of up to 64 KiB."),
    )
    created = models.DateTimeField(auto_now_add=True, verbose_name=_("Created"))
    updated = models.DateTimeField(auto_now=True, verbose_name=_("Updated"))

    objects = models.Manager()

    #: The largest value accepted, in bytes of compact UTF-8 JSON. This is a
    #: place for settings rather than for files or history.
    max_value_size = 64 * 1024

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["child", "app", "key"], name="unique_app_data_key"
            )
        ]
        default_permissions = ("view", "add", "change", "delete")
        ordering = ["child", "app", "key"]
        verbose_name = _("App data")
        verbose_name_plural = _("App data")

    def __str__(self):
        return "{}: {}".format(self.app, self.key)

    def clean(self):
        if self.value is None:
            raise ValidationError(
                {
                    "value": ValidationError(
                        _("This field may not be null."), code="null"
                    )
                }
            )
        encoded = json.dumps(self.value, ensure_ascii=False, separators=(",", ":"))
        try:
            size = len(encoded.encode("utf-8"))
        except UnicodeEncodeError:
            raise ValidationError(
                {
                    "value": ValidationError(
                        _("Value must contain valid Unicode."), code="invalid"
                    )
                }
            )
        if size > self.max_value_size:
            raise ValidationError(
                {
                    "value": ValidationError(
                        _(
                            "Value is %(size)s bytes as JSON. The limit is "
                            "%(limit)s bytes."
                        ),
                        code="max_size",
                        params={"size": size, "limit": self.max_value_size},
                    )
                }
            )


from core.change_models import CareChangeRevision

from core.diaper_inventory_models import (
    DiaperProfile,
    DiaperSizeHistory,
    DiaperStock,
    DiaperStockMovement,
    DiaperInventoryAlert,
)
