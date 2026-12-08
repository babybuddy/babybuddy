"""Treatment intent and alert origins, independent of transport and storage."""


def validate_mode(mode, interval, daily_times):
    if mode not in ("scheduled", "when_needed", "manual"):
        raise ValueError("Choose a valid treatment mode.")
    if mode == "manual" and (interval is not None or daily_times):
        raise ValueError("A record-only treatment cannot have a schedule.")
    if mode == "when_needed" and (interval is None or daily_times):
        raise ValueError("As-needed reminders require an interval.")


def alert_origin(start, activated_at):
    return max(start, activated_at) if activated_at is not None else start
