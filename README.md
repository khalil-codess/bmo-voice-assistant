# BMO Backend

FastAPI backend for the BMO voice assistant.

## What is included

- Text chat over HTTP and WebSocket
- Voice chat over WebSocket for a Raspberry Pi client
- Groq LLM responses
- Local Whisper speech-to-text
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
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Quick test:

```bash
curl -X POST http://localhost:8000/chat/message \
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
python pi_voice_client.py --url ws://YOUR_BACKEND_IP:8000/voice/ws
```

Press Enter, talk for the configured recording window, then BMO will answer through the default speaker. Use `--seconds 8` for longer recordings.

Wake-word mode:

```bash
python pi_voice_client.py \
  --url ws://127.0.0.1:8001/voice/ws \
  --transcribe-url http://127.0.0.1:8001/voice/transcribe \
  --wake-word \
  --wake-phrase "hey bmo"
```

In this mode, the Pi records short audio chunks and listens for "hey bmo". When detected, it records your command and sends it to BMO. Use `WHISPER_MODEL=tiny` on Raspberry Pi for faster wake-word checks.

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
curl -X POST http://localhost:8000/email/send \
  -H "Content-Type: application/json" \
  -d '{"to":"friend@example.com","subject":"Hello","body":"This is a test from BMO."}'
```
