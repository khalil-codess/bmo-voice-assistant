import asyncio
import email
import imaplib
import re
import smtplib
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from email.header import decode_header
from email.message import EmailMessage
from email.utils import formataddr
from typing import List, Optional

import httpx

from core.config import settings
from core.errors import safe_message
from services import calendar
from services import contacts
from services import knowledge
from services import reminders
from services import weather


@dataclass
class ToolResult:
    handled: bool
    content: str = ""


EMAIL_PATTERNS = (
    "check mail",
    "check my mail",
    "check email",
    "check my email",
    "inbox",
    "unread email",
    "unread mail",
    "verifie mes mails",
    "verifie mes emails",
    "vérifie mes mails",
    "vérifie mes emails",
    "regarde mes mails",
    "lis mes mails",
    "mes mails",
    "mes emails",
    "mes e-mails",
)

SEND_EMAIL_PATTERNS = (
    "send email",
    "send mail",
    "send an email",
    "send a mail",
    "envoie un mail",
    "envoyer un mail",
    "envoie un email",
    "envoyer un email",
    "envoie un e-mail",
    "envoyer un e-mail",
)

CALENDAR_PATTERNS = (
    "calendar",
    "agenda",
    "schedule",
    "meetings",
    "appointments",
    "calendrier",
    "rendez-vous",
    "reunion",
    "réunion",
)

CREATE_CALENDAR_PATTERNS = (
    "create event",
    "add event",
    "schedule event",
    "create meeting",
    "add meeting",
    "schedule meeting",
    "new appointment",
    "rendez-vous",
    "cree un evenement",
    "crée un événement",
    "ajoute un evenement",
    "ajoute un événement",
    "planifie une reunion",
    "planifie une réunion",
    "cree un rendez-vous",
    "crée un rendez-vous",
    "ajoute un rendez-vous",
)

REMINDER_PATTERNS = (
    "reminders",
    "reminder",
    "remind me",
    "set reminder",
    "alarm",
    "set alarm",
    "rappels",
    "rappel",
    "rappelle-moi",
    "rappelle moi",
    "mets un rappel",
    "mettre un rappel",
    "alarme",
)

WEATHER_PATTERNS = (
    "weather",
    "umbrella",
    "rain today",
    "forecast",
    "meteo",
    "météo",
    "temps",
    "quel temps",
    "il fait",
    "météo",
    "pluie",
    "parapluie",
)

def detect_tool_request(message: str) -> Optional[str]:
    normalized = message.lower()
    if knowledge.lookup_local_fact(message).matched:
        return "knowledge"
    if any(pattern in normalized for pattern in SEND_EMAIL_PATTERNS):
        return "send_email"
    if any(pattern in normalized for pattern in EMAIL_PATTERNS):
        return "email"
    if any(pattern in normalized for pattern in CREATE_CALENDAR_PATTERNS):
        return "create_calendar"
    if any(
        pattern in normalized
        for pattern in (
            "remind me",
            "set reminder",
            "set alarm",
            "rappelle-moi",
            "rappelle moi",
            "mets un rappel",
            "mettre un rappel",
            "mets une alarme",
        )
    ):
        return "create_reminder"
    if any(pattern in normalized for pattern in REMINDER_PATTERNS):
        return "reminders"
    if any(pattern in normalized for pattern in CALENDAR_PATTERNS):
        return "calendar"
    if any(pattern in normalized for pattern in WEATHER_PATTERNS):
        return "weather"
    return None


async def run_tool_for_message(message: str, profile_id: str = "default") -> ToolResult:
    tool_name = detect_tool_request(message)
    if tool_name == "knowledge":
        return ToolResult(True, knowledge.lookup_local_fact(message).content)
    if tool_name == "send_email":
        parsed = parse_send_email_request(message)
        if not parsed:
            return ToolResult(
                True,
                "To send an email, use: send email to someone@example.com subject Your subject body Your message.",
            )
        return ToolResult(True, await send_email(**parsed))
    if tool_name == "email":
        return ToolResult(True, await check_recent_email())
    if tool_name == "create_calendar":
        return ToolResult(True, calendar.create_event_from_message(message))
    if tool_name == "create_reminder":
        return ToolResult(True, reminders.create_reminder_from_message(message))
    if tool_name == "reminders":
        reminder_lines = []
        due_personal = reminders.due_reminders()
        due_calendar = calendar.due_reminders()
        if not due_personal and not due_calendar:
            return ToolResult(True, reminders.format_active_reminders())
        if due_personal:
            reminder_lines.append("Personal reminders due now:")
            for reminder in due_personal:
                reminder_lines.append(f"- {reminder['text']}")
        if due_calendar:
            reminder_lines.append("Calendar reminders due now:")
            for event in due_calendar:
                reminder_lines.append(f"- {event['title']} at {event['start'].strftime('%H:%M')}")
        return ToolResult(True, "\n".join(reminder_lines))
    if tool_name == "calendar":
        return ToolResult(True, await calendar.calendar_summary())
    if tool_name == "weather":
        return ToolResult(True, await weather.weather_summary(message))
    return ToolResult(False)


def parse_profile_request(message: str) -> dict:
    patterns = (
        ("name", r"\bmy name is\s+(.+)$"),
        ("name", r"\bcall me\s+(.+)$"),
        ("name", r"\bmon nom est\s+(.+)$"),
        ("name", r"\bje m['’]?appelle\s+(.+)$"),
        ("city", r"\bi live in\s+(.+)$"),
        ("city", r"\bmy city is\s+(.+)$"),
        ("city", r"\bj['’]?habite\s+(?:a|à|en)?\s*(.+)$"),
        ("city", r"\bma ville est\s+(.+)$"),
        ("preferred_language", r"\bmy preferred language is\s+(.+)$"),
        ("preferred_language", r"\bma langue preferee est\s+(.+)$"),
        ("preferred_language", r"\bma langue préférée est\s+(.+)$"),
        ("default_weather_city", r"\bmy default weather city is\s+(.+)$"),
    )
    result = {}
    for key, pattern in patterns:
        match = re.search(pattern, message, re.IGNORECASE)
        if match:
            result[key] = _clean_profile_value(match.group(1))
    return result


def _clean_profile_value(value: str) -> str:
    return " ".join(value.strip(" .?!").split())[:160]


async def check_recent_email(limit: int = 5) -> str:
    if not settings.MAIL_IMAP_HOST or not settings.MAIL_USERNAME or not settings.MAIL_PASSWORD:
        return (
            "Email is not configured yet. Set MAIL_IMAP_HOST, MAIL_USERNAME, "
            "MAIL_PASSWORD, and optionally MAIL_FOLDER in .env."
        )

    return await asyncio.to_thread(_check_recent_email_sync, limit)


def _check_recent_email_sync(limit: int) -> str:
    try:
        with imaplib.IMAP4_SSL(settings.MAIL_IMAP_HOST, settings.MAIL_IMAP_PORT) as client:
            client.login(settings.MAIL_USERNAME, settings.MAIL_PASSWORD)
            client.select(settings.MAIL_FOLDER)
            status, data = client.search(None, "UNSEEN")
            if status != "OK":
                return "I could not read the inbox right now."

            ids = data[0].split()[-limit:]
            if not ids:
                return "No unread email found."

            lines = [f"Unread email: {len(ids)} latest message(s)."]
            for msg_id in reversed(ids):
                status, payload = client.fetch(msg_id, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
                if status != "OK" or not payload or not payload[0]:
                    continue
                raw_headers = payload[0][1]
                message = email.message_from_bytes(raw_headers)
                sender = _decode_header(message.get("From", "Unknown sender"))
                subject = _decode_header(message.get("Subject", "No subject"))
                sent_at = _decode_header(message.get("Date", "Unknown date"))
                lines.append(f"- From {sender}: {subject} ({sent_at})")

            return "\n".join(lines)
    except Exception as exc:
        # Not str(exc): imaplib puts the server's raw response here.
        return safe_message("I could not check email", exc)


def parse_send_email_request(message: str) -> dict:
    normalized = message.strip()
    email_match = re.search(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", normalized)
    contact_match = contacts.find_contact_in_message(normalized)
    no_subject = re.search(r"\b(?:no|without)\s+subject\b|\bsans\s+sujet\b", normalized, re.IGNORECASE)
    subject_match = None
    if not no_subject:
        subject_match = re.search(
            r"\b(?:subject|sujet)\s+(?P<subject>.+?)(?:\s+\bbody\b|\s+\bmessage\b|\s+\btell\b|\s+\bdis\b|$)",
            normalized,
            re.IGNORECASE | re.DOTALL,
        )
    body_match = re.search(
        r"\b(?:body|message|contenu)\s+(?P<body>.+)$",
        normalized,
        re.IGNORECASE | re.DOTALL,
    )
    if not body_match:
        body_match = re.search(
            r"\b(?:tell|dis)\s+(?:him|her|them|lui|leur|[A-Za-z]+)\s+(?P<body>.+)$",
            normalized,
            re.IGNORECASE | re.DOTALL,
        )
    if not body_match:
        body_match = re.search(
            r"\bdis-(?:lui|leur)\s+(?P<body>.+)$",
            normalized,
            re.IGNORECASE | re.DOTALL,
        )
    if not body_match:
        body_match = re.search(
            r"\b(?:saying|that says|with text)\s+(?P<body>.+)$",
            normalized,
            re.IGNORECASE | re.DOTALL,
        )

    return {
        "to_email": email_match.group(0).strip(" ,;") if email_match else (contact_match[1] if contact_match else ""),
        "subject": subject_match.group("subject").strip() if subject_match else "",
        "body": body_match.group("body").strip() if body_match else "",
    }


async def send_email(to_email: str, subject: str, body: str) -> str:
    missing = []
    if not settings.MAIL_SMTP_HOST:
        missing.append("MAIL_SMTP_HOST")
    if not settings.MAIL_USERNAME:
        missing.append("MAIL_USERNAME")
    if not settings.MAIL_PASSWORD:
        missing.append("MAIL_PASSWORD")
    if missing:
        return f"Email sending is not configured yet. Missing: {', '.join(missing)}."

    if not to_email or "@" not in to_email:
        return "I need a valid recipient email address."
    if not body:
        return "I need an email body."

    return await asyncio.to_thread(_send_email_sync, to_email, subject, body)


def _send_email_sync(to_email: str, subject: str, body: str) -> str:
    try:
        message = EmailMessage()
        message["From"] = (
            formataddr((settings.MAIL_FROM_NAME, settings.MAIL_USERNAME))
            if settings.MAIL_FROM_NAME
            else settings.MAIL_USERNAME
        )
        message["To"] = to_email
        message["Subject"] = subject
        message.set_content(body)

        with smtplib.SMTP(settings.MAIL_SMTP_HOST, settings.MAIL_SMTP_PORT) as client:
            client.starttls()
            client.login(settings.MAIL_USERNAME, settings.MAIL_PASSWORD)
            client.send_message(message)

        return f"Email sent to {to_email}."
    except Exception as exc:
        # Not str(exc): smtplib puts the server's raw response here.
        return safe_message("I could not send the email", exc)


async def check_calendar(days: int = 1) -> str:
    if not settings.CALENDAR_ICS_URL:
        return "Calendar is not configured yet. Set CALENDAR_ICS_URL in .env."

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.get(settings.CALENDAR_ICS_URL)
            response.raise_for_status()
    except Exception as exc:
        # Not str(exc): CALENDAR_ICS_URL is itself the secret -- anyone
        # holding it can read the whole calendar -- and httpx includes the
        # full URL in its exception text.
        return safe_message("I could not read the calendar", exc)

    events = _parse_ics_events(response.text)
    today = date.today()
    until = today + timedelta(days=days)
    upcoming = [event for event in events if today <= event["start"].date() <= until]
    upcoming.sort(key=lambda event: event["start"])

    if not upcoming:
        return "No calendar event found for today."

    lines = ["Calendar events:"]
    for event in upcoming[:8]:
        start = event["start"].strftime("%H:%M")
        summary = event["summary"] or "Untitled event"
        lines.append(f"- {start}: {summary}")
    return "\n".join(lines)


def _decode_header(value: str) -> str:
    decoded_parts = decode_header(value)
    chunks: List[str] = []
    for part, charset in decoded_parts:
        if isinstance(part, bytes):
            chunks.append(part.decode(charset or "utf-8", errors="replace"))
        else:
            chunks.append(part)
    return "".join(chunks).strip()


def _parse_ics_events(raw_ics: str) -> List[dict]:
    events: List[dict] = []
    for block in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", raw_ics, re.DOTALL):
        summary = _ics_value(block, "SUMMARY") or ""
        dtstart = _ics_value(block, "DTSTART")
        if not dtstart:
            continue
        start = _parse_ics_datetime(dtstart)
        if start:
            events.append({"summary": summary, "start": start})
    return events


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
