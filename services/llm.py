from groq import AsyncGroq
from core.config import settings
from typing import AsyncGenerator, List, Dict
from services import tools

client = AsyncGroq(api_key=settings.GROQ_API_KEY)

conversation_histories: Dict[str, List[Dict]] = {}
pending_email_drafts: Dict[str, Dict[str, str]] = {}

def _language_instruction(user_message: str) -> str:
    french_markers = (
        "bonjour", "salut", "merci", "rappelle", "météo", "meteo", "mail",
        "calendrier", "aujourd", "demain", "quoi", "comment", "pourquoi",
        "est-ce", "je ", "tu ", "il ", "elle ", "mes ", "mon ", "ma ",
    )
    lowered = user_message.lower()
    if any(marker in lowered for marker in french_markers):
        return "The latest user message is French. Reply in French only."
    return "The latest user message is English. Reply in English only."

def get_history(session_id: str) -> List[Dict]:
    if session_id not in conversation_histories:
        conversation_histories[session_id] = []
    return conversation_histories[session_id]

def clear_history(session_id: str):
    conversation_histories.pop(session_id, None)
    pending_email_drafts.pop(session_id, None)

def _missing_email_fields(draft: Dict[str, str]) -> List[str]:
    return [
        label
        for label, value in (
            ("recipient email", draft.get("to_email", "")),
            ("message body", draft.get("body", "")),
        )
        if not value
    ]

def _update_email_draft(session_id: str, user_message: str) -> Dict[str, str]:
    draft = pending_email_drafts.setdefault(session_id, {"to_email": "", "subject": "", "body": ""})
    parsed = tools.parse_send_email_request(user_message)
    for key in ("to_email", "subject", "body"):
        if parsed.get(key):
            draft[key] = parsed[key]
    return draft

async def _handle_email_draft(session_id: str, user_message: str) -> str:
    draft = _update_email_draft(session_id, user_message)
    missing = _missing_email_fields(draft)
    if missing:
        return "I can send it. Please give me the " + ", ".join(missing) + "."

    result = await tools.send_email(
        to_email=draft["to_email"],
        subject=draft["subject"],
        body=draft["body"],
    )
    pending_email_drafts.pop(session_id, None)
    return result

async def chat_stream(session_id: str, user_message: str, profile_id: str = "default") -> AsyncGenerator[str, None]:
    history = get_history(session_id)
    history.append({"role": "user", "content": user_message})

    tool_name = tools.detect_tool_request(user_message)
    if tool_name == "send_email" or session_id in pending_email_drafts:
        response = await _handle_email_draft(session_id, user_message)
        history.append({"role": "assistant", "content": response})
        yield response
        return

    tool_result = await tools.run_tool_for_message(user_message, profile_id)
    if tool_result.handled:
        history.append({"role": "assistant", "content": tool_result.content})
        yield tool_result.content
        return

    messages = [
        {"role": "system", "content": settings.BMO_PERSONA},
        {"role": "system", "content": _language_instruction(user_message)},
    ]
    messages.extend(history[-20:])

    full_response = ""

    stream = await client.chat.completions.create(
        model=settings.GROQ_MODEL,
        messages=messages,
        max_tokens=512,
        temperature=0.7,
        stream=True,
    )

    async for chunk in stream:
        token = chunk.choices[0].delta.content
        if token:
            full_response += token
            yield token

    history.append({"role": "assistant", "content": full_response})

async def chat_once(session_id: str, user_message: str, profile_id: str = "default") -> str:
    full = ""
    async for token in chat_stream(session_id, user_message, profile_id):
        full += token
    return full
