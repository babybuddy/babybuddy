"""Food portion presentation shared by history, overview and PDF."""

from django.utils.translation import gettext as _
from django.utils import formats
from core.feeding_quantity_display import amount_display


def food_details(instance, user=None):
    return [
        row.food.name
        + (f": {amount_display(row, user)}" if row.amount is not None else "")
        + (
            (
                " · "
                + _("Rating: %(rating)s/5")
                % {"rating": formats.number_format(row.rating)}
            )
            if row.rating is not None
            else ""
        )
        for row in instance.food_portions.select_related("food")
    ]
