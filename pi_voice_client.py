import argparse
import asyncio
import io
import json
import os
import subprocess
import tempfile
from urllib.parse import urlsplit, urlunsplit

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


DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = "8001"


def base_url(host: str) -> str:
    """Turn --host into an http(s) base URL.

    Accepts whatever shape the host is in hand: "192.168.1.40",
    "192.168.1.40:8001", "http://192.168.1.40:8001" or
    "https://bmo.example.com". The scheme defaults to http and the port to
    the one the backend documents, so on the Pi "--host 192.168.1.40" is
    enough.
    """
    host = (host or "").strip()
    if not host:
        host = DEFAULT_HOST

    # Don't strip slashes before this check: "http://" would become "http:",
    # which then looks like a bare hostname and parses as the host "http".
    if "://" not in host:
        host = "http://" + host

    parsed = urlsplit(host)
    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"--host must be http or https, not {parsed.scheme!r}")
    if not parsed.hostname:
        raise ValueError(f"--host has no hostname: {host!r}")
    if parsed.path.rstrip("/"):
        raise ValueError(f"--host must not carry a path: {parsed.path!r}")

    netloc = parsed.netloc
    if parsed.port is None and parsed.scheme == "http":
        # Plain http on port 80 is not where the backend runs, so fill in the
        # documented port. https with no port is left alone: that is a name
        # behind a reverse proxy on 443, and :8001 would break it.
        netloc = f"{netloc}:{DEFAULT_PORT}"
    return urlunsplit((parsed.scheme, netloc, "", "", ""))


def ws_url(base: str, path: str) -> str:
    """http -> ws, https -> wss, so the socket follows the base over TLS."""
    return base.replace("http", "ws", 1) + path


def main() -> None:
    parser = argparse.ArgumentParser(description="BMO Raspberry Pi voice client")
    parser.add_argument(
        "--host",
        default=f"{DEFAULT_HOST}:{DEFAULT_PORT}",
        help=(
            "Backend address, e.g. 192.168.1.40, 192.168.1.40:8001 or "
            f"https://bmo.example.com. Port defaults to {DEFAULT_PORT}. The "
            "three URL options below are derived from this unless given."
        ),
    )
    # Each defaults to None so --host can supply it. Passing one explicitly
    # still wins, which keeps older command lines working unchanged.
    parser.add_argument("--url", default=None, help="Voice WebSocket URL (overrides --host).")
    parser.add_argument("--reminder-url", default=None, help="Due-reminders URL (overrides --host).")
    parser.add_argument("--transcribe-url", default=None, help="Transcribe URL (overrides --host).")
    parser.add_argument("--seconds", type=float, default=5)
    parser.add_argument("--samplerate", type=int, default=16000)
    parser.add_argument("--player", default="mpg123")
    parser.add_argument("--reminder-interval", type=int, default=30)
    parser.add_argument("--wake-word", action="store_true")
    parser.add_argument("--wake-phrase", default="hey bmo")
    parser.add_argument("--wake-seconds", type=float, default=2.5)
    args = parser.parse_args()

    try:
        base = base_url(args.host)
    except ValueError as exc:
        parser.error(str(exc))

    url = args.url or ws_url(base, "/voice/ws")
    reminder_url = args.reminder_url or base + "/reminders/due"
    transcribe_url = args.transcribe_url or base + "/voice/transcribe"

    print(f"BMO backend: {base}")

    asyncio.run(
        run_client(
            url,
            args.seconds,
            args.samplerate,
            args.player,
            reminder_url,
            args.reminder_interval,
            args.wake_word,
            args.wake_phrase,
            transcribe_url,
            args.wake_seconds,
        )
    )


if __name__ == "__main__":
    main()
