"""Clock-independent validation and transition rules."""

from datetime import timedelta


def preset_values(reason, minutes):
    reason = reason.strip()
    if (
        not reason
        or len(reason) > 255
        or isinstance(minutes, bool)
        or not isinstance(minutes, int)
        or not 1 <= minutes <= 1440
    ):
        raise ValueError("Invalid countdown preset")
    return reason, minutes * 60


def terminal_values(started_at, due_at, now, cancel=False):
    if now < started_at:
        raise ValueError("Clock precedes start")
    if now >= due_at:
        return {"status": "completed", "ended_at": due_at, "finalized_at": now}
    if cancel:
        return {"status": "cancelled", "ended_at": now, "finalized_at": now}
    return None


def deadline(started_at, seconds):
    return started_at + timedelta(seconds=seconds)
