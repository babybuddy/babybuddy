from django import template

from babybuddy.features import Feature, can_show_feature

register = template.Library()


@register.simple_tag(takes_context=True)
def feature_access(context):
    """Expose presentation preferences alongside existing model permissions."""
    user = context["request"].user
    return {
        feature.value: {
            action: can_show_feature(user, feature, action)
            for action in ("view", "add")
        }
        for feature in Feature
    }
