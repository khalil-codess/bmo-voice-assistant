# BMO Backend

A bilingual voice assistant you can talk to in English or French. Speak or
type, and BMO replies in whichever language you used, then acts on what you
asked: setting a reminder, adding an event to the calendar, checking the
weather, or reading and sending your email.

There are two ways to reach it. The backend serves a web interface with a chat
window and a microphone button, so it works from any browser on the network.
It also accepts a Raspberry Pi client over a WebSocket, which turns the same
backend into a standalone speaking device: the Pi listens for "hey bmo",
records what you say, and plays the answer back through its speaker.

Replies come from an LLM on Groq. Speech is transcribed by Whisper, either on
Groq or locally if you would rather keep the audio on your own machine, and
spoken back with Edge TTS. Everyone gets their own account, and conversations
are stored in PostgreSQL, so BMO remembers what was said between sessions.

A joint project with [Mohamed Aziz Ben Rejeb](https://github.com/Rejeb1);
original repository [Rejeb1/BMO](https://github.com/Rejeb1/BMO).

## What is included

- Text chat over HTTP and WebSocket
- Voice chat over WebSocket for a Raspberry Pi client
- Groq LLM responses
- Speech-to-text on Groq (whisper-large-v3-turbo), or locally with Whisper
- Edge TTS speech output
- Optional email checking over IMAP
- Optional email sending over SMTP
- Optional calendar checking from an iCal/ICS URL
- Local calendar event creation with reminder checks
- Local reminders and alarms
- Local contact book for email recipients
- Weather and umbrella advice with OpenWeatherMap

## Install

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and add your Groq key. To enable email and calendar commands, also fill in the mail and calendar variables.

## Run the backend

```bash
uvicorn main:app --host 0.0.0.0 --port 8001 --reload
```

Quick test:

```bash
curl -X POST http://localhost:8001/chat/message \
  -H "Content-Type: application/json" \
  -d '{"message": "Bonjour BMO !", "session_id": "test"}'
```

## Raspberry Pi 4 voice client

On the Pi:

```bash
sudo apt update
sudo apt install -y python3-venv ffmpeg portaudio19-dev libsndfile1 mpg123
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Start the backend first, then run the Pi client:

```bash
python pi_voice_client.py --host YOUR_BACKEND_IP
```

`--host` takes `192.168.1.40`, `192.168.1.40:9000` or `https://bmo.example.com`; the port defaults to 8001 and the WebSocket, reminder and transcribe URLs are derived from it. Pass `--url`, `--reminder-url` or `--transcribe-url` to override any of them individually.

Press Enter, talk for the configured recording window, then BMO will answer through the default speaker. Use `--seconds 8` for longer recordings.

Wake-word mode:

```bash
python pi_voice_client.py \
  --host YOUR_BACKEND_IP \
  --wake-word \
  --wake-phrase "hey bmo"
```

In this mode, the Pi records short audio chunks and listens for "hey bmo". When detected, it records your command and sends it to BMO.

### Speech-to-text backend

`STT_BACKEND=groq` (the default) sends the audio to `whisper-large-v3-turbo` using the same `GROQ_API_KEY` as chat. Nothing extra to install.

`STT_BACKEND=local` runs Whisper on the machine instead. It needs no network, but it needs `pip install openai-whisper`, which pulls in PyTorch (~2.5 GB) and downloads the model on first use. On a Raspberry Pi set `WHISPER_MODEL=tiny` to keep it bearable.

## Endpoints

| Endpoint | Type | Description |
|---|---|---|
| GET / | HTTP | Health check |
| POST /chat/message | HTTP | Simple text chat |
| WS /chat/ws | WebSocket | Streaming text chat |
| POST /email/send | HTTP | Send an email |
| GET /calendar/today | HTTP | Read today's calendar events |
| POST /calendar/create | HTTP | Create a local calendar event |
| GET /calendar/reminders | HTTP | Read due reminders |
| POST /reminders/create | HTTP | Create a local reminder/alarm |
| GET /reminders/active | HTTP | Read active reminders |
| GET /reminders/due | HTTP | Read and mark due reminders |
| GET /weather/today | HTTP | Read weather and umbrella advice |
| WS /voice/ws | WebSocket | Audio in, spoken audio out |
| DELETE /chat/history/{id} | HTTP | Clear a session history |

## Email and calendar commands

Once configured, ask BMO things like:

- "Check my email"
- "Do I have unread mail?"
- "Send email to friend@example.com subject Hello body This is a test from BMO."
- "Send email to Aziz and tell him hi"
- "What is on my calendar today?"
- "Show my agenda"
- "Create event tomorrow at 3pm called dentist remind me 10 minutes before"
- "Any reminders?"
- "Remind me in 10 minutes to drink water"
- "Set alarm tomorrow at 7am to wake up"
- "Do I need an umbrella today?"
- "What's the weather in Tunis?"

For Gmail, create an app password and use `imap.gmail.com` with port `993` for reading, and `smtp.gmail.com` with port `587` for sending. For Google Calendar, use the private iCal URL from calendar settings.

Calendar event test:

```bash
curl -X POST http://localhost:8001/calendar/create \
  -H "Content-Type: application/json" \
  -d '{"title":"Dentist","start":"2026-05-29T15:00:00","remind_minutes":10}'
```

The app stores created events in `data/calendar_events.json`, which also works on Raspberry Pi.

Reminder test:

```bash
curl -X POST http://localhost:8001/reminders/create \
  -H "Content-Type: application/json" \
  -d '{"text":"Drink water","due_at":"2026-05-29T14:30:00"}'
```

The app stores reminders in `data/reminders.json`. The Raspberry Pi client checks `/reminders/due` every 30 seconds and speaks reminders through the speaker.

Contacts are stored in `data/contacts.json`. This lets BMO resolve names like Aziz and Sirine when sending emails.

Weather test:

```bash
curl "http://localhost:8001/weather/today?city=Tunis"
```

Set `OPENWEATHER_API_KEY` in `.env` first. You can get a key from OpenWeatherMap.

Send email test:

```bash
curl -X POST http://localhost:8001/email/send \
  -H "Content-Type: application/json" \
  -d '{"to":"friend@example.com","subject":"Hello","body":"This is a test from BMO."}'
```
