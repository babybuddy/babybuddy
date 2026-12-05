"""Stream local uploaded media with resolved-path containment checks."""

import mimetypes
from pathlib import Path
from django.conf import settings
from django.http import FileResponse, HttpResponseNotFound


class MediaFiles:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.path_info.startswith("/media/"):
            return self.get_response(request)
        root = Path(settings.MEDIA_ROOT).resolve()
        try:
            target = (root / request.path_info[len("/media/") :]).resolve()
            if not target.is_relative_to(root) or not target.is_file():
                return HttpResponseNotFound()
            response = FileResponse(
                target.open("rb"),
                content_type=mimetypes.guess_type(target.name)[0]
                or "application/octet-stream",
            )
        except OSError:
            return HttpResponseNotFound()
        response["X-Content-Type-Options"] = "nosniff"
        response["Cache-Control"] = "private, max-age=60"
        return response
