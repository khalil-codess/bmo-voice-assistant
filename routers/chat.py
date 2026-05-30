from fastapi import APIRouter, Depends, Header, WebSocket, WebSocketDisconnect
from core.ws_manager import manager
from services import auth_store, chat_store, llm
import json
import time

router = APIRouter(prefix="/chat", tags=["chat"])


def _thread_title(message: str) -> str:
    clean = " ".join(message.split())
    return (clean[:34] + "...") if len(clean) > 34 else (clean or "Nouvelle discussion")


@router.websocket("/ws")
async def chat_websocket(websocket: WebSocket):
    """
    WebSocket pour le chatbot texte (interface web).

    Client envoie:  {"message": "Bonjour BMO", "session_id": "abc123"}
    BMO répond:     {"type": "token", "content": "Bon"}  (streaming)
                    {"type": "token", "content": "jour"}
                    {"type": "done", "content": ""}      (fin)
    """
    conn_id = await manager.connect(websocket)
    try:
        while True:
            raw = await websocket.receive_text()
            data = json.loads(raw)

            user_message = data.get("message", "").strip()
            session_id = data.get("session_id", conn_id)
            user = auth_store.get_user_by_token(data.get("auth_token"))
            user_id = user["id"] if user else "default"

            if not user_message:
                continue

            print(f"[CHAT] [{session_id}] User: {user_message}")

            # Streamer les tokens un par un
            async for token in llm.chat_stream(session_id, user_message, user_id):
                await manager.send_text(conn_id, json.dumps({
                    "type": "token",
                    "content": token
                }))

            # Signaler la fin du message
            await manager.send_text(conn_id, json.dumps({
                "type": "done",
                "content": ""
            }))

    except WebSocketDisconnect:
        manager.disconnect(conn_id)


@router.post("/message")
async def chat_http(body: dict, authorization: str | None = Header(default=None)):
    """
    Endpoint HTTP simple pour tester sans WebSocket.
    Body: {"message": "...", "session_id": "..."}
    """
    message = body.get("message", "")
    session_id = body.get("session_id", "default")
    user_id = auth_store.optional_user_id(authorization)

    if not message:
        return {"error": "message is required"}

    response = await llm.chat_once(session_id, message, user_id)
    thread = chat_store.get_thread(session_id, user_id)
    messages = thread["messages"] if thread else []
    title = thread["title"] if thread else _thread_title(message)
    now_label = time.strftime("%H:%M")
    messages.extend([
        {"role": "user", "text": message, "time": now_label},
        {"role": "bmo", "text": response, "time": now_label},
    ])
    chat_store.upsert_thread(session_id, title, messages, user_id)
    return {"response": response, "session_id": session_id}


@router.delete("/history/{session_id}")
async def clear_history(session_id: str):
    """Effacer l'historique d'une session."""
    llm.clear_history(session_id)
    return {"status": "cleared", "session_id": session_id}


@router.get("/threads")
async def list_chat_threads(user: dict = Depends(auth_store.require_user)):
    return {"threads": chat_store.list_threads(user["id"]), "database": chat_store.export_path()}


@router.post("/threads")
async def create_chat_thread(body: dict, user: dict = Depends(auth_store.require_user)):
    thread_id = body.get("id") or f"thread-{int(time.time() * 1000)}"
    title = body.get("title") or "Nouvelle discussion"
    return chat_store.upsert_thread(thread_id, title, body.get("messages") or [], user["id"])


@router.get("/threads/{thread_id}")
async def get_chat_thread(thread_id: str, user: dict = Depends(auth_store.require_user)):
    thread = chat_store.get_thread(thread_id, user["id"])
    if thread:
        return thread
    return chat_store.upsert_thread(thread_id, user_id=user["id"])


@router.put("/threads/{thread_id}")
async def save_chat_thread(thread_id: str, body: dict, user: dict = Depends(auth_store.require_user)):
    title = body.get("title") or "Nouvelle discussion"
    messages = body.get("messages") or []
    return chat_store.upsert_thread(thread_id, title, messages, user["id"])


@router.delete("/threads/{thread_id}")
async def delete_chat_thread(thread_id: str, user: dict = Depends(auth_store.require_user)):
    deleted = chat_store.delete_thread(thread_id, user["id"])
    llm.clear_history(thread_id)
    return {"deleted": deleted, "thread_id": thread_id}
