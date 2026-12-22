"""User-facing error text that cannot leak credentials.

Several services reach third-party APIs with the secret inside the URL: the
OpenWeatherMap key as `?appid=...`, and the private iCal calendar URL in its
entirety. httpx puts the full request URL into its exception text, so handing
`str(exc)` back to the caller printed those secrets straight into the chat
window -- and, because chat history is persisted, into PostgreSQL with it.

Observed with the placeholder key still in place:

    I could not read the weather: Client error '401 Unauthorized' for url
    'https://api.openweathermap.org/data/2.5/weather?q=Tunis
     &appid=your_openweather_api_key&units=metric'

With a real key in `.env` that line is the key itself, and a misspelled city
is enough to trigger it.

The rule here: the full exception goes to the server console, where the
operator can read it; the caller gets the shape of the failure and nothing
that could be a credential.
"""

from __future__ import annotations

import imaplib
import smtplib

import httpx


def safe_message(prefix: str, exc: Exception) -> str:
    """Describe a failure without repeating anything secret.

    `prefix` is the human sentence ("I could not read the weather"); what gets
    appended is only the kind of failure, never the exception's own text,
    because that is where the URL lives.
    """
    # Full detail, console only. Never returned to the caller.
    print(f"[ERROR] {prefix}: {exc!r}")

    if isinstance(exc, httpx.HTTPStatusError):
        status = exc.response.status_code
        if status in (401, 403):
            return f"{prefix}: the service rejected the credentials (HTTP {status}). Check the key in .env."
        if status == 404:
            return f"{prefix}: the service found nothing for that request (HTTP 404)."
        return f"{prefix}: the service returned HTTP {status}."

    if isinstance(exc, httpx.TimeoutException):
        return f"{prefix}: the request timed out."

    if isinstance(exc, httpx.RequestError):
        return f"{prefix}: the service could not be reached."

    # Mail. imaplib and smtplib report the server's own response, which names
    # the account and sometimes the host. The password is not in there, but
    # none of it is worth showing a user either -- "authentication failed" is
    # the useful part, and the console log holds the rest.
    if isinstance(exc, smtplib.SMTPAuthenticationError):
        return f"{prefix}: the mail server rejected the login. Check MAIL_USERNAME and MAIL_PASSWORD in .env."
    if isinstance(exc, smtplib.SMTPRecipientsRefused):
        return f"{prefix}: the mail server refused the recipient address."
    if isinstance(exc, smtplib.SMTPException):
        return f"{prefix}: the mail server refused the request ({type(exc).__name__})."
    if isinstance(exc, imaplib.IMAP4.error):
        return f"{prefix}: the mail server rejected the request. Check MAIL_USERNAME and MAIL_PASSWORD in .env."

    # Socket-level: wrong host, wrong port, no network, TLS failure.
    if isinstance(exc, OSError):
        return f"{prefix}: the mail server could not be reached. Check MAIL_IMAP_HOST and MAIL_SMTP_HOST in .env."

    # SDK errors (groq, and anything openai-shaped) carry the HTTP status on
    # the exception or its response. Reading it off generically avoids
    # importing each SDK here.
    status = getattr(getattr(exc, "response", None), "status_code", None)
    if not isinstance(status, int):
        status = getattr(exc, "status_code", None)
    if isinstance(status, int):
        if status in (401, 403):
            return f"{prefix}: the service rejected the credentials (HTTP {status}). Check the key in .env."
        if status == 404:
            return f"{prefix}: the model or endpoint was not found (HTTP 404). Check the model name in .env."
        if status == 400:
            return f"{prefix}: the service rejected the request as invalid (HTTP 400)."
        if status == 429:
            return f"{prefix}: the service is rate limiting (HTTP 429). Try again shortly."
        return f"{prefix}: the service returned HTTP {status}."

    return f"{prefix}: unexpected {type(exc).__name__}."
