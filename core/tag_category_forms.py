"""Category editing through Django validation and the shared form renderer."""

from django import forms
from django.utils.translation import gettext_lazy as _
from core.tag_categories import FORM_CHOICES, TagCategory


class FormScopeField(forms.MultipleChoiceField):
    def clean(self, value):
        if isinstance(value, str):
            value = [item.strip() for item in value.split(",") if item.strip()]
        cleaned = super().clean(value)
        return [] if "*" in cleaned else cleaned


class TagCategoryForm(forms.ModelForm):
    form_types = FormScopeField(
        label=_("Use in forms"),
        choices=(("*", _("All forms")), *FORM_CHOICES),
        required=False,
        help_text=_("Choose the forms where this category's tags are suggested."),
    )

    class Meta:
        model = TagCategory
        fields = ["name", "form_types"]
