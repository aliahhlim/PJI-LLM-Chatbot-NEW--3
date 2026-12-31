"""MySQL database layer (PyMySQL). No Streamlit code here.

The tables are created by importing schema.sql in phpMyAdmin. Connection settings come from .env:
DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME.
"""
from __future__ import annotations
import streamlit as st
import json
import os
from contextlib import contextmanager
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import pymysql
from dotenv import load_dotenv
from pymysql.cursors import DictCursor

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


# def _config() -> dict:
#     return dict(
#         host=os.getenv("DB_HOST", "127.0.0.1"),
#         port=int(os.getenv("DB_PORT", "3306")),
#         user=os.getenv("DB_USER", "root"),
#         password=os.getenv("DB_PASSWORD", ""),
#         database=os.getenv("DB_NAME", "pji_chatbot"),
#         charset="utf8mb4",
#         cursorclass=DictCursor,
#     )
def _config() -> dict:
    try:
        db_secrets = st.secrets["database"]
    except Exception:
        db_secrets = {}

    return dict(
        host=db_secrets.get("host", os.getenv("DB_HOST", "127.0.0.1")),
        port=int(db_secrets.get("port", os.getenv("DB_PORT", "3306"))),
        user=db_secrets.get("user", os.getenv("DB_USER", "root")),
        password=db_secrets.get("password", os.getenv("DB_PASSWORD", "")),
        database=db_secrets.get("database", os.getenv("DB_NAME", "pji_chatbot")),
        charset="utf8mb4",
        cursorclass=DictCursor,
    )


def now() -> datetime:
    return datetime.now().replace(microsecond=0)


def parse_time(value) -> datetime:
    return value if isinstance(value, datetime) else datetime.fromisoformat(str(value))


@contextmanager
def connect():
    """Short-lived connection per operation (safe with Streamlit's threads)."""
    conn = pymysql.connect(**_config())
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _clean(row: dict) -> dict:
    """datetime -> 'YYYY-MM-DD HH:MM:SS' text, Decimal -> float (so the rest of the app stays simple)."""
    out = {}
    for key, value in row.items():
        if isinstance(value, datetime):
            value = value.isoformat(sep=" ")
        elif isinstance(value, date):
            value = value.isoformat()
        elif isinstance(value, Decimal):
            value = float(value)
        out[key] = value
    return out


def _all(sql: str, params: tuple = ()) -> list[dict]:
    with connect() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        return [_clean(r) for r in cur.fetchall()]


def _one(sql: str, params: tuple = ()) -> dict | None:
    rows = _all(sql, params)
    return rows[0] if rows else None


def _exec(sql: str, params: tuple = ()) -> int:
    with connect() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.lastrowid


def init_db() -> None:
    """Check the connection and that schema.sql was imported; seed sample announcements once."""
    with connect() as conn, conn.cursor() as cur:
        cur.execute("SHOW TABLES LIKE 'users'")
        if not cur.fetchone():
            raise RuntimeError("The tables do not exist yet. Import schema.sql in phpMyAdmin first.")
    seed_announcements()


def seed_announcements() -> None:
    """First run only: copy the placeholder announcements from data/announcements.json."""
    if _one("SELECT 1 AS x FROM announcements LIMIT 1"):
        return
    path = BASE_DIR / "data" / "announcements.json"
    if not path.exists():
        return
    for a in json.loads(path.read_text(encoding="utf-8")):
        _exec("INSERT INTO announcements (title, body, tag, created_at) VALUES (%s, %s, %s, %s)",
              (a["title"], a.get("body", ""), a.get("tag", "General"), a.get("date", str(now()))))


# ------------------------------------------------------------------- users
def count_users() -> int:
    return _one("SELECT COUNT(*) AS n FROM users")["n"]


def create_user(name: str, email: str, password_hash: str, faculty: str = "") -> int:
    role = "admin" if count_users() == 0 else "lecturer"      # first account = administrator
    return _exec("INSERT INTO users (name, email, password_hash, role, faculty, created_at) "
                 "VALUES (%s, %s, %s, %s, %s, %s)",
                 (name, email.strip().lower(), password_hash, role, faculty, now()))


def get_user_by_email(email: str) -> dict | None:
    return _one("SELECT * FROM users WHERE email = %s", (email.strip().lower(),))


def get_user(user_id: int) -> dict | None:
    return _one("SELECT * FROM users WHERE id = %s", (user_id,))


def update_profile(user_id: int, name: str, faculty: str) -> None:
    _exec("UPDATE users SET name = %s, faculty = %s WHERE id = %s", (name, faculty, user_id))


def update_password(user_id: int, password_hash: str) -> None:
    _exec("UPDATE users SET password_hash = %s WHERE id = %s", (password_hash, user_id))


def set_role(user_id: int, role: str) -> None:
    _exec("UPDATE users SET role = %s WHERE id = %s", (role, user_id))


def list_users() -> list[dict]:
    return _all("SELECT id, name, email, role, faculty, created_at FROM users ORDER BY id")


def user_stats(user_id: int) -> dict:
    return _one("""SELECT
        (SELECT COUNT(*) FROM conversations WHERE user_id = %s) AS chats,
        (SELECT COUNT(*) FROM messages m JOIN conversations c ON c.id = m.conversation_id
          WHERE c.user_id = %s AND m.role = 'user') AS questions""", (user_id, user_id))


# ---------------------------------------------------------------- sessions
def create_session(user_id: int, token_hash: str, expires_at: datetime) -> None:
    _exec("DELETE FROM sessions WHERE expires_at < %s", (now(),))          # tidy up expired ones
    _exec("INSERT INTO sessions (user_id, token_hash, expires_at, created_at) VALUES (%s, %s, %s, %s)",
          (user_id, token_hash, expires_at, now()))


def get_session_user(token_hash: str) -> dict | None:
    return _one("SELECT u.* FROM sessions s JOIN users u ON u.id = s.user_id "
                "WHERE s.token_hash = %s AND s.expires_at > %s", (token_hash, now()))


def delete_session(token_hash: str) -> None:
    _exec("DELETE FROM sessions WHERE token_hash = %s", (token_hash,))


# ----------------------------------------------------------- conversations
def create_conversation(user_id: int, title: str = "New chat") -> int:
    t = now()
    return _exec("INSERT INTO conversations (user_id, title, created_at, updated_at) VALUES (%s, %s, %s, %s)",
                 (user_id, title, t, t))


def get_conversation(conv_id: int, user_id: int) -> dict | None:
    """Ownership is enforced here: a user can only load their own conversations."""
    return _one("SELECT * FROM conversations WHERE id = %s AND user_id = %s", (conv_id, user_id))


def count_messages(conv_id: int) -> int:
    return _one("SELECT COUNT(*) AS n FROM messages WHERE conversation_id = %s", (conv_id,))["n"]


def rename_conversation(conv_id: int, title: str) -> None:
    _exec("UPDATE conversations SET title = %s WHERE id = %s", (title, conv_id))


def list_conversations(user_id: int) -> list[dict]:
    return _all("""SELECT c.id, c.title, c.updated_at AS last_time, COUNT(m.id) AS n_messages
                   FROM conversations c JOIN messages m ON m.conversation_id = c.id
                   WHERE c.user_id = %s GROUP BY c.id, c.title, c.updated_at
                   ORDER BY c.updated_at DESC, c.id DESC""", (user_id,))


def delete_conversation(conv_id: int, user_id: int) -> None:
    _exec("DELETE FROM conversations WHERE id = %s AND user_id = %s", (conv_id, user_id))


def delete_all_conversations(user_id: int) -> None:
    _exec("DELETE FROM conversations WHERE user_id = %s", (user_id,))


# ---------------------------------------------------------------- messages
def add_message(conv_id: int, role: str, content: str, response_ms: int | None = None) -> int:
    t = now()
    with connect() as conn, conn.cursor() as cur:
        cur.execute("INSERT INTO messages (conversation_id, role, content, response_ms, created_at) "
                    "VALUES (%s, %s, %s, %s, %s)", (conv_id, role, content, response_ms, t))
        message_id = cur.lastrowid
        cur.execute("UPDATE conversations SET updated_at = %s WHERE id = %s", (t, conv_id))
    return message_id


def add_sources(message_id: int, sources: list[dict]) -> None:
    with connect() as conn, conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO message_sources (message_id, title, section, category, score) VALUES (%s, %s, %s, %s, %s)",
            [(message_id, s["title"][:255], s["section"][:255], s["category"][:100], s.get("score"))
             for s in sources])


def get_messages(conv_id: int) -> list[dict]:
    rows = _all("""SELECT m.id, m.role, m.content, m.response_ms, m.created_at AS time,
                   (SELECT f.helpful FROM feedback f WHERE f.message_id = m.id AND f.helpful IS NOT NULL
                    ORDER BY f.id DESC LIMIT 1) AS reaction
                   FROM messages m WHERE m.conversation_id = %s ORDER BY m.id""", (conv_id,))
    sources = _all("""SELECT s.message_id, s.title, s.section, s.category, s.score FROM message_sources s
                      JOIN messages m ON m.id = s.message_id WHERE m.conversation_id = %s ORDER BY s.id""", (conv_id,))
    by_msg: dict[int, list] = {}
    for s in sources:
        by_msg.setdefault(s.pop("message_id"), []).append(s)
    for r in rows:
        r["time"] = parse_time(r["time"])
        r["sources"] = by_msg.get(r["id"], [])
    return rows


# ---------------------------------------------------------------- feedback
def set_reaction(user_id: int, message_id: int, helpful: int) -> None:
    """Thumbs up/down on one answer (one reaction per user per answer)."""
    with connect() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM feedback WHERE user_id = %s AND message_id = %s AND helpful IS NOT NULL",
                    (user_id, message_id))
        cur.execute("INSERT INTO feedback (user_id, message_id, helpful, created_at) VALUES (%s, %s, %s, %s)",
                    (user_id, message_id, helpful, now()))


def add_feedback(user_id: int, rating: int, category: str, comment: str) -> int:
    return _exec("INSERT INTO feedback (user_id, rating, category, comment, created_at) VALUES (%s, %s, %s, %s, %s)",
                 (user_id, rating, category, comment, now()))


def list_feedback(limit: int = 200) -> list[dict]:
    return _all("""SELECT f.created_at, COALESCE(u.name, '(deleted user)') AS user, f.rating, f.category, f.comment
                   FROM feedback f LEFT JOIN users u ON u.id = f.user_id
                   WHERE f.rating IS NOT NULL ORDER BY f.id DESC LIMIT %s""", (limit,))


def system_summary() -> dict:
    return _one("""SELECT
        (SELECT COUNT(*) FROM users) AS users,
        (SELECT COUNT(*) FROM conversations) AS chats,
        (SELECT COUNT(*) FROM messages WHERE role = 'user') AS questions,
        (SELECT ROUND(AVG(response_ms)) FROM messages WHERE role = 'assistant' AND response_ms IS NOT NULL) AS avg_response_ms,
        (SELECT ROUND(AVG(rating), 2) FROM feedback WHERE rating IS NOT NULL) AS avg_rating,
        (SELECT COUNT(*) FROM feedback WHERE helpful = 1) AS thumbs_up,
        (SELECT COUNT(*) FROM feedback WHERE helpful = 0) AS thumbs_down""")


def rating_distribution() -> dict:
    """{1: n, 2: n, ... 5: n} number of star ratings per level."""
    counts = {i: 0 for i in range(1, 6)}
    for r in _all("SELECT rating, COUNT(*) AS n FROM feedback WHERE rating IS NOT NULL GROUP BY rating"):
        counts[int(r["rating"])] = int(r["n"])
    return counts


def feedback_by_category() -> list[dict]:
    return _all("""SELECT category, COUNT(*) AS responses, ROUND(AVG(rating), 2) AS avg_rating
                   FROM feedback WHERE rating IS NOT NULL GROUP BY category ORDER BY avg_rating DESC""")


# ----------------------------------------------------------- announcements
def list_announcements() -> list[dict]:
    return _all("SELECT * FROM announcements ORDER BY created_at DESC, id DESC")


def add_announcement(title: str, body: str, tag: str, author_id: int) -> int:
    return _exec("INSERT INTO announcements (title, body, tag, author_id, created_at) VALUES (%s, %s, %s, %s, %s)",
                 (title, body, tag, author_id, now()))


def update_announcement(ann_id: int, title: str, body: str, tag: str) -> None:
    _exec("UPDATE announcements SET title = %s, body = %s, tag = %s WHERE id = %s", (title, body, tag, ann_id))


def delete_announcement(ann_id: int) -> None:
    _exec("DELETE FROM announcements WHERE id = %s", (ann_id,))


# ------------------------------------------------------ knowledge documents
def sync_documents(docs: list[dict], uploaded_by: int | None = None) -> None:
    """docs: [{category, filename, chunk_count}] = what is currently on disk."""
    with connect() as conn, conn.cursor() as cur:
        for d in docs:
            cur.execute("""INSERT INTO knowledge_documents (filename, category, chunk_count, uploaded_by, created_at)
                           VALUES (%s, %s, %s, %s, %s)
                           ON DUPLICATE KEY UPDATE chunk_count = VALUES(chunk_count)""",
                        (d["filename"], d["category"], d["chunk_count"], uploaded_by, now()))
        keep = {(d["category"], d["filename"]) for d in docs}
        cur.execute("SELECT id, category, filename FROM knowledge_documents")
        for row in cur.fetchall():
            if (row["category"], row["filename"]) not in keep:
                cur.execute("DELETE FROM knowledge_documents WHERE id = %s", (row["id"],))


def list_documents() -> list[dict]:
    return _all("""SELECT d.category, d.filename, d.chunk_count, d.created_at, u.name AS uploaded_by
                   FROM knowledge_documents d LEFT JOIN users u ON u.id = d.uploaded_by
                   ORDER BY d.category, d.filename""")