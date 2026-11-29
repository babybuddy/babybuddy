"""Serve the compiled workspace and static files directly through Gunicorn."""

from whitenoise import WhiteNoise
from babybuddy.wsgi import application as django_application


def frontend_headers(headers, path, url):
    if url == "/" or url.endswith((".html", "/countdown-sw.js")):
        headers["Cache-Control"] = "no-cache"


application = WhiteNoise(
    django_application,
    root="/app/frontend-dist",
    prefix="/",
    index_file=True,
    add_headers_function=frontend_headers,
)

application.add_files("/config/static", prefix="/static/")
