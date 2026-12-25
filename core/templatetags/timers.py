# -*- coding: utf-8 -*-
from django import template
from django.urls import reverse

from core.models import Timer, Child

register = template.Library()


def _visible_children(perms):
    """
    The navigation is part of every page, also for users without any role.
    """
    if perms and perms["core"]["view_child"]:
        return Child.objects.all()
    return Child.objects.none()


@register.inclusion_tag("core/timer_nav.html", takes_context=True)
def timer_nav(context):
    """
    Get a list of Timer instances to include in the nav menu.
    :param context: Django's context data.
    :returns: a dictionary with timers data.
    """
    request = context["request"] or None
    perms = context["perms"] or None
    timers = Timer.objects.filter()
    children = _visible_children(perms)
    # The 'next' parameter is currently not used.
    return {
        "timers": timers,
        "children": children,
        "perms": perms,
        "next": request.path,
    }


@register.inclusion_tag("core/quick_timer_nav.html", takes_context=True)
def quick_timer_nav(context):
    perms = context["perms"] or None
    children = _visible_children(perms)
    return {"children": children, "perms": perms}


@register.simple_tag(takes_context=True)
def instance_add_url(context, url_name):
    timer = context["timer"]
    url = "{}?timer={}".format(reverse(url_name), timer.id)
    if timer.child:
        url += "&child={}".format(timer.child.slug)
    return url
