"""Localized measurement display for the classic interface."""

from django import template
from core.measurement_presentation import display_value

register = template.Library()


@register.filter
def measurement(instance, user=None):
    return display_value(instance, instance.model_name, user)
