"""Capture ORM changes shared by classic forms, APIs and application services."""

from django.apps import apps
from django.contrib.auth.signals import (
    user_logged_in,
    user_logged_out,
    user_login_failed,
)
from django.db.models.signals import pre_save, post_save, pre_delete, m2m_changed

from .recording import snapshot, previous_instance, record_change, write_event
from .registry import FIELDS
from .recording import child_identity


def before_save(sender, instance, raw=False, using="default", **kwargs):
    if raw:
        return
    instance._audit_previous = (
        previous_instance(sender, instance.pk, using) if instance.pk else None
    )


def after_save(sender, instance, created, raw=False, using="default", **kwargs):
    if raw:
        return
    before = getattr(instance, "_audit_previous", None)
    # Read persisted values: update_fields and F expressions need not match the instance.
    after = sender._default_manager.using(using).get(pk=instance.pk)
    record_change(
        after,
        snapshot(before) if before else {},
        snapshot(after),
        action="created" if created else "updated",
        using=using,
        previous=before,
    )
    instance.__dict__.pop("_audit_previous", None)


def before_delete(sender, instance, using="default", **kwargs):
    # Record before cascading parents disappear; the collector owns the transaction.
    record_change(instance, snapshot(instance), {}, action="deleted", using=using)


def relations(sender, instance, action, reverse, model, pk_set, using, **kwargs):
    if not action.startswith("pre_") or instance._meta.label_lower not in FIELDS:
        return
    # Snapshot the through table for clear as well as add/remove (including reverse access).
    fields = [f for f in sender._meta.fields if f.is_relation]
    owner = next((f for f in fields if f.related_model == type(instance)), None)
    other = next((f for f in fields if f is not owner), None)
    if sender._meta.label_lower == "core.tagged":
        from django.contrib.contenttypes.models import ContentType

        query = sender._default_manager.using(using).filter(
            object_id=instance.pk,
            content_type_id=ContentType.objects.db_manager(using)
            .get_for_model(instance)
            .pk,
        )
        target = "tag_id"
    elif owner is not None and other is not None:
        query = sender._default_manager.using(using).filter(
            **{owner.attname: instance.pk}
        )
        target = other.attname
    else:
        return
    before = set(query.values_list(target, flat=True))
    operation = action[4:]
    after = (
        before | set(pk_set or ())
        if operation == "add"
        else before - set(pk_set or ()) if operation == "remove" else set()
    )
    if before != after:
        write_event(
            "relations.changed",
            instance._meta.label_lower,
            instance.pk,
            changes={
                sender._meta.label_lower: {
                    "before": sorted(before),
                    "after": sorted(after),
                }
            },
            child_id=child_identity(instance),
            using=using,
        )


def login_event(sender, request, user, **kwargs):
    write_event("login", "auth.user", user.pk, user=user, request=request)


def logout_event(sender, request, user, **kwargs):
    if user is not None:
        write_event("logout", "auth.user", user.pk, user=user, request=request)


def failed_login_event(sender, credentials, request, **kwargs):
    # Credentials are intentionally ignored, including the unverified username.
    write_event("login.failed", "auth.user", request=request)


def connect():
    for label in FIELDS:
        model = apps.get_model(label)
        for signal, handler in (
            (pre_save, before_save),
            (post_save, after_save),
            (pre_delete, before_delete),
        ):
            signal.connect(
                handler, sender=model, dispatch_uid=f"audit.{label}.{handler.__name__}"
            )
    m2m_changed.connect(relations, dispatch_uid="audit.relations")
    user_logged_in.connect(login_event, dispatch_uid="audit.login")
    user_logged_out.connect(logout_event, dispatch_uid="audit.logout")
    user_login_failed.connect(failed_login_event, dispatch_uid="audit.login_failed")
