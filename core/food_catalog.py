"""Food naming rules independent of persistence."""

import unicodedata


def normalize_food(name):
    name = " ".join(unicodedata.normalize("NFKC", name).split())
    if not name or len(name) > 120:
        raise ValueError("Food names must contain between 1 and 120 characters.")
    return name, name.casefold()
