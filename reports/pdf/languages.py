"""Report language choices follow the application's supported languages."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import translation


def choices():
    return [
        {"code": code.lower(), "label": str(label)}
        for code, label in settings.LANGUAGES
    ]


def resolve(language=None):
    language = (language or translation.get_language()).lower()
    aliases = {"en": "en-us"}
    language = aliases.get(language, language)
    if language not in {item["code"] for item in choices()}:
        raise ValidationError("Unsupported report language.")
    return language
