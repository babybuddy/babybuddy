"""Escape shared care narratives while preserving compatibility with old snapshots."""

from html import escape


def insights_html(sections):
    return "".join(
        '<section class="care-insight"><h3>'
        + escape(section["title"])
        + "</h3>"
        + "".join("<p>" + escape(text) + "</p>" for text in section["paragraphs"])
        + "</section>"
        for section in sections
    )
