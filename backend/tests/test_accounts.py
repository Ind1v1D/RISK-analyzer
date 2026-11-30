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
    assert body["plan"] == "free" and body["used"] == 0 and body["limit"] == 1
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
        "used": 0, "limit": 40, "period": None, "plans_enabled": True,
    }
    assert client.get("/api/account").json()["plan"] == "business"
    r = client.post("/api/account/plan", json={"plan": "free"})
    assert r.json()["plan"] == "free" and r.json()["limit"] == 1


def test_plans_endpoint_lists_business_case_numbers(client):
    body = client.get("/api/plans").json()
    assert body["currency"] == "KZT"
    assert body["plans"] == [
        {"id": "free", "price_kzt": 0, "monthly_limit": 1},
        {"id": "basic", "price_kzt": 2990, "monthly_limit": 10},
        {"id": "business", "price_kzt": 9990, "monthly_limit": 40},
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
