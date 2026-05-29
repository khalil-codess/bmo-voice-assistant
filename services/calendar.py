import json
import re
import uuid
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from typing import List, Optional

import httpx

from core.config import settings


def create_event(title: str, start: datetime, remind_minutes: int = 10) -> dict:
    event = {
        "id": str(uuid.uuid4()),
        "title": title.strip() or "Untitled event",
        "start": start.isoformat(),
        "remind_minutes": max(0, int(remind_minutes)),
        "reminded": False,
        "source": "local",
    }
    events = _load_local_events()
    events.append(event)
    _save_local_events(events)
    return event


async def today_events() -> List[dict]:
    today = date.today()
    events = _events_for_day(_load_local_events(), today)
    events.extend(await _ics_events_for_day(today))
    return sorted(events, key=lambda item: item["start"])


def due_reminders(now: Optional[datetime] = None) -> List[dict]:
    now = now or datetime.now()
    events = _load_local_events()
    due = []
    changed = False

    for event in events:
        if event.get("reminded"):
            continue
        start = _parse_iso_datetime(event["start"])
        remind_at = start - timedelta(minutes=int(event.get("remind_minutes", 10)))
        if remind_at <= now <= start:
            event["reminded"] = True
            due.append(_normalize_event(event))
            changed = True

    if changed:
        _save_local_events(events)
    return due


def parse_create_event_request(message: str) -> dict:
    start_date = _parse_requested_date(message)
    start_time = _parse_requested_time(message)
    title = _parse_title(message)
    remind_minutes = _parse_remind_minutes(message)

    return {
        "title": title,
        "start": datetime.combine(start_date, start_time) if start_date and start_time else None,
        "remind_minutes": remind_minutes,
    }


async def calendar_summary() -> str:
    reminders = due_reminders()
    events = await today_events()

    lines = []
    if reminders:
        lines.append("Reminders due now:")
        for event in reminders:
            lines.append(f"- {event['title']} at {event['start'].strftime('%H:%M')}")

    if not events:
        lines.append("No calendar event found for today.")
        return "\n".join(lines)

    lines.append("Today's calendar:")
    for event in events[:10]:
        reminder = event.get("remind_minutes")
        reminder_text = f", reminder {reminder} min before" if reminder is not None else ""
        lines.append(f"- {event['start'].strftime('%H:%M')}: {event['title']}{reminder_text}")
    return "\n".join(lines)


def create_event_from_message(message: str) -> str:
    parsed = parse_create_event_request(message)
    missing = []
    if not parsed["title"]:
        missing.append("event title")
    if not parsed["start"]:
        missing.append("date and time")
    if missing:
        return (
            "I can create the calendar event. Please give me the "
            + ", ".join(missing)
            + ". Example: create event tomorrow at 3pm called dentist remind me 10 minutes before."
        )

    event = create_event(
        title=parsed["title"],
        start=parsed["start"],
        remind_minutes=parsed["remind_minutes"],
    )
    start = _parse_iso_datetime(event["start"])
    return (
        f"Calendar event created: {event['title']} on {start.strftime('%Y-%m-%d at %H:%M')}. "
        f"I will remind you {event['remind_minutes']} minutes before."
    )


def _load_local_events() -> List[dict]:
    path = _calendar_path()
    if not path.exists():
        return []
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []


def _save_local_events(events: List[dict]) -> None:
    path = _calendar_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(events, indent=2), encoding="utf-8")


def _calendar_path() -> Path:
    return Path(settings.LOCAL_CALENDAR_PATH)


def _events_for_day(events: List[dict], target_day: date) -> List[dict]:
    normalized = []
    for event in events:
        start = _parse_iso_datetime(event["start"])
        if start.date() == target_day:
            normalized.append(_normalize_event(event))
    return normalized


def _normalize_event(event: dict) -> dict:
    return {
        "id": event.get("id", ""),
        "title": event.get("title", "Untitled event"),
        "start": _parse_iso_datetime(event["start"]),
        "remind_minutes": event.get("remind_minutes"),
        "source": event.get("source", "local"),
    }


async def _ics_events_for_day(target_day: date) -> List[dict]:
    if not settings.CALENDAR_ICS_URL:
        return []
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.get(settings.CALENDAR_ICS_URL)
            response.raise_for_status()
    except Exception:
        return []

    events = []
    for block in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", response.text, re.DOTALL):
        title = _ics_value(block, "SUMMARY") or "Untitled event"
        dtstart = _ics_value(block, "DTSTART")
        if not dtstart:
            continue
        start = _parse_ics_datetime(dtstart)
        if start and start.date() == target_day:
            events.append({"id": "", "title": title, "start": start, "source": "ics"})
    return events


def _parse_requested_date(message: str) -> Optional[date]:
    lower = message.lower()
    if "tomorrow" in lower or "demain" in lower:
        return date.today() + timedelta(days=1)
    if "today" in lower or "aujourd" in lower:
        return date.today()

    iso_match = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", message)
    if iso_match:
        return datetime.strptime(iso_match.group(1), "%Y-%m-%d").date()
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


def _parse_title(message: str) -> str:
    match = re.search(r"\b(?:called|named|title|about|pour|appelé|appele|nommé|nomme)\s+(?P<title>.+?)(?:\s+\bremind\b|\s+\brappel\b|\s+\brappelle\b|$)", message, re.IGNORECASE)
    if match:
        return match.group("title").strip(" .")

    cleaned = re.sub(r"\b(create|add|schedule|calendar|event|meeting|appointment|rendez-vous|today|tomorrow|cree|crée|ajoute|planifie|calendrier|evenement|événement|reunion|réunion|aujourd'hui|aujourd|demain)\b", " ", message, flags=re.IGNORECASE)
    cleaned = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", " ", cleaned)
    cleaned = re.sub(r"\b(?:at|a|à)?\s*\d{1,2}(?::\d{2})?\s*(?:am|pm)?\b", " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\b(remind|rappel|rappelle).*$", " ", cleaned, flags=re.IGNORECASE)
    return " ".join(cleaned.split()).strip(" .")


def _parse_remind_minutes(message: str) -> int:
    match = re.search(r"\b(?:remind(?: me)?|rappelle-moi|rappelle moi|rappel)\s+(\d+)\s*(minute|min|minutes|hour|hours|heure|heures)", message, re.IGNORECASE)
    if not match:
        return 10
    value = int(match.group(1))
    unit = match.group(2).lower()
    return value * 60 if unit.startswith("hour") or unit.startswith("heure") else value


def _parse_iso_datetime(value: str) -> datetime:
    return datetime.fromisoformat(value)


def _ics_value(block: str, field: str) -> Optional[str]:
    match = re.search(rf"^{field}(?:;[^:]*)?:(.+)$", block, re.MULTILINE)
    if not match:
        return None
    return match.group(1).replace("\\,", ",").replace("\\n", " ").strip()


def _parse_ics_datetime(value: str) -> Optional[datetime]:
    value = value.strip()
    try:
        if len(value) == 8:
            return datetime.combine(datetime.strptime(value, "%Y%m%d").date(), time.min)
        if value.endswith("Z"):
            return datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc).astimezone()
        return datetime.strptime(value[:15], "%Y%m%dT%H%M%S")
    except ValueError:
        return None
