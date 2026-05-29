import argparse
import asyncio
import io
import json
import os
import subprocess
import tempfile

import edge_tts
import httpx
import sounddevice as sd
import soundfile as sf
import websockets


def record_wav(seconds: float, samplerate: int) -> bytes:
    print(f"Recording for {seconds:g}s...")
    audio = sd.rec(int(seconds * samplerate), samplerate=samplerate, channels=1, dtype="float32")
    sd.wait()

    buffer = io.BytesIO()
    sf.write(buffer, audio, samplerate, format="WAV")
    return buffer.getvalue()


def play_mp3(audio_bytes: bytes, player: str) -> None:
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=True) as tmp:
        tmp.write(audio_bytes)
        tmp.flush()
        subprocess.run([player, "-q", tmp.name], check=False)


async def transcribe_wake_audio(transcribe_url: str, audio: bytes) -> str:
    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(
            transcribe_url,
            content=audio,
            headers={"Content-Type": "application/octet-stream"},
        )
        response.raise_for_status()
        return response.json().get("transcript", "").strip()


async def send_voice_command(websocket, audio: bytes, player: str) -> None:
    await websocket.send(audio)

    audio_reply = b""
    while True:
        message = await websocket.recv()
        if isinstance(message, bytes):
            audio_reply += message
            continue

        data = json.loads(message)
        msg_type = data.get("type")
        content = data.get("content", "")
        if msg_type in {"status", "transcript", "response_text"}:
            print(f"{msg_type}: {content}")
        if msg_type == "audio_end":
            break

    if audio_reply:
        await asyncio.to_thread(play_mp3, audio_reply, player)


async def speak_text(text: str, player: str) -> None:
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
        tmp_path = tmp.name

    communicate = edge_tts.Communicate(text, "fr-FR-DeniseNeural")
    await communicate.save(tmp_path)

    try:
        subprocess.run([player, "-q", tmp_path], check=False)
    finally:
        os.unlink(tmp_path)


async def reminder_loop(reminder_url: str, player: str, interval: int) -> None:
    if not reminder_url:
        return

    async with httpx.AsyncClient(timeout=10) as client:
        while True:
            try:
                response = await client.get(reminder_url)
                response.raise_for_status()
                reminders = response.json().get("reminders", [])
                for reminder in reminders:
                    text = f"Reminder: {reminder['text']}"
                    print(text)
                    await speak_text(text, player)
            except Exception as exc:
                print(f"Reminder check failed: {exc}")
            await asyncio.sleep(interval)


async def push_to_talk_loop(websocket, seconds: float, samplerate: int, player: str) -> None:
    print("Press Enter to talk. Press Ctrl+C to stop.")
    while True:
        await asyncio.to_thread(input, "\nReady > ")
        audio = await asyncio.to_thread(record_wav, seconds, samplerate)
        await send_voice_command(websocket, audio, player)


async def wake_word_loop(
    websocket,
    wake_phrase: str,
    transcribe_url: str,
    wake_seconds: float,
    command_seconds: float,
    samplerate: int,
    player: str,
) -> None:
    normalized_wake = wake_phrase.lower()
    print(f"Wake-word mode active. Say '{wake_phrase}' to talk. Press Ctrl+C to stop.")

    while True:
        wake_audio = await asyncio.to_thread(record_wav, wake_seconds, samplerate)
        transcript = await transcribe_wake_audio(transcribe_url, wake_audio)
        if transcript:
            print(f"wake transcript: {transcript}")

        if normalized_wake in transcript.lower().replace("-", " "):
            print("Wake word detected. Listening for command...")
            await speak_text("Yes?", player)
            command_audio = await asyncio.to_thread(record_wav, command_seconds, samplerate)
            await send_voice_command(websocket, command_audio, player)


async def run_client(
    url: str,
    seconds: float,
    samplerate: int,
    player: str,
    reminder_url: str,
    reminder_interval: int,
    wake_word: bool,
    wake_phrase: str,
    transcribe_url: str,
    wake_seconds: float,
) -> None:
    reminder_task = asyncio.create_task(reminder_loop(reminder_url, player, reminder_interval))
    async with websockets.connect(url, max_size=20 * 1024 * 1024) as websocket:
        print(f"Connected to {url}")
        if wake_word:
            await wake_word_loop(websocket, wake_phrase, transcribe_url, wake_seconds, seconds, samplerate, player)
        else:
            await push_to_talk_loop(websocket, seconds, samplerate, player)
    reminder_task.cancel()


def main() -> None:
    parser = argparse.ArgumentParser(description="BMO Raspberry Pi voice client")
    parser.add_argument("--url", default="ws://127.0.0.1:8001/voice/ws")
    parser.add_argument("--seconds", type=float, default=5)
    parser.add_argument("--samplerate", type=int, default=16000)
    parser.add_argument("--player", default="mpg123")
    parser.add_argument("--reminder-url", default="http://127.0.0.1:8001/reminders/due")
    parser.add_argument("--reminder-interval", type=int, default=30)
    parser.add_argument("--wake-word", action="store_true")
    parser.add_argument("--wake-phrase", default="hey bmo")
    parser.add_argument("--wake-seconds", type=float, default=2.5)
    parser.add_argument("--transcribe-url", default="http://127.0.0.1:8001/voice/transcribe")
    args = parser.parse_args()

    asyncio.run(
        run_client(
            args.url,
            args.seconds,
            args.samplerate,
            args.player,
            args.reminder_url,
            args.reminder_interval,
            args.wake_word,
            args.wake_phrase,
            args.transcribe_url,
            args.wake_seconds,
        )
    )


if __name__ == "__main__":
    main()
