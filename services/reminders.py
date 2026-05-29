import json
import re
import uuid
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import List, Optional

from core.config import settings


def create_reminder(text: str, due_at: datetime) -> dict:
    reminder = {
        "id": str(uuid.uuid4()),
        "text": text.strip() or "Reminder",
        "due_at": due_at.isoformat(),
        "done": False,
    }
    reminders = _load_reminders()
    reminders.append(reminder)
    _save_reminders(reminders)
    return reminder


def create_reminder_from_message(message: str) -> str:
    parsed = parse_reminder_request(message)
    missing = []
    if not parsed["text"]:
        missing.append("what to remind you about")
    if not parsed["due_at"]:
        missing.append("when to remind you")
    if missing:
        return (
            "I can set a reminder. Please tell me "
            + " and ".join(missing)
            + ". Example: remind me in 10 minutes to drink water."
        )

    reminder = create_reminder(parsed["text"], parsed["due_at"])
    due_at = _parse_iso_datetime(reminder["due_at"])
    return f"Reminder set for {due_at.strftime('%Y-%m-%d at %H:%M')}: {reminder['text']}."


def due_reminders(now: Optional[datetime] = None) -> List[dict]:
    now = now or datetime.now()
    reminders = _load_reminders()
    due = []
    changed = False

    for reminder in reminders:
        if reminder.get("done"):
            continue
        due_at = _parse_iso_datetime(reminder["due_at"])
        if due_at <= now:
            reminder["done"] = True
            due.append(_normalize_reminder(reminder))
            changed = True

    if changed:
        _save_reminders(reminders)
    return due


def list_active_reminders() -> List[dict]:
    return [
        _normalize_reminder(reminder)
        for reminder in _load_reminders()
        if not reminder.get("done")
    ]


def parse_reminder_request(message: str) -> dict:
    return {
        "text": _parse_text(message),
        "due_at": _parse_due_at(message),
    }


def format_due_reminders() -> str:
    due = due_reminders()
    if not due:
        return "No reminders are due right now."
    lines = ["Reminders due now:"]
    for reminder in due:
        lines.append(f"- {reminder['text']}")
    return "\n".join(lines)


def format_active_reminders() -> str:
    active = list_active_reminders()
    if not active:
        return "You have no active reminders."
    lines = ["Active reminders:"]
    for reminder in sorted(active, key=lambda item: item["due_at"]):
        lines.append(f"- {reminder['due_at'].strftime('%Y-%m-%d %H:%M')}: {reminder['text']}")
    return "\n".join(lines)


def _parse_due_at(message: str) -> Optional[datetime]:
    relative = re.search(
        r"\b(?:in|after|dans)\s+(\d+)\s*(second|seconds|sec|secs|seconde|secondes|minute|minutes|min|hour|hours|heure|heures|day|days|jour|jours)\b",
        message,
        re.IGNORECASE,
    )
    if relative:
        value = int(relative.group(1))
        unit = relative.group(2).lower()
        if unit.startswith("sec"):
            return datetime.now() + timedelta(seconds=value)
        if unit.startswith("hour") or unit.startswith("heure"):
            return datetime.now() + timedelta(hours=value)
        if unit.startswith("day") or unit.startswith("jour"):
            return datetime.now() + timedelta(days=value)
        return datetime.now() + timedelta(minutes=value)

    requested_date = _parse_requested_date(message)
    requested_time = _parse_requested_time(message)
    if requested_time:
        return datetime.combine(requested_date, requested_time)
    return None


def _parse_requested_date(message: str) -> date:
    lower = message.lower()
    if "tomorrow" in lower or "demain" in lower:
        return date.today() + timedelta(days=1)
    return date.today()


def _parse_requested_time(message: str) -> Optional[time]:
    french_time = re.search(r"\b(\d{1,2})h(?:(\d{2}))?\b", message, re.IGNORECASE)
    if french_time:
        hour = int(french_time.group(1))
        minute = int(french_time.group(2) or 0)
        if hour > 23 or minute > 59:
            return None
        return time(hour, minute)

    french_colon_time = re.search(r"\b(?:à|a)\s*(\d{1,2}):(\d{2})\b", message, re.IGNORECASE)
    if french_colon_time:
        hour = int(french_colon_time.group(1))
        minute = int(french_colon_time.group(2))
        if hour > 23 or minute > 59:
            return None
        return time(hour, minute)

    match = re.search(
        r"\b(?:at|a|à)\s*(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\b|\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b",
        message,
        re.IGNORECASE,
    )
    if not match:
        return None

    hour = int(match.group(1) or match.group(4))
    minute = int(match.group(2) or match.group(5) or 0)
    period = (match.group(3) or match.group(6) or "").lower()
    if period == "pm" and hour < 12:
        hour += 12
    if period == "am" and hour == 12:
        hour = 0
    if hour > 23 or minute > 59:
        return None
    return time(hour, minute)


def _parse_text(message: str) -> str:
    match = re.search(r"\bpour\s+(.+)$", message, re.IGNORECASE)
    if match:
        return _clean_text(match.group(1))

    match = re.search(r"\bto\s+(.+)$", message, re.IGNORECASE)
    if match:
        return _clean_text(match.group(1))

    match = re.search(r"\b(?:de|d'|à|a)\s+(.+)$", message, re.IGNORECASE)
    if match:
        return _clean_text(match.group(1))

    match = re.search(r"\bpour\s+(.+)$", message, re.IGNORECASE)
    if match:
        return _clean_text(match.group(1))

    match = re.search(r"\babout\s+(.+)$", message, re.IGNORECASE)
    if match:
        return _clean_text(match.group(1))

    cleaned = re.sub(r"\b(remind me|set reminder|set alarm|alarm|reminder|rappelle-moi|rappelle moi|mets un rappel|mettre un rappel|alarme|rappel)\b", " ", message, flags=re.IGNORECASE)
    cleaned = re.sub(r"\b(?:in|after|dans)\s+\d+\s*(second|seconds|sec|secs|seconde|secondes|minute|minutes|min|hour|hours|heure|heures|day|days|jour|jours)\b", " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\b(?:today|tomorrow|demain)\b", " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\b(?:at|a|à)\s*\d{1,2}(?::\d{2})?\s*(?:am|pm)?\b", " ", cleaned, flags=re.IGNORECASE)
    return _clean_text(cleaned)


def _clean_text(value: str) -> str:
    value = re.sub(r"\b(?:in|after|dans|at|today|tomorrow|demain)\b.*$", "", value, flags=re.IGNORECASE)
    value = re.sub(r"\bpour\s+", "", value, flags=re.IGNORECASE)
    return " ".join(value.strip(" .?!").split())


def _load_reminders() -> List[dict]:
    path = _reminders_path()
    if not path.exists():
        return []
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []


def _save_reminders(reminders: List[dict]) -> None:
    path = _reminders_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(reminders, indent=2), encoding="utf-8")


def _reminders_path() -> Path:
    return Path(settings.LOCAL_REMINDERS_PATH)


def _normalize_reminder(reminder: dict) -> dict:
    return {
        "id": reminder.get("id", ""),
        "text": reminder.get("text", "Reminder"),
        "due_at": _parse_iso_datetime(reminder["due_at"]),
    }


def _parse_iso_datetime(value: str) -> datetime:
    return datetime.fromisoformat(value)
