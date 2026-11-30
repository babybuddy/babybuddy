"""Keep the legacy API's metric/Celsius values while storing canonical units."""

from rest_framework.exceptions import ValidationError
from django.utils.translation import gettext as _
from core.measurement_units import convert, CANONICAL, DEFAULTS


class CanonicalMeasurementSerializer:
    measurement_field = ""
    quantity = ""

    def validate(self, attrs):
        field = self.measurement_field
        if field in attrs:
            try:
                value = convert(
                    attrs[field],
                    DEFAULTS[self.quantity],
                    CANONICAL[self.quantity],
                    self.quantity,
                )
                if value < 0 or (self.quantity != "temperature" and value == 0):
                    raise ValueError
            except ValueError:
                raise ValidationError({field: _("Enter a valid measurement.")})
            attrs[field] = value
            attrs["unit"] = CANONICAL[self.quantity]
        return super().validate(attrs)

    def to_representation(self, instance):
        result = super().to_representation(instance)
        if instance.unit:
            result[self.measurement_field] = convert(
                getattr(instance, self.measurement_field),
                instance.unit,
                DEFAULTS[self.quantity],
                self.quantity,
            )
        return result
