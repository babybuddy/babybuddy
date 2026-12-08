"""Model validation adapter for commercial diaper ranges."""

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from .diaper_brand_limits import valid_limits


def validate_limits(value):
    if not valid_limits(value):
        raise ValidationError(
            _("Enter valid weight limits for all seven diaper sizes.")
        )
