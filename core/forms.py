from core.diaper_brand_forms import DiaperBrandFields
from core.simultaneous_pumping_forms import SimultaneousPumpingFields
from core.food_forms import FoodFields
from core.feeding_quantity_forms import FeedingQuantityFields

# -*- coding: utf-8 -*-
from django import forms
from django.forms import widgets
from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from taggit.forms import TagField, TagWidgetMixin

from babybuddy.widgets import DateInput, DateTimeInput, TimeInput
from core.breast_side_forms import PumpingFields, FeedingFields
from core.measurement_forms import MeasurementFields
from core.child_interval_forms import ChildIntervalFields
from core import models
from core.models import Timer
from core.widgets import TagsEditor, ChildRadioSelect, PillRadioSelect


def set_initial_values(kwargs, form_type):
    """
    Sets initial value for add forms based on provided kwargs.

    :param kwargs: Keyword arguments.
    :param form_type: Class of the type of form being initialized.
    :return: Keyword arguments with updated "initial" values.
    """

    # Never update initial values for existing instance (e.g. edit operation).
    if kwargs.get("instance", None):
        kwargs.pop("child", None)
        kwargs.pop("timer", None)
        return kwargs

    # Add the "initial" kwarg if it does not already exist.
    if not kwargs.get("initial"):
        kwargs.update(initial={})

    # Set Child based on `child` kwarg or single Chile database.
    child_slug = kwargs.get("child", None)
    if child_slug:
        kwargs["initial"].update(
            {
                "child": models.Child.objects.filter(slug=child_slug).first(),
            }
        )
    elif models.Child.count() == 1:
        kwargs["initial"].update({"child": models.Child.objects.first()})

    # Set start and end time based on Timer from `timer` kwarg.
    timer_id = kwargs.get("timer", None)
    if timer_id:
        try:
            timer = models.Timer.objects.get(id=timer_id)
            kwargs["initial"].update(
                {"timer": timer, "start": timer.start, "end": timezone.now()}
            )
        except (Timer.DoesNotExist, ValueError, TypeError, OverflowError):
            pass

    # Set type and method values for Feeding instance based on last feed.
    if form_type == FeedingForm and "child" in kwargs["initial"]:
        last_feeding = (
            models.Feeding.objects.filter(child=kwargs["initial"]["child"])
            .order_by("end")
            .last()
        )
        if last_feeding:
            last_method = last_feeding.method
            last_feed_args = {"type": last_feeding.type}
            if last_method not in ["left breast", "right breast"]:
                last_feed_args["method"] = last_method
            kwargs["initial"].update(last_feed_args)

    # Set default "nap" value for Sleep instances.
    if form_type == SleepForm and "nap" not in kwargs["initial"]:
        try:
            start = timezone.localtime(kwargs["initial"]["start"]).time()
        except KeyError:
            start = timezone.localtime().time()
        nap = (
            models.Sleep.settings.nap_start_min
            <= start
            <= models.Sleep.settings.nap_start_max
        )
        kwargs["initial"].update({"nap": nap})

    # Remove custom kwargs, so they do not interfere with `super` calls.
    for key in ["child", "timer"]:
        try:
            kwargs.pop(key)
        except KeyError:
            pass

    return kwargs


class CoreModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user", getattr(self, "user", None))
        # Set `timer_id` so the Timer can be consumed only after a successful save.
        self.timer_id = kwargs.get("timer", None)
        kwargs = set_initial_values(kwargs, type(self))
        super(CoreModelForm, self).__init__(*args, **kwargs)
        self.add_timer_field()

    def add_timer_field(self):
        """
        Add a read-only field with the name of the Timer being stopped.

        The form is usually opened from a Timer, so showing which Timer the
        entry belongs to makes it possible to identify the timer after the
        fact. The Timer is only a source of initial values, so the field is
        disabled and not used when the form is saved.
        """
        if not self.timer_id:
            return

        try:
            timer = models.Timer.objects.filter(id=self.timer_id).first()
        except (ValueError, TypeError, OverflowError):
            return

        if not timer:
            return

        self.fields["timer"] = forms.CharField(
            label=_("Timer"),
            required=False,
            disabled=True,
        )
        self.initial["timer"] = timer.title_with_child
        self.fields = self.move_after(self.fields, "timer", "child")

        if hasattr(self, "fieldsets"):
            self.fieldsets = [
                {
                    **fieldset,
                    "fields": self.move_after(fieldset["fields"], "timer", "child"),
                }
                for fieldset in self.fieldsets
            ]

    @staticmethod
    def move_after(fields, item, anchor):
        """Return the fields with `item` placed directly after `anchor`."""
        if item == anchor or anchor not in fields:
            return fields

        if isinstance(fields, dict):
            if item not in fields:
                return fields

            items = list(fields.items())
            entry = items.pop([key for key, _ in items].index(item))
            items.insert([key for key, _ in items].index(anchor) + 1, entry)
            return dict(items)

        fields = list(fields)
        if item in fields:
            fields.remove(item)
        fields.insert(fields.index(anchor) + 1, item)
        return fields

    def clean(self):
        cleaned_data = super().clean()
        if self.timer_id is not None:
            try:
                timer = models.Timer.objects.get(pk=self.timer_id)
            except (Timer.DoesNotExist, ValueError, TypeError, OverflowError):
                raise forms.ValidationError(_("This timer does not exist."))
            if self.user is None or not timer.can_be_consumed_by(self.user):
                raise PermissionDenied(
                    _("You do not have permission to consume timers.")
                )
        return cleaned_data

    @transaction.atomic
    def save(self, commit=True):
        instance = super().save(commit=False)
        if commit:
            timer = None
            if self.timer_id is not None:
                # Lock until the entry and its tags have been saved successfully.
                timer = (
                    models.Timer.objects.select_for_update()
                    .filter(pk=self.timer_id)
                    .first()
                )
                if timer is None:
                    raise forms.ValidationError(_("This timer no longer exists."))
                # The timer may have changed owner since validation.
                if self.user is None or not timer.can_be_consumed_by(self.user):
                    raise PermissionDenied(
                        _("You do not have permission to consume timers.")
                    )
            instance.save()
            self.save_m2m()
            if timer is not None:
                timer.stop()
        return instance

    @property
    def hydrated_fielsets(self):
        # for some reason self.fields returns defintions and not bound fields
        # so until i figure out a better way we can just create a dict here
        # https://github.com/django/django/blob/main/django/forms/forms.py#L52

        bound_field_dict = {}
        for field in self:
            bound_field_dict[field.name] = field

        hydrated_fieldsets = []

        for fieldset in self.fieldsets:
            hyrdrated_fieldset = {
                "layout": fieldset.get("layout", "default"),
                "layout_attrs": fieldset.get("layout_attrs", {}),
                "fields": [],
            }
            for field_name in fieldset["fields"]:
                hyrdrated_fieldset["fields"].append(bound_field_dict[field_name])

            hydrated_fieldsets.append(hyrdrated_fieldset)

        return hydrated_fieldsets


class HiddenTagWidget(TagWidgetMixin, forms.HiddenInput):
    """Hidden tag input that still renders tag names instead of object reprs."""


class TaggableModelForm(forms.ModelForm):
    tags = TagField(
        label=_("Tags"),
        widget=TagsEditor,
        required=False,
        strip=True,
        help_text=_(
            "Click on the tags to add (+) or remove (-) tags or use the text editor to create new tags."
        ),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.user is None or not self.user.has_perm("core.change_tag"):
            # Without `change_tag` the field stays in the form (the layout and
            # the preserved value depend on it) but is only a carrier for the
            # current tag names, which `clean_tags` accepts unchanged.
            self.fields["tags"].widget = HiddenTagWidget()
            self.fields["tags"].help_text = None

    def clean_tags(self):
        current = list(self.instance.tags.names()) if self.instance.pk else []
        if self.add_prefix("tags") not in self.data:
            return current
        tags = self.cleaned_data["tags"]
        models.Tag.check_assignment_permissions(self.user, tags, current)
        return tags


class BMIForm(CoreModelForm, TaggableModelForm):
    fieldsets = [
        {
            "fields": ["child", "bmi", "date"],
            "layout": "required",
        },
        {"fields": ["notes", "tags"], "layout": "advanced"},
    ]

    class Meta:
        model = models.BMI
        fields = ["child", "bmi", "date", "notes", "tags"]
        widgets = {
            "child": ChildRadioSelect,
            "date": DateInput(),
            "notes": forms.Textarea(attrs={"rows": 5}),
        }


class BottleFeedingForm(FeedingQuantityFields, CoreModelForm, TaggableModelForm):
    fieldsets = [
        {
            "fields": ["child", "type", "start", "amount_unit", "amount"],
            "layout": "required",
        },
        {"fields": ["notes", "tags"], "layout": "advanced"},
    ]

    def clean(self):
        cleaned_data = super().clean()
        if "start" in cleaned_data:
            self.instance.end = cleaned_data["start"]
        return cleaned_data

    def save(self, commit=True):
        self.instance.method = "bottle"
        self.instance.end = self.instance.start
        return super().save(commit=commit)

    class Meta:
        model = models.Feeding
        fields = ["child", "start", "type", "amount", "amount_kind", "notes", "tags"]
        widgets = {
            "child": ChildRadioSelect,
            "start": DateTimeInput(),
            "type": PillRadioSelect(),
            "notes": forms.Textarea(attrs={"rows": 5}),
        }


class ChildForm(DiaperBrandFields, ChildIntervalFields, forms.ModelForm):
    class Meta:
        model = models.Child
        fields = [
            "first_name",
            "last_name",
            "sex",
            "birth_date",
            "birth_time",
            "due_date",
            "feeding_interval_minutes",
            "diaper_interval_mode",
            "diaper_interval_minutes",
            "diaper_daily_target",
            "diaper_limit_mode",
            "diaper_brand",
        ]
        if settings.BABY_BUDDY["ALLOW_UPLOADS"]:
            fields.append("picture")
        widgets = {
            "sex": PillRadioSelect(),
            "birth_date": DateInput(),
            "birth_time": TimeInput(),
            "due_date": DateInput(),
        }


class ChildDeleteForm(forms.ModelForm):
    confirm_name = forms.CharField(max_length=511)

    class Meta:
        model = models.Child
        fields = []

    def clean_confirm_name(self):
        confirm_name = self.cleaned_data["confirm_name"]
        if confirm_name != str(self.instance):
            raise forms.ValidationError(
                _("Name does not match child name."), code="confirm_mismatch"
            )
        return confirm_name

    def save(self, commit=True):
        instance = self.instance
        self.instance.delete()
        return instance


from core.diaper_care_forms import DiaperCareFields


class DiaperChangeForm(DiaperCareFields, CoreModelForm, TaggableModelForm):
    fieldsets = [
        {"fields": ["child", "time"], "layout": "required"},
        {
            "fields": ["wet", "solid"],
            "layout": "choices",
            "layout_attrs": {"label": "Contents"},
        },
        {"fields": ["color", "amount", "reusable", "rash_cream", "rash_severity"]},
        {"layout": "advanced", "fields": ["notes", "tags"]},
    ]

    class Meta:
        model = models.DiaperChange
        fields = [
            "child",
            "time",
            "wet",
            "solid",
            "color",
            "amount",
            "reusable",
            "rash_cream",
            "rash_severity",
            "notes",
            "tags",
        ]
        widgets = {
            "child": ChildRadioSelect(),
            "color": PillRadioSelect(),
            "time": DateTimeInput(),
            "notes": forms.Textarea(attrs={"rows": 5}),
        }


class FeedingForm(
    SimultaneousPumpingFields,
    FoodFields,
    FeedingQuantityFields,
    FeedingFields,
    CoreModelForm,
    TaggableModelForm,
):
    fieldsets = [
        {
            "fields": ["child", "start", "end", "type", "method"],
            "layout": "required",
        },
        {"fields": ["food_entries", "last_breast", "amount_unit", "amount"]},
        {
            "fields": [
                "simultaneous_pumping",
                "pumping_side",
                "pumping_method",
                "pumping_amount_ml",
            ]
        },
        {"fields": ["notes", "tags"], "layout": "advanced"},
    ]

    class Meta:
        model = models.Feeding
        fields = [
            "child",
            "start",
            "end",
            "type",
            "method",
            "last_breast",
            "amount",
            "amount_kind",
            "notes",
            "tags",
        ]
        widgets = {
            "child": ChildRadioSelect,
            "start": DateTimeInput(),
            "end": DateTimeInput(),
            "type": PillRadioSelect(),
            "method": PillRadioSelect(),
            "last_breast": PillRadioSelect(),
            "notes": forms.Textarea(attrs={"rows": 5}),
        }


class HeadCircumferenceForm(MeasurementFields, CoreModelForm, TaggableModelForm):
    measurement_field = "head_circumference"
    quantity = "length"
    unit = forms.ChoiceField(required=False)
    fieldsets = [
        {
            "fields": ["child", "head_circumference", "unit", "date"],
            "layout": "required",
        },
        {"fields": ["notes", "tags"], "layout": "advanced"},
    ]

    class Meta:
        model = models.HeadCircumference
        fields = ["child", "head_circumference", "unit", "date", "notes", "tags"]
        widgets = {
            "child": ChildRadioSelect,
            "date": DateInput(),
            "notes": forms.Textarea(attrs={"rows": 5}),
        }


class HeightForm(MeasurementFields, CoreModelForm, TaggableModelForm):
    measurement_field = "height"
    quantity = "length"
    unit = forms.ChoiceField(required=False)
    fieldsets = [
        {
            "fields": ["child", "height", "unit", "date"],
            "layout": "required",
        },
        {"fields": ["notes", "tags"], "layout": "advanced"},
    ]

    class Meta:
        model = models.Height
        fields = ["child", "height", "unit", "date", "notes", "tags"]
        widgets = {
            "child": ChildRadioSelect,
            "date": DateInput(),
            "notes": forms.Textarea(attrs={"rows": 5}),
        }


class MedicationForm(CoreModelForm, TaggableModelForm):
    next_dose_interval = forms.DecimalField(
        label=_("Time Until Next Dosage"),
        required=False,
        min_value=0,
        initial=0,
        help_text=_("Optional: Hours until next dose can be given"),
    )

    fieldsets = [
        {
            "fields": [
                "child",
                "time",
                "next_dose_interval",
                "name",
                "dosage",
                "dosage_unit",
            ],
            "layout": "required",
        },
        {"fields": ["notes", "tags"], "layout": "advanced"},
    ]

    class Meta:
        model = models.Medication
        fields = [
            "child",
            "name",
            "dosage",
            "dosage_unit",
            "time",
            "next_dose_interval",
            "notes",
            "tags",
        ]
        widgets = {
            "child": ChildRadioSelect,
            "dosage_unit": PillRadioSelect(),
            "time": DateTimeInput(),
            "notes": forms.Textarea(attrs={"rows": 5}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Convert existing timedelta to hours for display
        if self.instance and self.instance.next_dose_interval:
            total_seconds = self.instance.next_dose_interval.total_seconds()
            self.initial["next_dose_interval"] = total_seconds / 3600

    def clean_next_dose_interval(self):
        hours = self.cleaned_data.get("next_dose_interval")
        if hours is not None and hours > 0:
            return timezone.timedelta(hours=float(hours))
        return None


class PumpingForm(PumpingFields, CoreModelForm, TaggableModelForm):
    fieldsets = [
        {"fields": ["child", "start", "end"], "layout": "required"},
        {
            "fields": [
                "amount_mode",
                "amount",
                "left_amount",
                "right_amount",
                "expression_method",
                "amount_unit",
            ]
        },
        {"fields": ["notes", "tags"], "layout": "advanced"},
    ]

    class Meta:
        model = models.Pumping
        fields = [
            "child",
            "start",
            "end",
            "amount_mode",
            "amount",
            "left_amount",
            "right_amount",
            "expression_method",
            "amount_unit",
            "notes",
            "tags",
        ]
        widgets = {
            "child": ChildRadioSelect,
            "start": DateTimeInput(),
            "end": DateTimeInput(),
            "notes": forms.Textarea(attrs={"rows": 5}),
        }


class NoteForm(CoreModelForm, TaggableModelForm):
    class Meta:
        model = models.Note
        fields = ["child", "note", "time", "tags"]
        if settings.BABY_BUDDY["ALLOW_UPLOADS"]:
            fields.insert(2, "image")
        widgets = {
            "child": ChildRadioSelect,
            "time": DateTimeInput(),
        }


class SleepForm(CoreModelForm, TaggableModelForm):
    fieldsets = [
        {
            "fields": ["child", "start", "end", "nap"],
            "layout": "required",
        },
        {"fields": ["notes", "tags"], "layout": "advanced"},
    ]

    class Meta:
        model = models.Sleep
        fields = ["child", "start", "end", "nap", "notes", "tags"]
        widgets = {
            "child": ChildRadioSelect,
            "start": DateTimeInput(),
            "end": DateTimeInput(),
            "notes": forms.Textarea(attrs={"rows": 5}),
        }


class TagAdminForm(CoreModelForm):
    fieldsets = [
        {
            "fields": ["name", "color", "category"],
            "layout": "required",
        }
    ]

    class Meta:
        model = models.Tag
        fields = ["name", "color", "category"]
        readonly_fields = ["slug"]
        widgets = {
            "color": widgets.TextInput(
                attrs={"type": "color", "class": "form-control-color"}
            )
        }


class TemperatureForm(MeasurementFields, CoreModelForm, TaggableModelForm):
    measurement_field = "temperature"
    quantity = "temperature"
    unit = forms.ChoiceField(required=False)
    fieldsets = [
        {
            "fields": ["child", "temperature", "unit", "time"],
            "layout": "required",
        },
        {"fields": ["notes", "tags"], "layout": "advanced"},
    ]

    class Meta:
        model = models.Temperature
        fields = ["child", "temperature", "unit", "time", "notes", "tags"]
        widgets = {
            "child": ChildRadioSelect,
            "time": DateTimeInput(),
            "notes": forms.Textarea(attrs={"rows": 5}),
        }


class TimerForm(CoreModelForm):
    class Meta:
        model = models.Timer
        fields = ["child", "name", "start"]
        widgets = {
            "child": ChildRadioSelect,
            "start": DateTimeInput(),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user")
        super(TimerForm, self).__init__(*args, **kwargs)

    def save(self, commit=True):
        instance = super(TimerForm, self).save(commit=False)
        if instance.user_id is None:
            instance.user = self.user
            instance.save()
        else:
            # Editing a timer does not change its owner, including an owner
            # changed by someone else while the form was open.
            instance.save(update_fields=self._meta.fields)
        return instance


class TummyTimeForm(CoreModelForm, TaggableModelForm):
    fieldsets = [
        {"fields": ["child", "start", "end"], "layout": "required"},
        {"fields": ["milestone"]},
        {"fields": ["notes", "tags"], "layout": "advanced"},
    ]

    class Meta:
        model = models.TummyTime
        fields = ["child", "start", "end", "milestone", "notes", "tags"]
        widgets = {
            "child": ChildRadioSelect,
            "start": DateTimeInput(),
            "end": DateTimeInput(),
            "notes": forms.Textarea(attrs={"rows": 5}),
        }


class WeightForm(MeasurementFields, CoreModelForm, TaggableModelForm):
    measurement_field = "weight"
    quantity = "weight"
    unit = forms.ChoiceField(required=False)
    fieldsets = [
        {
            "fields": ["child", "weight", "unit", "date", "measured_time"],
            "layout": "required",
        },
        {"fields": ["notes", "tags"], "layout": "advanced"},
    ]

    class Meta:
        model = models.Weight
        fields = ["child", "weight", "unit", "date", "measured_time", "notes", "tags"]
        widgets = {
            "child": ChildRadioSelect,
            "date": DateInput(),
            "measured_time": forms.TimeInput(attrs={"type": "time"}),
            "notes": forms.Textarea(attrs={"rows": 5}),
        }
