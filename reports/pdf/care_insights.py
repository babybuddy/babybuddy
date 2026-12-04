"""Escaped infographic cards, compatible with narrative-only snapshots."""

from html import escape


def insights_html(sections):
    cards = []
    for section in sections:
        parts = [
            '<section class="care-insight"><h3>' + escape(section["title"]) + "</h3>"
        ]
        metrics = section.get("metrics", [])
        if metrics:
            parts.append('<div class="feeding-metrics">')
            for metric in metrics:
                parts.append(
                    '<div class="feeding-metric"><span>'
                    + escape(metric["label"])
                    + "</span><strong>"
                    + escape(metric["value"])
                    + "</strong><span>"
                    + escape(metric["detail"])
                    + "</span></div>"
                )
            parts.append("</div>")
        comparison = section.get("comparison")
        if comparison:
            parts.append(
                '<div class="care-reference"><p class="small">'
                + escape(comparison["title"])
                + "</p><strong>"
                + escape(comparison["label"])
                + "</strong>"
            )
            position = comparison["position"]
            if position is not None:
                marker = 5 + max(0, min(100, float(position))) * 4.8
                x, width = (5, 480) if comparison["status"] == "history" else (101, 288)
                parts.append(
                    f'<svg class="care-gauge" viewBox="0 0 490 24" aria-hidden="true"><rect x="5" y="8" width="480" height="8" rx="4" fill="#d9e5e2"/><rect x="{x}" y="8" width="{width}" height="8" fill="#85b7a4"/><rect x="{marker - 2:.2f}" y="2" width="4" height="20" rx="2" fill="#183e47"/></svg>'
                )
                parts.append(
                    '<div class="axis"><span>'
                    + escape(comparison["lower"])
                    + "</span><span>"
                    + escape(comparison["upper"])
                    + "</span></div>"
                )
            parts.append(
                '<p class="small">' + escape(comparison["description"]) + "</p>"
            )
            if comparison["source_url"]:
                parts.append(
                    '<p class="small">'
                    + escape(comparison["source_label"])
                    + ": "
                    + escape(comparison["source_url"])
                    + "</p>"
                )
            parts.append("</div>")
        parts.extend(
            '<p class="small">' + escape(text) + "</p>"
            for text in section["paragraphs"]
        )
        parts.append("</section>")
        cards.append("".join(parts))
    return "".join(cards)
