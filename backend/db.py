"""SQLite storage for accounts, sessions and monthly usage (S4-05).

Stdlib sqlite3 only. One shared connection guarded by a lock: FastAPI runs the
sync endpoints in a thread pool, and every statement here is tiny, so
serialising them costs nothing at this scale and also works for ":memory:"
(used by the tests). WAL mode keeps readers and the writer from blocking each
other if a second process ever opens the same file.

DATABASE_PATH (env) picks the file; default backend/data/clausecheck.db. On
Render's free plan the disk is ephemeral, so the data is lost on every
redeploy/restart (see README, "Privacy" and "Deployment").
"""

import logging
import os
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

logger = logging.getLogger("clausecheck")

DEFAULT_PATH = Path(__file__).resolve().parent / "data" / "clausecheck.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    email         TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    plan          TEXT    NOT NULL DEFAULT 'free',
    created_at    INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT    PRIMARY KEY,           -- sha256 of the cookie value
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at INTEGER NOT NULL,
    expires_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS sessions_user ON sessions(user_id);
CREATE TABLE IF NOT EXISTS usage (
    user_or_guest_key TEXT    NOT NULL,       -- "user:<id>" or "guest:<client ip>"
    period            TEXT    NOT NULL,       -- calendar month in UTC, "YYYY-MM"
    count             INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (user_or_guest_key, period)
);
"""

_lock = threading.RLock()
_conn: sqlite3.Connection | None = None
_path: str | None = None


def _resolve_path(path: str | None) -> str:
    if path:
        return path
    return os.getenv("DATABASE_PATH") or str(DEFAULT_PATH)


def _ensure_private_dir(directory: Path) -> None:
    """Create the data folder owner-only (0700). Existing folders are left alone;
    chmod is best effort (Windows ignores most of it)."""
    if directory.exists():
        return
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        os.chmod(directory, 0o700)
    except OSError:
        pass


def configure(path: str | None = None) -> str:
    """(Re)open the database at `path` (or DATABASE_PATH) and create the schema."""
    global _conn, _path
    with _lock:
        close()
        target = _resolve_path(path)
        if target != ":memory:":
            _ensure_private_dir(Path(target).parent)
        # isolation_level=None: autocommit; transactions are explicit (BEGIN IMMEDIATE).
        conn = sqlite3.connect(target, check_same_thread=False, isolation_level=None, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        if target != ":memory:":
            conn.execute("PRAGMA journal_mode = WAL")
        conn.executescript(SCHEMA)
        _conn, _path = conn, target
        return target


def close() -> None:
    global _conn
    with _lock:
        if _conn is not None:
            _conn.close()
            _conn = None


def _connection() -> sqlite3.Connection:
    if _conn is None:
        configure(_path)
    return _conn


@contextmanager
def transaction() -> Iterator[sqlite3.Connection]:
    """Exclusive access + one write transaction; rolls back on any exception."""
    with _lock:
        conn = _connection()
        conn.execute("BEGIN IMMEDIATE")
        try:
            yield conn
        except BaseException:
            conn.execute("ROLLBACK")
            raise
        try:
            conn.execute("COMMIT")
        except BaseException:
            # Never leave the shared connection inside an open transaction.
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise


@contextmanager
def reader() -> Iterator[sqlite3.Connection]:
    """Exclusive access for reads (the connection is shared between threads)."""
    with _lock:
        yield _connection()
