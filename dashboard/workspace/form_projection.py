"""Translate Django form contracts into data, without rendering legacy HTML."""

from datetime import date, datetime, time
from django import forms
from django.db.models import Model
from django.utils import timezone
from django.utils.html import strip_tags
from django.utils.translation import gettext as _
from taggit.forms import TagField
from taggit.utils import edit_string_for_tags
from core.widgets import TagsEditor, ChildRadioSelect
from core import models
from core.tag_categories import applies_to
from dashboard.workspace.tag_usage import diaper_tag_counts


def value_data(value):
    if value is None:
        return ""
    if isinstance(value, datetime):
        if timezone.is_aware(value):
            value = timezone.localtime(value)
        return value.isoformat(timespec="seconds")[:19]
    if isinstance(value, (date, time)):
        return value.isoformat()
    if isinstance(value, Model):
        return str(value.pk)
    if isinstance(value, bool):
        return value
    if isinstance(value, (list, tuple)):
        return ", ".join(str(item) for item in value)
    return str(value)


def field_type(field):
    if field.widget.attrs.get("data-food-picker"):
        return "foods"
    if field.widget.is_hidden and field.widget.attrs.get("data-workspace-hidden"):
        return "hidden"
    if isinstance(field, forms.MultipleChoiceField):
        return "multi-choice"
    if isinstance(field.widget, forms.RadioSelect):
        return "child-choice" if isinstance(field.widget, ChildRadioSelect) else "radio"
    if isinstance(field, forms.FileField):
        return "file"
    if isinstance(field, forms.NullBooleanField):
        return "nullable-boolean"
    if isinstance(field, forms.BooleanField):
        return "checkbox"
    if isinstance(field, (forms.ModelChoiceField, forms.ChoiceField)):
        return "select"
    if isinstance(field, forms.DateTimeField):
        return "datetime-local"
    if isinstance(field, forms.DateField):
        return "date"
    if isinstance(field, forms.TimeField):
        return "time"
    if isinstance(field, (forms.DecimalField, forms.IntegerField, forms.FloatField)):
        return "number"
    if isinstance(field, TagField):
        return "tags"
    if isinstance(field.widget, forms.Textarea):
        return "textarea"
    return field.widget.attrs.get("type", getattr(field.widget, "input_type", "text"))


def project_form(form):
    result = []
    advanced = {
        name
        for group in getattr(form, "fieldsets", [])
        if group.get("layout") == "advanced"
        for name in group["fields"]
    }
    groups = {
        name: str(_(group.get("layout_attrs", {}).get("label", "")))
        for group in getattr(form, "fieldsets", [])
        if group.get("layout") == "choices"
        for name in group["fields"]
    }
    ordered_names = list(
        dict.fromkeys(
            [
                name
                for group in getattr(form, "fieldsets", [])
                for name in group["fields"]
            ]
            + list(form.fields)
        )
    )
    for name in ordered_names:
        field = form.fields[name]
        if (
            field.widget.is_hidden
            and not isinstance(field.widget, TagsEditor)
            and not field.widget.attrs.get("data-workspace-hidden")
        ):
            continue
        bound = form[name]
        kind = field_type(field)
        value = bound.value()
        if kind in ("tags", "foods") and isinstance(value, (list, tuple)):
            value = edit_string_for_tags(value)
        options = [
            {"value": key, "label": label}
            for key, label in getattr(field, "food_units", [])
        ]
        if kind == "nullable-boolean":
            options = [
                {"value": "", "label": str(_("Unknown"))},
                {"value": "true", "label": str(_("Yes"))},
                {"value": "false", "label": str(_("No"))},
            ]
            value = "" if value is None else str(value).lower()
        elif kind in ("select", "radio", "child-choice", "multi-choice"):
            for key, label in field.choices:
                if isinstance(label, (list, tuple)):
                    options.extend(
                        {"value": value_data(k), "label": str(v)} for k, v in label
                    )
                else:
                    option = {"value": value_data(key), "label": str(label)}
                    if kind == "child-choice":
                        if not key:
                            continue
                        picture = key.instance.picture
                        option["image"] = picture.url if picture else None
                    options.append(option)
        suggestions = [
            {"name": name, "color": ""}
            for name in getattr(field, "food_suggestions", [])
        ]
        if kind == "tags":
            model = getattr(getattr(form, "_meta", None), "model", None)
            model_name = model._meta.model_name if model else None
            counts = diaper_tag_counts() if model_name == "diaperchange" else None
            suggestions = [
                {
                    "name": item["name"],
                    "color": item["color"],
                    "category": item.get("category__name") or "",
                    "category_id": item.get("category_id"),
                    **(
                        {"usage_count": counts.get(item["name"], 0)}
                        if counts is not None
                        else {}
                    ),
                }
                for item in models.Tag.objects.order_by("-last_used", "name").values(
                    "name",
                    "color",
                    "category__name",
                    "category_id",
                    "category__form_types",
                )
                if applies_to(item.get("category__form_types"), model_name)
            ]
        file_url = value.url if kind == "file" and value else None
        result.append(
            {
                "unit": field.widget.attrs.get("data-unit-label"),
                "name": name,
                "label": str(_(str(bound.label))),
                "type": kind,
                "required": field.required,
                "disabled": field.disabled,
                "help": strip_tags(str(field.help_text or "")),
                "advanced": name in advanced,
                "group": groups.get(name),
                "min": value_data(
                    field.widget.attrs.get("min", getattr(field, "min_value", None))
                )
                or None,
                "max": value_data(
                    field.widget.attrs.get("max", getattr(field, "max_value", None))
                )
                or None,
                "suggestions": suggestions,
                "quick_options": getattr(field, "food_favorites", []),
                "value": "" if kind in ("file", "password") else value_data(value),
                "options": options,
                "file_url": file_url,
                "max_length": getattr(field, "max_length", None),
                "step": str(
                    field.widget.attrs.get(
                        "step", "1" if isinstance(field, forms.IntegerField) else "any"
                    )
                ),
            }
        )
    return result


def form_errors(form):
    return {
        name: [str(message) for message in errors]
        for name, errors in form.errors.items()
    }
