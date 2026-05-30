# BMO Project Architecture

```mermaid
flowchart LR
    classDef user fill:#fff6d9,stroke:#c69214,stroke-width:2px,color:#1d2433
    classDef client fill:#e7f1ff,stroke:#3f7fbd,stroke-width:2px,color:#1d2433
    classDef backend fill:#eef0ff,stroke:#6068c8,stroke-width:2px,color:#1d2433
    classDef core fill:#e8f8ef,stroke:#3f965f,stroke-width:2px,color:#1d2433
    classDef feature fill:#f4ecff,stroke:#8864c8,stroke-width:2px,color:#1d2433
    classDef storage fill:#fff8e8,stroke:#c58a2b,stroke-width:2px,color:#1d2433
    classDef external fill:#fff0f0,stroke:#c96565,stroke-width:2px,color:#1d2433

    User["User"]:::user

    subgraph Clients["Client Layer"]
        Web["Web UI<br/>index.html<br/>ChatGPT-style sidebar"]:::client
        Pi["Raspberry Pi Voice Client<br/>pi_voice_client.py<br/>USB mic + speaker"]:::client
    end

    subgraph Backend["FastAPI Backend"]
        Main["main.py<br/>serves API + index.html"]:::backend
        Chat["Chat Router<br/>/chat<br/>message, ws, threads"]:::backend
        Voice["Voice Router<br/>/voice<br/>audio + wake-word STT"]:::backend
        EmailRoute["Email Router<br/>/email"]:::backend
        CalendarRoute["Calendar Router<br/>/calendar"]:::backend
        ReminderRoute["Reminder Router<br/>/reminders"]:::backend
        WeatherRoute["Weather Router<br/>/weather"]:::backend
    end

    subgraph Core["Assistant Core"]
        LLM["LLM Service<br/>services/llm.py<br/>Groq + session memory"]:::core
        Tools["Tool Dispatcher<br/>services/tools.py<br/>intent detection"]:::core
        STT["Speech To Text<br/>services/stt.py<br/>Whisper"]:::core
        TTS["Text To Speech<br/>services/tts.py<br/>Edge TTS"]:::core
        WS["WebSocket Manager<br/>core/ws_manager.py"]:::core
        Config["Settings<br/>core/config.py + .env"]:::core
    end

    subgraph Features["Feature Services"]
        MailFeature["Email Feature<br/>check Gmail + send Gmail"]:::feature
        CalendarFeature["Calendar Feature<br/>today, create, reminders"]:::feature
        ReminderFeature["Reminder / Alarm Feature<br/>seconds, minutes, hours, days"]:::feature
        WeatherFeature["Weather Feature<br/>OpenWeatherMap"]:::feature
        ContactsFeature["Contact Book<br/>services/contacts.py"]:::feature
        KnowledgeFeature["Local Knowledge<br/>services/knowledge.py"]:::feature
        ChatStore["Chat Store<br/>services/chat_store.py"]:::feature
        ProfileStore["User Profile Store<br/>services/profile_store.py"]:::feature
    end

    subgraph Storage["Local Storage"]
        MemoryDb["PostgreSQL Database<br/>chat_threads, chat_messages,<br/>user_profiles"]:::storage
        CalendarFile["data/calendar_events.json"]:::storage
        ReminderFile["data/reminders.json"]:::storage
        ContactsFile["data/contacts.json"]:::storage
    end

    subgraph External["External APIs / Services"]
        Groq["Groq API"]:::external
        GmailIMAP["Gmail IMAP<br/>check mail"]:::external
        GmailSMTP["Gmail SMTP<br/>send mail"]:::external
        GoogleICS["Google Calendar iCal URL"]:::external
        OpenWeather["OpenWeatherMap API"]:::external
        EdgeTTS["Microsoft Edge TTS service"]:::external
    end

    User --> Web
    User --> Pi

    Web --> Main
    Pi --> Main

    Main --> Chat
    Main --> Voice
    Main --> EmailRoute
    Main --> CalendarRoute
    Main --> ReminderRoute
    Main --> WeatherRoute

    Chat --> WS
    Chat --> LLM
    Chat --> ChatStore
    Chat --> ProfileStore

    Voice --> STT
    Voice --> LLM
    Voice --> TTS

    LLM --> Tools
    LLM --> Groq
    LLM --> Config

    Tools --> MailFeature
    Tools --> CalendarFeature
    Tools --> ReminderFeature
    Tools --> WeatherFeature
    Tools --> ContactsFeature
    Tools --> KnowledgeFeature

    EmailRoute --> MailFeature
    CalendarRoute --> CalendarFeature
    ReminderRoute --> ReminderFeature
    WeatherRoute --> WeatherFeature

    ChatStore --> MemoryDb
    ProfileStore --> MemoryDb
    CalendarFeature --> CalendarFile
    ReminderFeature --> ReminderFile
    ContactsFeature --> ContactsFile

    MailFeature --> GmailIMAP
    MailFeature --> GmailSMTP
    CalendarFeature --> GoogleICS
    WeatherFeature --> OpenWeather
    TTS --> EdgeTTS
```

## Main Text Chat Flow

```mermaid
sequenceDiagram
    participant User
    participant Web as Web UI
    participant Chat as Chat Router
    participant Store as PostgreSQL Chat Store
    participant LLM as LLM Service
    participant Tools as Tool Dispatcher
    participant API as External APIs

    User->>Web: Types a message
    Web->>Chat: WebSocket /chat/ws with session_id
    Chat->>LLM: chat_stream(session_id, message)
    LLM->>Tools: detect tool request

    alt Tool command
        Tools->>API: email/calendar/weather/etc.
        Tools-->>LLM: tool result
    else Normal chat
        LLM->>API: Groq chat completion
        API-->>LLM: response tokens
    end

    LLM-->>Chat: response text/tokens
    Chat-->>Web: streamed answer
    Web->>Store: PUT /chat/threads/{id}
    Store-->>Web: saved discussion
```

## Voice / Raspberry Pi Flow

```mermaid
sequenceDiagram
    participant User
    participant Pi as Raspberry Pi Client
    participant Voice as Voice Router
    participant STT as Whisper STT
    participant LLM as LLM Service
    participant TTS as Edge TTS

    User->>Pi: Says "Hey BMO"
    Pi->>Voice: POST audio chunk /voice/transcribe
    Voice->>STT: transcribe wake-word audio
    STT-->>Voice: transcript
    Voice-->>Pi: wake word detected

    User->>Pi: Speaks command
    Pi->>Voice: WebSocket audio command
    Voice->>STT: transcribe command
    STT-->>Voice: text
    Voice->>LLM: chat_once(session, text)
    LLM-->>Voice: response text
    Voice->>TTS: synthesize(response)
    TTS-->>Voice: MP3/WAV bytes
    Voice-->>Pi: audio response
    Pi-->>User: plays answer
```

## Local Data Files

| File | Role |
|---|---|
| `DATABASE_URL` PostgreSQL database | Saved discussions, messages, and user profile |
| `data/reminders.json` | Local reminder/alarm storage |
| `data/calendar_events.json` | Local calendar event storage |
| `data/contacts.json` | Contact names and email addresses |
| `.env` | Private API keys, model names, Gmail, weather, calendar settings |
