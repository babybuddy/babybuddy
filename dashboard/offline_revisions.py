"""Compare editable resource state before replaying a deferred change."""

from .offline_operations import fingerprint, OperationConflict
from .workspace import resources


def entry_with_revision(user, kind, pk):
    data = resources.entry(user, kind, pk)
    data["revision"] = fingerprint(
        {
            "fields": {field["name"]: field["value"] for field in data["fields"]},
            "attachments": data["attachments"],
            "active": data["active"],
            "instants": data.get("instants", {}),
        }
    )
    return data


class RevisionRequired(Exception):
    pass


def check_revision(user, kind, pk, expected, *, delete=False):
    if not expected:
        raise RevisionRequired
    resource = resources.resolve(user, kind, "delete" if delete else "change")
    resource.model.objects.select_for_update().get(pk=pk)
    if expected != entry_with_revision(user, kind, pk)["revision"]:
        raise OperationConflict("This record changed on another device.")
