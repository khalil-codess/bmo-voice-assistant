import io

import numpy as np
import soundfile as sf
import whisper

from core.config import settings

_model = None


def get_model():
    global _model
    if _model is None:
        print(f"[STT] Loading Whisper '{settings.WHISPER_MODEL}'...")
        _model = whisper.load_model(settings.WHISPER_MODEL)
        print("[STT] Ready.")
    return _model


async def transcribe_audio(audio_bytes: bytes, language: str = None) -> str:
    model = get_model()
    try:
        audio_data, _ = sf.read(io.BytesIO(audio_bytes))
        if audio_data.ndim > 1:
            audio_data = audio_data.mean(axis=1)
        audio_data = audio_data.astype(np.float32)
    except Exception as exc:
        print(f"[STT] Error: {exc}")
        return ""

    options = {"fp16": False}
    if language:
        options["language"] = language

    result = model.transcribe(audio_data, **options)
    text = result.get("text", "").strip()
    print(f"[STT] '{text}'")
    return text


async def transcribe(audio_bytes: bytes, language: str = None) -> str:
    return await transcribe_audio(audio_bytes, language)
