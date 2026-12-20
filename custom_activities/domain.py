"""Framework-independent rules for reusable activities and elapsed-time records."""

from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
import unicodedata


class InvalidActivity(ValueError):
    """A definition or activity record violates a domain rule."""


class ActivityConflict(ValueError):
    """A completed record cannot be finalized with a different outcome."""


def normalized_name(value: str) -> str:
    """Produce the stable uniqueness key without removing meaningful accents."""
    result = unicodedata.normalize("NFKC", value).strip().casefold()
    if not result or len(result) > 120:
        raise InvalidActivity("A name must contain between 1 and 120 characters.")
    return result


def validate_age_range(minimum: int | None, maximum: int | None) -> None:
    for value in (minimum, maximum):
        if value is not None and (type(value) is not int or value < 0):
            raise InvalidActivity("Age limits must be non-negative whole months.")
    if minimum is not None and maximum is not None and minimum > maximum:
        raise InvalidActivity("Minimum age must not exceed maximum age.")


def _aware(value: datetime) -> None:
    if value.tzinfo is None or value.utcoffset() is None:
        raise InvalidActivity("Timestamps must include a time zone.")


@dataclass(frozen=True)
class ActivityPeriod:
    """A running or completed interval; callers supply their clock explicitly."""

    started_at: datetime
    ended_at: datetime | None = None

    @classmethod
    def start(cls, started_at: datetime, *, now: datetime):
        _aware(started_at)
        _aware(now)
        if started_at.astimezone(timezone.utc) > now.astimezone(timezone.utc):
            raise InvalidActivity("An activity cannot start in the future.")
        return cls(started_at)

    def finish(self, ended_at: datetime, *, now: datetime):
        _aware(self.started_at)
        _aware(ended_at)
        _aware(now)
        if not (
            self.started_at.astimezone(timezone.utc)
            <= ended_at.astimezone(timezone.utc)
            <= now.astimezone(timezone.utc)
        ):
            raise InvalidActivity("The end must be between the start and now.")
        if self.ended_at is not None:
            if ended_at.astimezone(timezone.utc) != self.ended_at.astimezone(
                timezone.utc
            ):
                raise ActivityConflict("The activity has already been completed.")
            return self
        return replace(self, ended_at=ended_at)

    @property
    def duration(self) -> timedelta | None:
        if self.ended_at is None:
            return None
        _aware(self.started_at)
        _aware(self.ended_at)
        if self.ended_at.astimezone(timezone.utc) < self.started_at.astimezone(
            timezone.utc
        ):
            raise InvalidActivity("The end cannot precede the start.")
        return self.ended_at.astimezone(timezone.utc) - self.started_at.astimezone(
            timezone.utc
        )


FIELD_KINDS = frozenset({"text", "multiline", "number", "boolean", "choice", "task"})


def validate_fields(fields: list[dict]) -> None:
    """Validate revision metadata before accepting any recorded answers."""
    if not isinstance(fields, list) or len(fields) > 20:
        raise InvalidActivity("An activity supports at most 20 fields.")
    identifiers = set()
    for field in fields:
        if not isinstance(field, dict) or set(field) - {
            "id",
            "label",
            "kind",
            "required",
            "options",
        }:
            raise InvalidActivity("Invalid field definition.")
        identifier = field.get("id")
        label = field.get("label")
        kind = field.get("kind")
        if (
            not isinstance(identifier, str)
            or not identifier.isascii()
            or not identifier.replace("_", "").isalnum()
            or len(identifier) > 64
            or identifier in identifiers
            or not isinstance(label, str)
            or not label.strip()
            or len(label) > 120
            or not isinstance(kind, str)
            or kind not in FIELD_KINDS
            or (kind == "task" and field.get("required"))
            or type(field.get("required", False)) is not bool
        ):
            raise InvalidActivity("Invalid field identity, label, kind or requirement.")
        identifiers.add(identifier)
        options = field.get("options", [])
        if not isinstance(options, list) or (kind != "choice" and options):
            raise InvalidActivity("Only choice fields accept options.")
        if kind == "choice":
            if not 1 <= len(options) <= 30:
                raise InvalidActivity("Choice fields require between 1 and 30 options.")
            option_ids = set()
            for option in options:
                if (
                    not isinstance(option, dict)
                    or set(option) != {"id", "label"}
                    or not isinstance(option["id"], str)
                    or not option["id"]
                    or len(option["id"]) > 64
                    or option["id"] in option_ids
                    or not isinstance(option["label"], str)
                    or not option["label"].strip()
                    or len(option["label"]) > 120
                ):
                    raise InvalidActivity("Invalid or duplicate choice option.")
                option_ids.add(option["id"])


def validate_answers(fields: list[dict], answers: dict) -> dict:
    """Return canonical values while preserving zero, false and absent answers."""
    validate_fields(fields)
    if not isinstance(answers, dict) or set(answers) - {f["id"] for f in fields}:
        raise InvalidActivity("Unexpected activity answers.")
    result = {}
    for field in fields:
        key = field["id"]
        value = answers.get(key, False) if field["kind"] == "task" else answers.get(key)
        if field["kind"] == "task" and type(value) is not bool:
            raise InvalidActivity("Invalid task status.")
        if value is None or (isinstance(value, str) and not value.strip()):
            if field.get("required", False):
                raise InvalidActivity(f"An answer is required for {key}.")
            continue
        kind = field["kind"]
        if kind in ("text", "multiline"):
            limit = 255 if kind == "text" else 10000
            if not isinstance(value, str) or len(value) > limit:
                raise InvalidActivity(f"Invalid text for {key}.")
        elif kind == "boolean":
            if type(value) is not bool:
                raise InvalidActivity(f"Invalid boolean for {key}.")
        elif kind == "number":
            if type(value) not in (str, int) or len(str(value)) > 64:
                raise InvalidActivity(f"Invalid decimal for {key}.")
            try:
                number = Decimal(value)
            except InvalidOperation as error:
                raise InvalidActivity(f"Invalid decimal for {key}.") from error
            if not number.is_finite() or number.copy_abs() > Decimal("1e12"):
                raise InvalidActivity(f"Invalid decimal for {key}.")
            if number.as_tuple().exponent < -6:
                raise InvalidActivity(f"Too many decimal places for {key}.")
            value = format(number, "f")
        elif kind == "choice":
            if value not in [option["id"] for option in field["options"]]:
                raise InvalidActivity(f"Invalid option for {key}.")
        result[key] = value
    return result
