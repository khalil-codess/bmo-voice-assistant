from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

from routers import auth, calendar, chat, email, reminders, voice, weather
from services import auth_store, chat_store

app = FastAPI(title="BMO Backend", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router)
app.include_router(auth.router)
app.include_router(calendar.router)
app.include_router(email.router)
app.include_router(reminders.router)
app.include_router(voice.router)
app.include_router(weather.router)


@app.on_event("startup")
async def startup():
    try:
        chat_store.init_db()
        auth_store.init_db()
    except Exception as exc:
        print(f"[WARN] PostgreSQL storage is not available: {exc}")


@app.get("/")
async def root():
    index_path = Path(__file__).with_name("index.html")
    if index_path.exists():
        return FileResponse(index_path)
    return {"status": "BMO is alive"}


@app.get("/health")
async def health():
    return {"status": "BMO is alive"}
