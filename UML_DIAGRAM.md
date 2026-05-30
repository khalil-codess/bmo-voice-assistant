# BMO UML Diagrams

## Class Diagram

```mermaid
classDiagram
    class FastAPIApp {
        +include_router()
        +startup()
        +root()
        +health()
    }

    class ChatRouter {
        +chat_websocket()
        +chat_http()
        +clear_history()
        +list_chat_threads()
        +create_chat_thread()
        +get_chat_thread()
        +save_chat_thread()
        +delete_chat_thread()
    }

    class ProfileRouter {
        +get_profile()
        +update_profile()
        +delete_profile()
    }

    class VoiceRouter {
        +voice_websocket()
        +transcribe_audio()
    }

    class EmailRouter {
        +send_email_http()
    }

    class CalendarRouter {
        +get_today_events()
        +create_calendar_event()
        +get_due_reminders()
    }

    class ReminderRouter {
        +create_reminder()
        +get_active_reminders()
        +get_due_reminders()
    }

    class WeatherRouter {
        +get_weather_today()
    }

    class ConnectionManager {
        +active: Dict
        +connect()
        +disconnect()
        +send_text()
        +send_bytes()
    }

    class Settings {
        +GROQ_API_KEY
        +GROQ_MODEL
        +WHISPER_MODEL
        +BMO_NAME
        +BMO_PERSONA
        +MAIL_IMAP_HOST
        +MAIL_SMTP_HOST
        +CALENDAR_ICS_URL
        +LOCAL_CALENDAR_PATH
        +LOCAL_REMINDERS_PATH
        +OPENWEATHER_API_KEY
    }

    class LLMService {
        +chat_stream()
        +chat_once()
        +clear_history()
        +get_history()
        -conversation_histories
        -pending_email_drafts
    }

    class ToolService {
        +detect_tool_request()
        +run_tool_for_message()
        +check_recent_email()
        +send_email()
        +parse_send_email_request()
    }

    class ChatStore {
        +init_db()
        +list_threads()
        +get_thread()
        +upsert_thread()
        +delete_thread()
        +export_path()
    }

    class ProfileStore {
        +init_db()
        +get_profile()
        +create_or_update_profile()
        +delete_profile()
        +format_profile_for_prompt()
    }

    class STTService {
        +get_model()
        +transcribe_audio()
        +transcribe()
    }

    class TTSService {
        +synthesize()
    }

    class CalendarService {
        +create_event()
        +today_events()
        +due_reminders()
        +calendar_summary()
        +create_event_from_message()
        +parse_create_event_request()
    }

    class ReminderService {
        +create_reminder()
        +create_reminder_from_message()
        +due_reminders()
        +list_active_reminders()
        +parse_reminder_request()
    }

    class WeatherService {
        +parse_city()
        +weather_summary()
    }

    class ContactService {
        +load_contacts()
        +resolve_contact()
    }

    class KnowledgeService {
        +lookup_local_fact()
    }

    FastAPIApp --> ChatRouter
    FastAPIApp --> VoiceRouter
    FastAPIApp --> EmailRouter
    FastAPIApp --> ProfileRouter
    FastAPIApp --> CalendarRouter
    FastAPIApp --> ReminderRouter
    FastAPIApp --> WeatherRouter
    FastAPIApp --> ChatStore

    ChatRouter --> LLMService
    ChatRouter --> ChatStore
    ChatRouter --> ConnectionManager

    VoiceRouter --> ConnectionManager
    VoiceRouter --> STTService
    VoiceRouter --> LLMService
    VoiceRouter --> TTSService

    EmailRouter --> ToolService
    ProfileRouter --> ProfileStore
    CalendarRouter --> CalendarService
    ReminderRouter --> ReminderService
    WeatherRouter --> WeatherService

    LLMService --> ToolService
    LLMService --> ProfileStore
    LLMService --> Settings
    ToolService --> CalendarService
    ToolService --> ReminderService
    ToolService --> WeatherService
    ToolService --> ContactService
    ToolService --> KnowledgeService
    ToolService --> Settings

    ChatStore --> Settings
    ProfileStore --> Settings
    CalendarService --> Settings
    ReminderService --> Settings
    WeatherService --> Settings
    STTService --> Settings
    TTSService --> Settings
```

## Saved Discussions Sequence

```mermaid
sequenceDiagram
    participant User
    participant UI as index.html
    participant Chat as Chat Router
    participant Store as Chat Store
    participant DB as PostgreSQL database

    User->>UI: Sends first message
    UI->>UI: Creates thread title from message
    UI->>Chat: PUT /chat/threads/{thread_id}
    Chat->>Store: upsert_thread()
    Store->>DB: save thread + messages
    DB-->>Store: saved
    Store-->>Chat: thread data
    Chat-->>UI: saved discussion

    User->>UI: Opens sidebar discussion
    UI->>Chat: GET /chat/threads/{thread_id}
    Chat->>Store: get_thread()
    Store->>DB: read messages
    DB-->>Store: thread + messages
    Store-->>Chat: thread data
    Chat-->>UI: restore messages
```

## User Profile Sequence

```mermaid
sequenceDiagram
    participant User
    participant Chat as Chat Router
    participant Tools as Tool Dispatcher
    participant Profile as Profile Store
    participant DB as PostgreSQL user_profiles
    participant LLM as LLM Service

    User->>Chat: my name is Aziz
    Chat->>LLM: chat_once/session stream
    LLM->>Tools: detect profile update
    Tools->>Profile: create_or_update_profile()
    Profile->>DB: save name/city/language
    DB-->>Profile: saved
    Profile-->>Tools: profile data
    Tools-->>LLM: saved confirmation
    LLM-->>Chat: response

    User->>Chat: normal question
    Chat->>LLM: chat_once/session stream
    LLM->>Profile: format_profile_for_prompt()
    Profile->>DB: read profile
    DB-->>Profile: profile facts
    Profile-->>LLM: profile context
```

## Voice Assistant Sequence

```mermaid
sequenceDiagram
    participant User
    participant Pi as Raspberry Pi Client
    participant Voice as Voice Router
    participant STT as Whisper
    participant LLM as LLM Service
    participant Tools as Tool Dispatcher
    participant TTS as Edge TTS

    User->>Pi: Says "Hey BMO"
    Pi->>Voice: POST /voice/transcribe
    Voice->>STT: transcribe wake audio
    STT-->>Voice: transcript
    Voice-->>Pi: wake word result

    User->>Pi: Speaks command
    Pi->>Voice: WebSocket audio
    Voice->>STT: transcribe command
    STT-->>Voice: command text
    Voice->>LLM: chat_once()
    LLM->>Tools: detect and run command
    Tools-->>LLM: tool result if needed
    LLM-->>Voice: response text
    Voice->>TTS: synthesize()
    TTS-->>Voice: audio bytes
    Voice-->>Pi: audio response
    Pi-->>User: plays answer
```

## Reminder Sequence

```mermaid
sequenceDiagram
    participant User
    participant Chat as Chat Router
    participant LLM as LLM Service
    participant Tools as Tool Dispatcher
    participant Reminders as Reminder Service
    participant File as data/reminders.json
    participant UI as Web UI Poller

    User->>Chat: remind me after 10 seconds to go eat
    Chat->>LLM: chat_once/session stream
    LLM->>Tools: detect create_reminder
    Tools->>Reminders: create_reminder_from_message()
    Reminders->>File: save reminder
    File-->>Reminders: saved
    Reminders-->>Tools: reminder created
    Tools-->>LLM: result
    LLM-->>Chat: Reminder set
    Chat-->>User: confirmation

    loop every 15 seconds in browser
        UI->>Reminders: GET /reminders/due
        Reminders->>File: read due reminders
        Reminders-->>UI: due reminder
        UI-->>User: shows and speaks reminder
    end
```

## Email Sequence

```mermaid
sequenceDiagram
    participant User
    participant Chat as Chat Router
    participant LLM as LLM Service
    participant Tools as Tool Dispatcher
    participant Contacts as Contact Book
    participant SMTP as Gmail SMTP
    participant IMAP as Gmail IMAP

    alt Send mail
        User->>Chat: send mail to Aziz and tell him hi
        Chat->>LLM: chat_once()
        LLM->>Tools: detect send_email
        Tools->>Contacts: resolve Aziz
        Contacts-->>Tools: email address
        Tools->>SMTP: send email
        SMTP-->>Tools: success/error
        Tools-->>LLM: result
        LLM-->>Chat: response
    else Check mail
        User->>Chat: check my email
        Chat->>LLM: chat_once()
        LLM->>Tools: detect email check
        Tools->>IMAP: fetch unread messages
        IMAP-->>Tools: headers
        Tools-->>LLM: summary
        LLM-->>Chat: response
    end
```

## Weather Sequence

```mermaid
sequenceDiagram
    participant User
    participant Chat as Chat Router
    participant LLM as LLM Service
    participant Tools as Tool Dispatcher
    participant Weather as Weather Service
    participant API as OpenWeatherMap

    User->>Chat: weather in Tunis
    Chat->>LLM: chat_once()
    LLM->>Tools: detect weather
    Tools->>Weather: weather_summary()
    Weather->>API: get current weather
    API-->>Weather: weather data
    Weather-->>Tools: weather summary
    Tools-->>LLM: result
    LLM-->>Chat: weather answer
```
