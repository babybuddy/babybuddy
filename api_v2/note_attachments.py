"""Session-authorized downloads; uploads use the existing note save contract."""

from django.http import FileResponse, Http404
from ninja import Router
from core.note_attachments import NoteAttachment
from dashboard.workspace.catalog import resolve
from dashboard.workspace.attachments import IMAGE_TYPES
from .workspace import errors

router = Router(tags=["Note attachments"])


@router.get("/notes/{note_id}/attachments/{attachment_id}/")
@errors
def download(request, note_id: int, attachment_id: int, preview: bool = False):
    resolve(request.user, "notes", "view")
    attachment = NoteAttachment.objects.get(pk=attachment_id, note_id=note_id)
    try:
        stream = attachment.file.open("rb")
    except FileNotFoundError as error:
        raise Http404 from error
    inline = preview and attachment.content_type in IMAGE_TYPES.values()
    response = FileResponse(
        stream,
        as_attachment=not inline,
        filename=attachment.original_name,
        content_type=attachment.content_type if inline else "application/octet-stream",
    )
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"
    return response
