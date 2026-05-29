import json

from fastapi import APIRouter, Body, WebSocket, WebSocketDisconnect

from core.ws_manager import manager
from services import llm, stt, tts

router = APIRouter(prefix="/voice", tags=["voice"])


@router.post("/transcribe")
async def transcribe_audio(audio: bytes = Body(..., media_type="application/octet-stream")):
    transcript = await stt.transcribe(audio)
    return {"transcript": transcript}


@router.websocket("/ws")
async def voice_websocket(websocket: WebSocket):
    """
    Voice WebSocket for the Raspberry Pi client.

    Client sends WAV audio bytes. The backend transcribes them with Whisper,
    asks the LLM for a response, converts that response to MP3, then sends
    the MP3 bytes back to the client.
    """
    conn_id = await manager.connect(websocket)
    session_id = f"voice_{conn_id}"

    try:
        while True:
            data = await websocket.receive()

            if "text" in data:
                msg = json.loads(data["text"])
                if msg.get("type") == "ping":
                    await manager.send_text(conn_id, json.dumps({"type": "pong"}))
                elif msg.get("type") == "clear_history":
                    llm.clear_history(session_id)
                    await manager.send_text(conn_id, json.dumps({"type": "history_cleared"}))
                continue

            audio_bytes = data.get("bytes", b"")
            if not audio_bytes:
                continue

            await manager.send_text(conn_id, json.dumps({"type": "status", "content": "transcribing"}))
            transcript = await stt.transcribe(audio_bytes)

            if not transcript:
                await manager.send_text(conn_id, json.dumps({"type": "status", "content": "no_speech"}))
                continue

            await manager.send_text(conn_id, json.dumps({"type": "transcript", "content": transcript}))

            await manager.send_text(conn_id, json.dumps({"type": "status", "content": "thinking"}))
            response_text = await llm.chat_once(session_id, transcript)

            await manager.send_text(conn_id, json.dumps({"type": "response_text", "content": response_text}))

            await manager.send_text(conn_id, json.dumps({"type": "status", "content": "speaking"}))
            audio_response = await tts.synthesize(response_text)

            await manager.send_text(conn_id, json.dumps({"type": "audio_start", "format": "mp3"}))
            await manager.send_bytes(conn_id, audio_response)
            await manager.send_text(conn_id, json.dumps({"type": "audio_end", "format": "mp3"}))

    except WebSocketDisconnect:
        manager.disconnect(conn_id)
        llm.clear_history(session_id)
