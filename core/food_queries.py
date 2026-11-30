"""Catalog search candidates and child-specific usage/rating aggregates."""

from django.db.models import Avg, Count, Q
from core.food_models import Food
from core.food_ranking import favorite_foods


def catalog_for_child(child_id):
    scope = Q(feedingfood__feeding__child_id=child_id)
    rows = [
        {"name": row.name, "uses": row.uses, "rating": row.rating}
        for row in Food.objects.annotate(
            uses=Count("feedingfood", filter=scope),
            rating=Avg("feedingfood__rating", filter=scope),
        ).order_by("name", "pk")
    ]
    return [row["name"] for row in rows], favorite_foods(rows)
