"""Atomic stock accounting shared by legacy, classic, Ninja and admin saves."""

from django.db import router, transaction
from django.db.models import F
from django.db.models.signals import pre_delete


def move(stock_id, delta, reason, using, change_id=None, actor=None, note=""):
    from .diaper_inventory_models import DiaperStock, DiaperStockMovement

    DiaperStock.objects.using(using).filter(pk=stock_id).update(
        balance=F("balance") + delta
    )
    DiaperStockMovement.objects.using(using).create(
        stock_id=stock_id,
        delta=delta,
        reason=reason,
        actor=actor,
        change_id_snapshot=change_id,
        note=note,
    )


def stock_for_change(instance, using):
    from .diaper_inventory_models import DiaperProfile, DiaperSizeHistory, DiaperStock

    profile = (
        DiaperProfile.objects.using(using).filter(child_id=instance.child_id).first()
    )
    if not profile or instance.time < profile.activated_at:
        return None
    history = (
        DiaperSizeHistory.objects.using(using)
        .filter(child_id=instance.child_id, changed_at__lte=instance.time)
        .first()
    )
    size = history.size if history else profile.current_size
    stock, _ = DiaperStock.objects.using(using).get_or_create(
        child_id=instance.child_id, size=size
    )
    return stock.pk


class DiaperInventoryTracking:
    def save(self, *args, **kwargs):
        from .models import Child

        if kwargs.get("update_fields") is not None and not kwargs["update_fields"]:
            return
        using = kwargs.get("using") or router.db_for_write(type(self), instance=self)
        with transaction.atomic(using=using):
            old = (
                type(self)
                .objects.using(using)
                .filter(pk=self.pk)
                .values("child_id", "inventory_stock_id", "reusable")
                .first()
                if self.pk
                else None
            )
            child_ids = sorted(
                {self.child_id, old["child_id"]} if old else {self.child_id}
            )
            list(
                Child.objects.using(using)
                .select_for_update()
                .filter(pk__in=child_ids)
                .order_by("pk")
            )
            # Re-read after the lock; an edit never consumes twice.
            old = (
                type(self)
                .objects.using(using)
                .filter(pk=self.pk)
                .values("child_id", "inventory_stock_id", "reusable")
                .first()
                if old
                else None
            )
            changed_child = bool(
                old
                and old["child_id"] != self.child_id
                and (
                    kwargs.get("update_fields") is None
                    or "child" in kwargs["update_fields"]
                    or "child_id" in kwargs["update_fields"]
                )
            )
            previous = old["inventory_stock_id"] if old else None
            fields = kwargs.get("update_fields")
            reusable = (
                old["reusable"]
                if old and fields is not None and "reusable" not in fields
                else self.reusable
            )
            if reusable:
                target = None
            elif not old or changed_child or old["reusable"]:
                target = stock_for_change(self, using)
            else:
                target = previous
            self.inventory_stock_id = target
            if kwargs.get("update_fields") is not None:
                kwargs["update_fields"] = set(kwargs["update_fields"]) | {
                    "inventory_stock"
                }
            super().save(*args, **kwargs)
            if previous != target:
                if previous:
                    move(previous, 1, "restore", using, self.pk)
                if target:
                    move(target, -1, "change", using, self.pk)


def restore_deleted(sender, instance, using, origin=None, **kwargs):
    from .diaper_inventory_models import DiaperStock

    from .models import Child

    if isinstance(origin, Child) or getattr(origin, "model", None) is Child:
        return
    # Django emits pre_delete inside its deletion transaction. Lock before
    # reading the live association: concurrent deletions must restore only once.
    list(Child.objects.using(using).select_for_update().filter(pk=instance.child_id))
    stock_id = (
        sender.objects.using(using)
        .filter(pk=instance.pk)
        .values_list("inventory_stock_id", flat=True)
        .first()
    )
    if stock_id and DiaperStock.objects.using(using).filter(pk=stock_id).exists():
        move(stock_id, 1, "restore", using, instance.pk)


def connect():
    from .models import DiaperChange

    pre_delete.connect(
        restore_deleted, sender=DiaperChange, dispatch_uid="diaper-inventory-restore"
    )
