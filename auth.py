"""Registration, login and password hashing (PBKDF2-SHA256 from the standard library)."""
from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
from datetime import timedelta

import streamlit as st

import db

ITERATIONS = 600_000
COOKIE_NAME = "pji_session"
SESSION_DAYS = 7
MIN_PASSWORD = 8
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
ALLOWED_EMAIL_DOMAINS: tuple[str, ...] = ()     # e.g. ("uitm.edu.my",) to accept UiTM emails only


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, iters, salt, digest = stored.split("$")
        new = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(iters))
        return hmac.compare_digest(new.hex(), digest)
    except (ValueError, AttributeError):
        return False


_DUMMY_HASH = hash_password("not-a-real-password")


def _public(user: dict) -> dict:
    """What we keep in the session: never the password hash."""
    return {k: user[k] for k in ("id", "name", "email", "role", "faculty")}


def register(name: str, email: str, password: str, confirm: str, faculty: str) -> tuple[dict | None, str | None]:
    name, email, faculty = name.strip(), email.strip().lower(), faculty.strip()
    if not name:
        return None, "Please enter your full name."
    if not EMAIL_RE.match(email):
        return None, "Please enter a valid email address."
    if ALLOWED_EMAIL_DOMAINS and email.split("@")[1] not in ALLOWED_EMAIL_DOMAINS:
        return None, "Please register with your UiTM email address."
    if len(password) < MIN_PASSWORD:
        return None, f"Password must be at least {MIN_PASSWORD} characters."
    if password != confirm:
        return None, "Passwords do not match."
    if db.get_user_by_email(email):
        return None, "An account with this email already exists."
    user_id = db.create_user(name, email, hash_password(password), faculty)
    return _public(db.get_user(user_id)), None


def login(email: str, password: str) -> tuple[dict | None, str | None]:
    user = db.get_user_by_email(email)
    if not user:
        verify_password(password, _DUMMY_HASH)          # same work whether or not the email exists
        return None, "Incorrect email or password."
    if not verify_password(password, user["password_hash"]):
        return None, "Incorrect email or password."
    return _public(user), None


def change_password(user_id: int, current: str, new: str, confirm: str) -> str | None:
    user = db.get_user(user_id)
    if not verify_password(current, user["password_hash"]):
        return "Your current password is incorrect."
    if len(new) < MIN_PASSWORD:
        return f"New password must be at least {MIN_PASSWORD} characters."
    if new != confirm:
        return "New passwords do not match."
    db.update_password(user_id, hash_password(new))
    return None


def current_user() -> dict | None:
    return st.session_state.get("user")


def login_session(user: dict) -> None:
    st.session_state.user = user


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def start_session(user: dict) -> None:
    """Log the user in AND remember them across page refreshes (cookie + database token)."""
    token = secrets.token_urlsafe(32)
    db.create_session(user["id"], _token_hash(token), db.now() + timedelta(days=SESSION_DAYS))
    st.session_state.session_token = token
    st.session_state.cookie_to_set = token          # app.py writes it into the browser on the next run
    login_session(user)


def restore_session() -> dict | None:
    """After a refresh: read the cookie and, if the token is valid and not expired, log the user back in."""
    try:
        token = st.context.cookies.get(COOKIE_NAME)
    except Exception:
        return None
    if not token:
        return None
    row = db.get_session_user(_token_hash(token))
    if not row:
        return None
    st.session_state.session_token = token
    user = _public(row)
    login_session(user)
    return user


def google_configured() -> bool:
    """True when .streamlit/secrets.toml has an [auth.google] section."""
    try:
        return "google" in st.secrets["auth"]
    except Exception:
        return False


def is_google_session() -> bool:
    try:
        return bool(st.user.is_logged_in)
    except Exception:
        return False


def sync_google_user() -> dict | None:
    """If the visitor signed in with Google, find or create their account and log them in."""
    if not is_google_session():
        return None
    info = st.user
    email = str(info.get("email") or "").strip().lower()
    if not email or info.get("email_verified") is False:
        return None
    row = db.get_user_by_email(email)
    if not row:
        name = str(info.get("name") or email.split("@")[0])[:100]
        # Google users never type a password here, so store an unguessable one
        user_id = db.create_user(name, email, hash_password(secrets.token_urlsafe(32)), "")
        row = db.get_user(user_id)
    user = _public(row)
    login_session(user)
    return user


def logout() -> None:
    google = is_google_session()
    token = st.session_state.get("session_token")
    if token:
        db.delete_session(_token_hash(token))       # the cookie left in the browser is now useless
    for key in ("user", "active_chat_id", "pending_prompt", "keep_chat", "_page", "auth_mode",
                "session_token", "cookie_to_set"):
        st.session_state.pop(key, None)
    if google:
        st.logout()                  # also clears Google's login cookie, otherwise we would log straight back in