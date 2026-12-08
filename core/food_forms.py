"""Food portions saved atomically with the authorized feeding form."""

import json
from django import forms
from django.utils.translation import gettext_lazy as _
from core.food_models import Food, FeedingFood
from core.food_portions import parse_portions
from core.food_queries import catalog_for_child
from core.feeding_quantities import CANONICAL, LABELS, convert, preferred_unit


class FoodFields(forms.Form):
    food_entries = forms.CharField(
        label=_("Foods"),
        required=False,
        widget=forms.Textarea(attrs={"data-food-picker": True}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        field = self.fields["food_entries"]
        child = getattr(self.instance, "child_id", None) or self.initial.get("child")
        field.food_suggestions, field.food_favorites = catalog_for_child(
            getattr(child, "pk", child)
        )
        volume, weight = preferred_unit(self.user, "volume"), preferred_unit(
            self.user, "weight"
        )
        units = (["ml", "l"] if volume != "fl_oz" else ["fl_oz"]) + (
            ["g", "kg"] if weight != "oz" else ["oz"]
        )
        field.food_units = [(unit, LABELS[unit]) for unit in units]
        entries = []
        if self.instance.pk:
            for row in self.instance.food_portions.select_related("food"):
                unit = preferred_unit(self.user, row.amount_kind or "weight")
                amount = (
                    convert(
                        row.amount, row.amount_kind, CANONICAL[row.amount_kind], unit
                    )
                    if row.amount is not None and row.amount_kind
                    else ""
                )
                entries.append(
                    {
                        "name": row.food.name,
                        "amount": amount,
                        "unit": unit,
                        "rating": row.rating,
                    }
                )
        self.initial["food_entries"] = json.dumps(entries, ensure_ascii=False)

    def clean_food_entries(self):
        try:
            return parse_portions(self.cleaned_data.get("food_entries", ""))
        except ValueError:
            raise forms.ValidationError(
                _("Enter up to 50 different foods with valid quantities and units.")
            )

    def _save_m2m(self):
        super()._save_m2m()
        if "food_entries" not in self.data:
            return
        self.instance.food_portions.all().delete()
        if self.instance.type == "solid food":
            for row in self.cleaned_data["food_entries"]:
                food, _created = Food.objects.get_or_create(
                    normalized_name=row["key"], defaults={"name": row["name"]}
                )
                FeedingFood.objects.create(
                    feeding=self.instance,
                    food=food,
                    amount=row["amount"],
                    amount_kind=row["amount_kind"],
                    rating=row["rating"],
                )
