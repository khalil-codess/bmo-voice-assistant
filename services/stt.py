"""Speech to text, either on Groq's servers or locally with Whisper.

The local backend loads Whisper through PyTorch: roughly 2.5 GB of
dependencies, and slow enough on a Raspberry Pi 4 that the README tells people
to drop to WHISPER_MODEL=tiny and accept worse transcription. Groq serves
whisper-large-v3-turbo through the same API key the assistant already uses for
chat, so the Pi sends audio rather than running a model.

Set STT_BACKEND=local to go back to on-device Whisper. It is the only part of
this assistant that works with no network, and the imports it needs are kept
inside the functions on purpose: choosing "groq" means torch never has to be
installed at all.
"""

import io
from typing import Optional

from groq import AsyncGroq

from core.config import settings
from core.errors import safe_message

_model = None
_client: Optional[AsyncGroq] = None


def _groq_client() -> AsyncGroq:
    """Built on first use, so an empty key fails at call time, not at import."""
    global _client
    if _client is None:
        _client = AsyncGroq(api_key=settings.GROQ_API_KEY)
    return _client


def get_model():
    """Load the local Whisper model. Only reached when STT_BACKEND=local."""
    global _model
    if _model is None:
        # Imported here deliberately: this is the line that pulls in torch.
        import whisper

        print(f"[STT] Loading local Whisper '{settings.WHISPER_MODEL}'...")
        _model = whisper.load_model(settings.WHISPER_MODEL)
        print("[STT] Ready.")
    return _model


async def _transcribe_groq(audio_bytes: bytes, language: str = None) -> str:
    if not settings.GROQ_API_KEY:
        print("[STT] GROQ_API_KEY is empty. Set it in .env, or use STT_BACKEND=local.")
        return ""

    try:
        # The bytes go up exactly as they arrived. Groq reads the format from
        # the filename, and the Pi client records WAV.
        response = await _groq_client().audio.transcriptions.create(
            file=("audio.wav", audio_bytes),
            model=settings.GROQ_STT_MODEL,
            language=language or None,
            response_format="text",
        )
    except Exception as exc:
        # safe_message keeps the key and the request URL out of the log line.
        print(f"[STT] {safe_message('Transcription failed', exc)}")
        return ""

    text = response if isinstance(response, str) else getattr(response, "text", "")
    text = (text or "").strip()
    print(f"[STT] '{text}'")
    return text


async def _transcribe_local(audio_bytes: bytes, language: str = None) -> str:
    # Imported here so the groq backend never needs them installed.
    try:
        import numpy as np
        import soundfile as sf
    except ImportError as exc:
        print(f"[STT] STT_BACKEND=local needs openai-whisper, numpy and soundfile ({exc.name} is missing).")
        return ""

    try:
        audio_data, _ = sf.read(io.BytesIO(audio_bytes))
        if audio_data.ndim > 1:
            audio_data = audio_data.mean(axis=1)
        audio_data = audio_data.astype(np.float32)
    except Exception as exc:
        print(f"[STT] Could not read the audio: {type(exc).__name__}")
        return ""

    options = {"fp16": False}
    if language:
        options["language"] = language

    try:
        result = get_model().transcribe(audio_data, **options)
    except Exception as exc:
        print(f"[STT] Local transcription failed: {type(exc).__name__}")
        return ""

    text = (result.get("text") or "").strip()
    print(f"[STT] '{text}'")
    return text


async def transcribe_audio(audio_bytes: bytes, language: str = None) -> str:
    if not audio_bytes:
        return ""
    if settings.STT_BACKEND.strip().lower() == "local":
        return await _transcribe_local(audio_bytes, language)
    return await _transcribe_groq(audio_bytes, language)


async def transcribe(audio_bytes: bytes, language: str = None) -> str:
    return await transcribe_audio(audio_bytes, language)
