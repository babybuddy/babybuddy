from django.apps import AppConfig
from django.conf import settings
from django.db.models.signals import post_migrate


def grant_permissions(sender, **kwargs):
    from django.contrib.auth.models import Group, Permission

    for name, codes in (
        (
            settings.BABY_BUDDY["READ_ONLY_GROUP_NAME"],
            ["view_countdownpreset", "view_countdownactivity"],
        ),
        (
            settings.BABY_BUDDY["CAREGIVER_GROUP_NAME"],
            [
                "view_countdownpreset",
                "view_countdownactivity",
                "add_countdownactivity",
                "change_countdownactivity",
            ],
        ),
    ):
        group = Group.objects.filter(name=name).first()
        if group:
            group.permissions.add(
                *Permission.objects.filter(
                    content_type__app_label="countdowns", codename__in=codes
                )
            )


class CountdownsConfig(AppConfig):
    name = "countdowns"

    def ready(self):
        post_migrate.connect(grant_permissions, dispatch_uid="countdowns.permissions")
