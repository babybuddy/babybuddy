"""Shared PDF request options, independent of presentation and persistence."""

MAX_DAYS = 365
PERIODS = (7, 30, 90, 180, 365)
THEMES = ("current", "blue", "pink")


def validate_theme(theme):
    if theme not in THEMES:
        raise ValueError("Unsupported PDF theme")
    return theme
