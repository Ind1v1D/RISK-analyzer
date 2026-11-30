"""Accounts and sessions (S4-05): email + password, opaque session tokens.

Passwords: stdlib hashlib.scrypt with a random 16-byte salt per password,
stored as "scrypt$n$r$p$<salt hex>$<hash hex>" and compared with
hmac.compare_digest. Only the email and this hash are stored.

Sessions: the cookie holds a random token (secrets.token_urlsafe(32)); the
database stores only its sha256, so a leaked database cannot be replayed as
cookies. Sessions expire after SESSION_DAYS.
"""

import hashlib
import hmac
import logging
import os
import re
import secrets
import sqlite3
import threading
import time

import db
from plans import DEFAULT_PLAN, PLANS

logger = logging.getLogger("clausecheck")

PASSWORD_MIN = 8
PASSWORD_MAX = 256  # scrypt handles long input, but there is no reason to accept megabytes
EMAIL_MAX = 254
SESSION_DAYS = 30
SESSION_SECONDS = SESSION_DAYS * 24 * 3600

# scrypt cost: 2**14 * 8 * 128 B = 16 MB of memory, ~50 ms per hash.
SCRYPT_N, SCRYPT_R, SCRYPT_P = 2**14, 8, 1
SCRYPT_MAXMEM = 64 * 1024 * 1024
SALT_BYTES = 16


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


# Each scrypt hash needs 16 MB; Render free has 512 MB. At most this many run at
# once (sign-up, sign-in, the dummy hash for unknown emails, demo seeding).
AUTH_HASH_CONCURRENCY = max(1, _env_int("AUTH_HASH_CONCURRENCY", 4))
_hash_slots = threading.BoundedSemaphore(AUTH_HASH_CONCURRENCY)

DEMO_EMAILS = {plan: f"{plan}@demo.clausecheck" for plan in PLANS}

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def now() -> float:
    """Wall clock for session expiry (patched in tests)."""
    return time.time()


class EmailTaken(Exception):
    pass


# --- validation ---------------------------------------------------------------

def normalize_email(raw: str | None) -> str | None:
    """Stripped, lower-cased email, or None if it does not look like one."""
    email = (raw or "").strip().lower()
    if len(email) > EMAIL_MAX or not _EMAIL_RE.match(email):
        return None
    return email


def password_ok(password: str | None) -> bool:
    return password is not None and PASSWORD_MIN <= len(password) <= PASSWORD_MAX


# --- passwords ----------------------------------------------------------------

def _scrypt(password: str, salt: bytes, n: int, r: int, p: int) -> bytes:
    """Every hash and verify goes through here, so the semaphore bounds memory use."""
    with _hash_slots:
        return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=n, r=r, p=p, maxmem=SCRYPT_MAXMEM, dklen=32)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(SALT_BYTES)
    digest = _scrypt(password, salt, SCRYPT_N, SCRYPT_R, SCRYPT_P)
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, n, r, p, salt_hex, digest_hex = stored.split("$")
        if scheme != "scrypt":
            return False
        digest = _scrypt(password, bytes.fromhex(salt_hex), int(n), int(r), int(p))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(digest, bytes.fromhex(digest_hex))


# Used when the email is unknown, so a failed sign-in takes the same time either way.
_DUMMY_HASH = hash_password(secrets.token_urlsafe(16))


# --- users --------------------------------------------------------------------

def create_user(email: str, password: str, plan: str = DEFAULT_PLAN) -> int:
    """Insert a user (email must already be normalised); raises EmailTaken."""
    password_hash = hash_password(password)
    try:
        with db.transaction() as conn:
            cur = conn.execute(
                "INSERT INTO users (email, password_hash, plan, created_at) VALUES (?, ?, ?, ?)",
                (email, password_hash, plan, int(now())),
            )
            return cur.lastrowid
    except sqlite3.IntegrityError as exc:
        raise EmailTaken(email) from exc


def get_user_by_email(email: str) -> sqlite3.Row | None:
    with db.reader() as conn:
        return conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()


def authenticate(email: str | None, password: str) -> sqlite3.Row | None:
    """The user row if email + password match, else None (same work either way)."""
    row = get_user_by_email(email) if email else None
    if row is None:
        verify_password(password, _DUMMY_HASH)
        return None
    return row if verify_password(password, row["password_hash"]) else None


def set_plan(user_id: int, plan: str) -> None:
    if plan not in PLANS:
        raise ValueError(plan)
    with db.transaction() as conn:
        conn.execute("UPDATE users SET plan = ? WHERE id = ?", (plan, user_id))


# --- sessions -----------------------------------------------------------------

def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(user_id: int) -> str:
    """New session; returns the raw token for the cookie (only its hash is stored)."""
    token = secrets.token_urlsafe(32)
    current = int(now())
    with db.transaction() as conn:
        conn.execute("DELETE FROM sessions WHERE expires_at <= ?", (current,))  # housekeeping
        conn.execute(
            "INSERT INTO sessions (token_hash, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (_token_hash(token), user_id, current, current + SESSION_SECONDS),
        )
    return token


def session_user(token: str | None) -> sqlite3.Row | None:
    """The user of a valid, unexpired session token, else None."""
    if not token or len(token) > 128:
        return None
    with db.reader() as conn:
        return conn.execute(
            "SELECT users.* FROM sessions JOIN users ON users.id = sessions.user_id "
            "WHERE sessions.token_hash = ? AND sessions.expires_at > ?",
            (_token_hash(token), int(now())),
        ).fetchone()


def delete_session(token: str | None) -> None:
    if not token:
        return
    with db.transaction() as conn:
        conn.execute("DELETE FROM sessions WHERE token_hash = ?", (_token_hash(token),))


# --- demo accounts ------------------------------------------------------------

def seed_demo_accounts() -> list[str]:
    """DEMO_ACCOUNTS=1: one account per plan, password from DEMO_PASSWORD.

    Never uses a built-in password: without DEMO_PASSWORD nothing is created.
    Existing demo accounts keep their plan and usage; their password is reset
    to DEMO_PASSWORD if it changed. Returns the seeded emails.
    """
    if os.getenv("DEMO_ACCOUNTS", "0").strip() != "1":
        return []
    password = os.getenv("DEMO_PASSWORD", "")
    if not password:
        logger.warning("DEMO_ACCOUNTS=1 but DEMO_PASSWORD is not set; demo accounts were not created")
        return []
    if not password_ok(password):
        logger.warning("DEMO_PASSWORD must be %d-%d characters; demo accounts were not created", PASSWORD_MIN, PASSWORD_MAX)
        return []

    seeded = []
    for plan, email in DEMO_EMAILS.items():
        row = get_user_by_email(email)
        if row is None:
            try:
                create_user(email, password, plan)
            except EmailTaken:  # created concurrently by another worker
                pass
        elif not verify_password(password, row["password_hash"]):
            with db.transaction() as conn:
                conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(password), row["id"]))
        seeded.append(email)
    logger.info("Demo accounts ready: %s", ", ".join(seeded))
    return seeded
