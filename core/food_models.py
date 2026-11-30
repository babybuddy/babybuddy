"""Reusable food names attached to feeding records."""

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.translation import gettext_lazy as _


class Food(models.Model):
    model_name = "food"
    name = models.CharField(_("Food name"), max_length=120)
    normalized_name = models.CharField(max_length=240, unique=True, editable=False)

    class Meta:
        ordering = ["name", "pk"]
        verbose_name = _("Food")
        verbose_name_plural = _("Foods")

    def __str__(self):
        return self.name


class FeedingFood(models.Model):
    """One food portion with a canonical amount in litres or grams."""

    model_name = "feeding_food"
    feeding = models.ForeignKey(
        "core.Feeding", on_delete=models.CASCADE, related_name="food_portions"
    )
    food = models.ForeignKey(Food, on_delete=models.PROTECT)
    rating = models.PositiveSmallIntegerField(
        _("Rating"),
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    amount = models.FloatField(blank=True, null=True)
    amount_kind = models.CharField(
        max_length=8,
        blank=True,
        choices=[("volume", _("Volume")), ("weight", _("Weight"))],
    )

    class Meta:
        ordering = ["pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["feeding", "food"], name="unique_feeding_food"
            ),
            models.CheckConstraint(
                condition=models.Q(rating__isnull=True)
                | models.Q(rating__gte=1, rating__lte=5),
                name="food_rating_between_one_and_five",
            ),
        ]
