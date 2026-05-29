import json
import re
from pathlib import Path
from typing import Dict, Optional

from core.config import settings


def load_contacts() -> Dict[str, str]:
    path = Path(settings.LOCAL_CONTACTS_PATH)
    if not path.exists():
        return {}
    try:
        raw_contacts = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}
    return {name.lower(): email for name, email in raw_contacts.items()}


def resolve_contact(name_or_email: str) -> Optional[str]:
    value = name_or_email.strip(" ,.;:").lower()
    if "@" in value:
        return value
    return load_contacts().get(value)


def find_contact_in_message(message: str) -> Optional[tuple[str, str]]:
    contacts = load_contacts()
    normalized = message.lower()
    for name, email in contacts.items():
        if re.search(rf"\b{re.escape(name)}\b", normalized):
            return name, email
    return None
