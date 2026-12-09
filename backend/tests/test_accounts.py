"""Accounts, sessions, CSRF and the demo checkout (S4-05)."""

import logging

import pytest
from fastapi.testclient import TestClient

import account_router
import accounts
import db
import main
from limits import RateLimiter
from messages import msg

CSRF = {"X-Requested-With": "ClauseCheck"}
PASSWORD = "correct horse battery"


@pytest.fixture(autouse=True)
def plans_on(monkeypatch):
    monkeypatch.setenv("PLANS_ENABLED", "1")
    monkeypatch.setenv("DEMO_CHECKOUT", "1")


@pytest.fixture
def client():
    return TestClient(main.app, headers=CSRF)


def signup(client, email="user@example.com", password=PASSWORD, lang="en"):
    return client.post(f"/api/auth/signup?lang={lang}", json={"email": email, "password": password})


def signin(client, email="user@example.com", password=PASSWORD, lang="en"):
    return client.post(f"/api/auth/signin?lang={lang}", json={"email": email, "password": password})


# --- sign-up / sign-in / sign-out --------------------------------------------

def test_signup_creates_account_and_signs_in(client):
    r = signup(client, email="  New.User@Example.COM ")
    assert r.status_code == 200
    body = r.json()
    assert body["signed_in"] is True
    assert body["email"] == "new.user@example.com"  # normalised
    assert body["plan"] == "free" and body["used"] == 0 and body["limit"] == 3
    assert account_router.SESSION_COOKIE in client.cookies
    assert client.get("/api/account").json()["email"] == "new.user@example.com"


def test_signin_and_signout_happy_path(client):
    signup(client)
    client.cookies.clear()
    assert client.get("/api/account").json()["signed_in"] is False

    r = signin(client, email="USER@example.com")
    assert r.status_code == 200 and r.json()["signed_in"] is True
    token = client.cookies.get(account_router.SESSION_COOKIE)

    r = client.post("/api/auth/signout")
    assert r.status_code == 200 and r.json()["signed_in"] is False
    assert account_router.SESSION_COOKIE not in client.cookies
    # The old token is gone server-side too, not just from the browser.
    client.cookies.set(account_router.SESSION_COOKIE, token)
    assert client.get("/api/account").json()["signed_in"] is False


def test_duplicate_email_is_rejected_case_insensitively(client):
    assert signup(client, email="dup@example.com").status_code == 200
    r = signup(client, email="DUP@example.com", lang="ru")
    assert r.status_code == 409
    assert r.json()["detail"] == msg("email_taken", "ru")


@pytest.mark.parametrize("email", ["", "no-at-sign", "a@b", "a b@c.com", "x@" + "y" * 260 + ".com"])
def test_invalid_email_is_rejected(client, email):
    r = signup(client, email=email)
    assert r.status_code == 422 and r.json()["detail"] == msg("email_invalid", "en")


def test_short_password_is_rejected(client):
    r = signup(client, password="1234567", lang="kk")
    assert r.status_code == 422
    assert r.json()["detail"] == msg("password_length", "kk", min=8, max=256)
    assert signup(client, password="12345678").status_code == 200


def test_wrong_password_and_unknown_email_give_the_same_generic_error(client):
    signup(client)
    client.cookies.clear()
    wrong = signin(client, password="not the password")
    unknown = signin(client, email="nobody@example.com")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json()["detail"] == unknown.json()["detail"] == msg("auth_failed", "en")
    assert account_router.SESSION_COOKIE not in client.cookies


def test_password_is_hashed_with_unique_salts(client):
    signup(client, email="a@example.com")
    signup(client, email="b@example.com")
    with db.reader() as conn:
        hashes = [row["password_hash"] for row in conn.execute("SELECT password_hash FROM users")]
    assert len(hashes) == 2
    assert all(PASSWORD not in h and h.startswith("scrypt$") for h in hashes)
    salts = [h.split("$")[4] for h in hashes]
    assert salts[0] != salts[1] and hashes[0] != hashes[1]
    assert accounts.verify_password(PASSWORD, hashes[0])
    assert not accounts.verify_password(PASSWORD + "x", hashes[0])


def test_session_token_is_stored_hashed(client):
    signup(client)
    token = client.cookies.get(account_router.SESSION_COOKIE)
    with db.reader() as conn:
        stored = conn.execute("SELECT token_hash FROM sessions").fetchone()["token_hash"]
    assert stored != token and len(stored) == 64


def test_session_cookie_flags(client):
    cookie = signup(client).headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=lax" in cookie
    assert "path=/" in cookie
    assert f"max-age={accounts.SESSION_SECONDS}" in cookie
    assert "secure" not in cookie  # plain http (tests, local dev)


def test_session_cookie_is_secure_over_https():
    https = TestClient(main.app, base_url="https://testserver", headers=CSRF)
    assert "secure" in signup(https).headers["set-cookie"].lower()


def test_session_cookie_is_secure_behind_trusted_https_proxy(client, monkeypatch):
    monkeypatch.setenv("TRUST_PROXY", "1")
    r = client.post(
        "/api/auth/signup",
        json={"email": "p@example.com", "password": PASSWORD},
        headers={"X-Forwarded-Proto": "https", "X-Forwarded-For": "1.2.3.4"},
    )
    assert "secure" in r.headers["set-cookie"].lower()


def test_forwarded_proto_is_ignored_without_trust_proxy(client, monkeypatch):
    monkeypatch.setenv("TRUST_PROXY", "0")
    r = client.post(
        "/api/auth/signup",
        json={"email": "p@example.com", "password": PASSWORD},
        headers={"X-Forwarded-Proto": "https"},
    )
    assert "secure" not in r.headers["set-cookie"].lower()


def test_expired_session_is_rejected_and_cookie_cleared(client, monkeypatch):
    signup(client)
    real_now = accounts.now()
    monkeypatch.setattr(accounts, "now", lambda: real_now + accounts.SESSION_SECONDS + 1)
    r = client.get("/api/account")
    assert r.json()["signed_in"] is False
    assert account_router.SESSION_COOKIE not in client.cookies


def test_garbage_session_cookie_is_treated_as_guest(client):
    client.cookies.set(account_router.SESSION_COOKIE, "made-up")
    assert client.get("/api/account").json()["signed_in"] is False


# --- CSRF ---------------------------------------------------------------------

@pytest.mark.parametrize("path,body", [
    ("/api/auth/signup", {"email": "c@example.com", "password": PASSWORD}),
    ("/api/auth/signin", {"email": "c@example.com", "password": PASSWORD}),
    ("/api/auth/signout", None),
    ("/api/account/plan", {"plan": "basic"}),
])
def test_state_changing_endpoints_require_csrf_header(path, body):
    bare = TestClient(main.app)
    r = bare.post(f"{path}?lang=ru", json=body)
    assert r.status_code == 403
    assert r.json()["detail"] == msg("csrf_failed", "ru")
    wrong = bare.post(path, json=body, headers={"X-Requested-With": "XMLHttpRequest"})
    assert wrong.status_code == 403


def test_csrf_failure_creates_no_account():
    TestClient(main.app).post("/api/auth/signup", json={"email": "c@example.com", "password": PASSWORD})
    assert accounts.get_user_by_email("c@example.com") is None


def test_auth_attempts_are_rate_limited(client, monkeypatch):
    monkeypatch.setattr(account_router, "auth_limiter", RateLimiter(2, 100))
    assert signin(client).status_code == 401
    assert signin(client).status_code == 401
    r = signin(client, lang="kk")
    assert r.status_code == 429
    assert r.json()["detail"] == msg("rate_limited", "kk")
    assert int(r.headers["Retry-After"]) > 0


# --- demo checkout ------------------------------------------------------------

def test_upgrade_requires_sign_in(client):
    r = client.post("/api/account/plan?lang=kk", json={"plan": "basic"})
    assert r.status_code == 401
    assert r.json()["detail"] == msg("sign_in_required", "kk")


@pytest.mark.parametrize("plan", ["gold", "", "FREE ", None])
def test_invalid_plan_is_rejected(client, plan):
    signup(client)
    r = client.post("/api/account/plan", json={"plan": plan} if plan is not None else {})
    if plan == "FREE ":  # normalised, so this one is valid
        assert r.status_code == 200 and r.json()["plan"] == "free"
        return
    assert r.status_code == 422
    if plan is not None:
        assert r.json()["detail"] == msg("invalid_plan", "en")


def test_upgrade_and_downgrade_switch_plan_immediately(client):
    signup(client)
    r = client.post("/api/account/plan", json={"plan": "business"})
    assert r.status_code == 200
    assert r.json() | {"period": None} == {
        "signed_in": True, "email": "user@example.com", "plan": "business",
        "used": 0, "limit": 50, "period": None, "plans_enabled": True, "demo_checkout": True,
        "features": {"summary": True, "pdf_report": True},
    }
    assert client.get("/api/account").json()["plan"] == "business"
    r = client.post("/api/account/plan", json={"plan": "free"})
    assert r.json()["plan"] == "free" and r.json()["limit"] == 3


def test_plans_endpoint_lists_business_case_numbers(client):
    body = client.get("/api/plans").json()
    assert body["currency"] == "KZT"
    locked = {"summary": False, "pdf_report": False}
    assert body["plans"] == [
        {"id": "free", "price_kzt": 0, "monthly_limit": 3, "features": locked},
        {"id": "basic", "price_kzt": 2990, "monthly_limit": 15, "features": locked},
        {"id": "business", "price_kzt": 9990, "monthly_limit": 50,
         "features": {"summary": True, "pdf_report": True}},
    ]


# --- demo seeding -------------------------------------------------------------

def test_demo_seeding_skipped_without_password(monkeypatch, caplog):
    monkeypatch.setenv("DEMO_ACCOUNTS", "1")
    with caplog.at_level(logging.WARNING, logger="clausecheck"):
        assert accounts.seed_demo_accounts() == []
    assert "DEMO_PASSWORD" in caplog.text
    assert accounts.get_user_by_email("free@demo.clausecheck") is None


def test_demo_seeding_off_by_default(monkeypatch):
    monkeypatch.setenv("DEMO_PASSWORD", "demo-password-1")
    assert accounts.seed_demo_accounts() == []
    assert accounts.get_user_by_email("basic@demo.clausecheck") is None


def test_demo_seeding_rejects_short_password(monkeypatch):
    monkeypatch.setenv("DEMO_ACCOUNTS", "1")
    monkeypatch.setenv("DEMO_PASSWORD", "short")
    assert accounts.seed_demo_accounts() == []


def test_demo_seeding_creates_one_account_per_plan_on_startup(monkeypatch):
    monkeypatch.setenv("DEMO_ACCOUNTS", "1")
    monkeypatch.setenv("DEMO_PASSWORD", "demo-password-1")
    with TestClient(main.app, headers=CSRF) as client:  # runs the lifespan (schema + seeding)
        for plan in ("free", "basic", "business"):
            r = signin(client, email=f"{plan}@demo.clausecheck", password="demo-password-1")
            assert r.status_code == 200 and r.json()["plan"] == plan
    # Idempotent; a changed DEMO_PASSWORD takes over on the next start.
    monkeypatch.setenv("DEMO_PASSWORD", "demo-password-2")
    assert len(accounts.seed_demo_accounts()) == 3
    assert accounts.authenticate("free@demo.clausecheck", "demo-password-2") is not None
    with db.reader() as conn:
        assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 3


def test_database_file_and_directory_are_created(tmp_path):
    target = tmp_path / "nested" / "dir" / "app.db"
    db.configure(str(target))
    assert target.is_file()
    with db.reader() as conn:
        assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"users", "sessions", "usage"} <= tables


# --- review hardening -----------------------------------------------------------

def test_checkout_disabled_returns_403_and_keeps_the_plan(client, monkeypatch):
    monkeypatch.setenv("DEMO_CHECKOUT", "0")
    signup(client)
    assert client.get("/api/account").json()["demo_checkout"] is False
    assert client.get("/api/plans").json()["demo_checkout"] is False
    r = client.post("/api/account/plan?lang=kk", json={"plan": "business"})
    assert r.status_code == 403
    assert r.json()["detail"] == msg("checkout_disabled", "kk")
    assert client.get("/api/account").json()["plan"] == "free"


def test_checkout_is_off_by_default(client, monkeypatch):
    monkeypatch.delenv("DEMO_CHECKOUT")
    signup(client)
    assert client.post("/api/account/plan", json={"plan": "basic"}).status_code == 403


def test_checkout_enabled_is_exposed(client):
    assert client.get("/api/account").json()["demo_checkout"] is True
    assert client.get("/api/plans").json()["demo_checkout"] is True


@pytest.mark.parametrize("path", ["/api/auth/signin", "/api/auth/signup", "/api/auth/signout", "/api/account/plan"])
def test_oversized_auth_bodies_are_rejected_before_parsing(client, path, monkeypatch):
    calls = []
    monkeypatch.setattr(account_router.auth_limiter, "check", lambda c: calls.append(c))
    body = '{"email": "a@example.com", "password": "' + "x" * (1024 * 1024) + '"}'
    r = client.post(f"{path}?lang=ru", content=body, headers={"Content-Type": "application/json"})
    assert r.status_code == 413
    assert r.json()["detail"] == msg("request_too_large", "ru")
    assert calls == []  # rejected before the rate limiter (and CSRF, parsing) ran


def test_small_auth_body_limit_also_stops_streamed_bodies(client):
    def chunks():
        for _ in range(64):
            yield b"x" * 1024

    r = client.post("/api/auth/signin", content=chunks(), headers={"Content-Type": "application/json"})
    assert r.status_code == 413


@pytest.mark.parametrize("path,body", [
    ("/api/auth/signin", {"email": ["secret-input"], "password": 5}),
    ("/api/auth/signup", {"email": {"x": "secret-input"}, "password": "p"}),
    ("/api/account/plan", {"plan": ["secret-input"]}),
    ("/api/compare", {"v1": ["secret-input"], "v2": "x"}),
])
def test_wrong_json_types_get_translated_422_without_echo(client, path, body):
    r = client.post(f"{path}?lang=ru", json=body)
    assert r.status_code == 422
    assert r.json() == {"detail": msg("invalid_request", "ru")}
    assert "secret-input" not in r.text


def test_scrypt_concurrency_is_bounded(monkeypatch):
    import threading

    slots = threading.BoundedSemaphore(2)
    monkeypatch.setattr(accounts, "_hash_slots", slots)
    active, peak, lock = [0], [0], threading.Lock()
    real = accounts.hashlib.scrypt

    def tracking(*args, **kwargs):
        with lock:
            active[0] += 1
            peak[0] = max(peak[0], active[0])
        try:
            return real(*args, **kwargs)
        finally:
            with lock:
                active[0] -= 1

    monkeypatch.setattr(accounts.hashlib, "scrypt", tracking)
    threads = [threading.Thread(target=accounts.hash_password, args=("password-123",)) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert 1 <= peak[0] <= 2


def test_failed_commit_rolls_back_and_leaves_connection_usable(monkeypatch):
    import sqlite3

    real_conn = db._connection()

    class FailingCommit:
        def __init__(self, conn):
            self._conn = conn

        def execute(self, sql, *args):
            if sql == "COMMIT":
                raise sqlite3.OperationalError("disk I/O error")
            return self._conn.execute(sql, *args)

        def __getattr__(self, name):
            return getattr(self._conn, name)

    monkeypatch.setattr(db, "_connection", lambda: FailingCommit(real_conn))
    with pytest.raises(sqlite3.OperationalError):
        with db.transaction() as conn:
            conn.execute("INSERT INTO users (email, password_hash, created_at) VALUES ('z@example.com', 'h', 0)")
    assert real_conn.in_transaction is False
    monkeypatch.undo()
    assert accounts.get_user_by_email("z@example.com") is None
    assert accounts.create_user("z@example.com", "password-123") > 0  # connection still works


def test_data_directory_is_private(tmp_path):
    import os
    import stat

    target = tmp_path / "private" / "app.db"
    db.configure(str(target))
    if os.name == "posix":
        assert stat.S_IMODE(target.parent.stat().st_mode) == 0o700
    else:
        assert target.parent.is_dir()  # chmod is best effort on Windows
