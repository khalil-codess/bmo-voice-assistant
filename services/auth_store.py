import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import Header, HTTPException

from services import chat_store


TOKEN_DAYS = 30


def _hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return f"pbkdf2_sha256${salt}${digest.hex()}"


def _verify_password(password: str, stored: str) -> bool:
    try:
        _, salt, expected = stored.split("$", 2)
    except ValueError:
        return False
    candidate = _hash_password(password, salt).split("$", 2)[2]
    return hmac.compare_digest(candidate, expected)


def init_db() -> None:
    with chat_store._LOCK, chat_store._connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    full_name TEXT NOT NULL DEFAULT '',
                    username TEXT,
                    email TEXT UNIQUE NOT NULL,
                    phone_number TEXT NOT NULL DEFAULT '',
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS full_name TEXT NOT NULL DEFAULT ''")
            cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS username TEXT")
            cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS phone_number TEXT NOT NULL DEFAULT ''")
            cur.execute(
                """
                CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username_unique
                ON users(username)
                WHERE username IS NOT NULL AND username <> ''
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS auth_sessions (
                    token TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL
                )
                """
            )
        conn.commit()


def _public_user(user: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": user["id"],
        "full_name": user.get("full_name") or "",
        "username": user.get("username") or "",
        "email": user["email"],
        "phone_number": user.get("phone_number") or "",
    }


def register_user(
    full_name: str,
    username: str,
    email: str,
    phone_number: str,
    password: str,
) -> dict[str, Any]:
    init_db()
    full_name = " ".join(full_name.strip().split())
    username = username.strip().lower()
    email = email.strip().lower()
    phone_number = " ".join(phone_number.strip().split())
    if not full_name:
        raise HTTPException(status_code=400, detail="Full name is required.")
    if len(username) < 3:
        raise HTTPException(status_code=400, detail="Username must have at least 3 characters.")
    if not re_match_username(username):
        raise HTTPException(status_code=400, detail="Username can use letters, numbers, dot, underscore, and dash only.")
    if "@" not in email:
        raise HTTPException(status_code=400, detail="Use a valid email.")
    if len(password) < 6:
        raise HTTPException(status_code=400, detail="Password must have at least 6 characters.")

    user_id = "user-" + secrets.token_hex(12)
    now = datetime.now(timezone.utc).isoformat()
    try:
        with chat_store._LOCK, chat_store._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO users
                        (id, full_name, username, email, phone_number, password_hash, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (user_id, full_name, username, email, phone_number, _hash_password(password), now),
                )
            conn.commit()
    except Exception as exc:
        if "duplicate" in str(exc).lower() or "unique" in str(exc).lower():
            raise HTTPException(status_code=409, detail="This email or username is already registered.") from exc
        raise
    return _make_session({
        "id": user_id,
        "full_name": full_name,
        "username": username,
        "email": email,
        "phone_number": phone_number,
    })


def login_user(email: str, password: str) -> dict[str, Any]:
    init_db()
    email = email.strip().lower()
    with chat_store._LOCK, chat_store._connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, full_name, username, email, phone_number, password_hash FROM users WHERE email = %s",
                (email,),
            )
            user = cur.fetchone()

    if not user or not _verify_password(password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    return _make_session(user)


def re_match_username(username: str) -> bool:
    return all(char.isalnum() or char in "._-" for char in username)


def _make_session(user: dict[str, Any]) -> dict[str, Any]:
    token = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    expires = now + timedelta(days=TOKEN_DAYS)
    with chat_store._LOCK, chat_store._connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO auth_sessions (token, user_id, created_at, expires_at) VALUES (%s, %s, %s, %s)",
                (token, user["id"], now.isoformat(), expires.isoformat()),
            )
        conn.commit()
    return {"token": token, "user": _public_user(user)}


def get_user_by_token(token: str | None) -> dict[str, Any] | None:
    if not token:
        return None
    init_db()
    with chat_store._LOCK, chat_store._connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT u.id, u.full_name, u.username, u.email, u.phone_number, s.expires_at
                FROM auth_sessions s
                JOIN users u ON u.id = s.user_id
                WHERE s.token = %s
                """,
                (token,),
            )
            user = cur.fetchone()
    if not user:
        return None
    if datetime.fromisoformat(user["expires_at"]) < datetime.now(timezone.utc):
        return None
    return _public_user(user)


def user_from_authorization(authorization: str | None) -> dict[str, Any] | None:
    if not authorization:
        return None
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer":
        return None
    return get_user_by_token(token)


def require_user(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    user = user_from_authorization(authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Login required.")
    return user


def optional_user_id(authorization: str | None) -> str:
    user = user_from_authorization(authorization)
    return user["id"] if user else "default"
