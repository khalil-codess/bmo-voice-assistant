from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.1-8b-instant"
    # "groq" sends audio to whisper-large-v3-turbo on Groq (fast, needs the
    # network, uses GROQ_API_KEY). "local" runs Whisper on this machine
    # through PyTorch: no network, but ~2.5 GB of dependencies and slow on a
    # Raspberry Pi.
    STT_BACKEND: str = "groq"  # groq | local
    GROQ_STT_MODEL: str = "whisper-large-v3-turbo"
    WHISPER_MODEL: str = "base"  # local backend only: tiny | base | small | medium
    BMO_NAME: str = "BMO"
    BMO_PERSONA: str = (
        "You are BMO, a warm, natural voice assistant. "
        "Always answer in the same language as the user's latest message. "
        "If the user writes in English, answer in English. "
        "If the user writes in French, answer in French. "
        "Keep answers short and clear for spoken conversation. "
        "Do not guess the meaning of acronyms or local names. "
        "If you are not sure, ask a short clarification question instead of inventing an answer."
    )

    MAIL_IMAP_HOST: str = ""
    MAIL_IMAP_PORT: int = 993
    MAIL_SMTP_HOST: str = ""
    MAIL_SMTP_PORT: int = 587
    MAIL_USERNAME: str = ""
    MAIL_PASSWORD: str = ""
    MAIL_FROM_NAME: str = ""
    MAIL_FOLDER: str = "INBOX"

    CALENDAR_ICS_URL: str = ""
    LOCAL_CALENDAR_PATH: str = "data/calendar_events.json"
    LOCAL_REMINDERS_PATH: str = "data/reminders.json"
    LOCAL_CONTACTS_PATH: str = "data/contacts.json"
    DATABASE_URL: str = ""

    # Browsers only apply CORS to requests from a DIFFERENT origin. The
    # backend serves index.html itself, so the UI is same-origin and needs
    # nothing here. This list matters only when the page is hosted elsewhere.
    # Comma-separated. "*" allows any site, and disables credentials.
    CORS_ALLOW_ORIGINS: str = "http://localhost:8001,http://127.0.0.1:8001"

    OPENWEATHER_API_KEY: str = ""
    DEFAULT_WEATHER_CITY: str = "Tunis"
    WEATHER_UNITS: str = "metric"

    class Config:
        env_file = ".env"


settings = Settings()
