import threading
from datetime import datetime, timezone
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from core.config import settings


_LOCK = threading.Lock()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _database_url() -> str:
    url = settings.DATABASE_URL.strip()
    if not url:
        raise RuntimeError("DATABASE_URL is required for PostgreSQL chat storage.")
    parsed = urlsplit(url)
    if parsed.scheme.startswith("postgres") and parsed.hostname in {"localhost", "127.0.0.1"}:
        query = dict(parse_qsl(parsed.query, keep_blank_values=True))
        query.setdefault("sslmode", "disable")
        url = urlunsplit((parsed.scheme, parsed.netloc, parsed.path, urlencode(query), parsed.fragment))
    return url


def _connect():
    try:
        import psycopg
        from psycopg.rows import dict_row
    except ImportError as exc:
        raise RuntimeError("PostgreSQL driver is missing. Run: pip install -r requirements.txt") from exc

    return psycopg.connect(_database_url(), row_factory=dict_row)


def init_db() -> None:
    with _LOCK, _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS chat_threads (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL DEFAULT 'default',
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            cur.execute("ALTER TABLE chat_threads ADD COLUMN IF NOT EXISTS user_id TEXT NOT NULL DEFAULT 'default'")
            cur.execute("CREATE INDEX IF NOT EXISTS idx_chat_threads_user ON chat_threads(user_id, updated_at)")
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS chat_messages (
                    id BIGSERIAL PRIMARY KEY,
                    thread_id TEXT NOT NULL REFERENCES chat_threads(id) ON DELETE CASCADE,
                    role TEXT NOT NULL,
                    text TEXT NOT NULL,
                    time TEXT,
                    created_at TEXT NOT NULL
                )
                """
            )
            cur.execute(
                "CREATE INDEX IF NOT EXISTS idx_chat_messages_thread ON chat_messages(thread_id, id)"
            )
        conn.commit()


def list_threads(user_id: str = "default") -> list[dict[str, Any]]:
    init_db()
    with _LOCK, _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT t.id, t.user_id, t.title, t.created_at, t.updated_at, COUNT(m.id) AS message_count
                FROM chat_threads t
                LEFT JOIN chat_messages m ON m.thread_id = t.id
                WHERE t.user_id = %s
                GROUP BY t.id, t.user_id, t.title, t.created_at, t.updated_at
                ORDER BY t.updated_at DESC
                """,
                (user_id,),
            )
            return list(cur.fetchall())


def get_thread(thread_id: str, user_id: str = "default") -> dict[str, Any] | None:
    init_db()
    with _LOCK, _connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM chat_threads WHERE id = %s AND user_id = %s", (thread_id, user_id))
            thread = cur.fetchone()
            if not thread:
                return None
            cur.execute(
                "SELECT role, text, time, created_at FROM chat_messages WHERE thread_id = %s ORDER BY id",
                (thread_id,),
            )
            messages = cur.fetchall()

    data = dict(thread)
    data["messages"] = [dict(row) for row in messages]
    return data


def upsert_thread(
    thread_id: str,
    title: str = "Nouvelle discussion",
    messages: list[dict[str, Any]] | None = None,
    user_id: str = "default",
) -> dict[str, Any]:
    init_db()
    now = _now()
    safe_title = (title or "Nouvelle discussion").strip()[:120]

    with _LOCK, _connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT created_at, user_id FROM chat_threads WHERE id = %s", (thread_id,))
            existing = cur.fetchone()
            if existing and existing["user_id"] != user_id:
                raise PermissionError("This discussion belongs to another user.")
            created_at = existing["created_at"] if existing else now
            cur.execute(
                """
                INSERT INTO chat_threads (id, user_id, title, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT(id) DO UPDATE
                SET user_id = EXCLUDED.user_id, title = EXCLUDED.title, updated_at = EXCLUDED.updated_at
                """,
                (thread_id, user_id, safe_title, created_at, now),
            )

            if messages is not None:
                cur.execute("DELETE FROM chat_messages WHERE thread_id = %s", (thread_id,))
                for message in messages[-200:]:
                    role = str(message.get("role", "")).strip()
                    text = str(message.get("text", "")).strip()
                    if role not in {"user", "bmo", "assistant"} or not text:
                        continue
                    cur.execute(
                        """
                        INSERT INTO chat_messages (thread_id, role, text, time, created_at)
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (
                            thread_id,
                            "bmo" if role == "assistant" else role,
                            text,
                            message.get("time"),
                            message.get("created_at") or now,
                        ),
                    )
        conn.commit()

    return get_thread(thread_id, user_id) or {"id": thread_id, "user_id": user_id, "title": safe_title, "messages": []}


def delete_thread(thread_id: str, user_id: str = "default") -> bool:
    init_db()
    with _LOCK, _connect() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM chat_threads WHERE id = %s AND user_id = %s", (thread_id, user_id))
            deleted = cur.rowcount > 0
        conn.commit()
    return deleted


def export_path() -> str:
    url = _database_url()
    parsed = urlsplit(url)
    if parsed.password:
        safe_netloc = parsed.netloc.replace(f":{parsed.password}@", ":***@")
        return urlunsplit((parsed.scheme, safe_netloc, parsed.path, parsed.query, parsed.fragment))
    return url
