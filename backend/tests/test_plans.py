"""Monthly plan quotas on /api/analyze (S4-05)."""

import threading
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

import main
import plans
from analysis import AnalysisError
from limits import AnalysisQueue, RateLimiter
from messages import msg
from prompts import ClauseFlag, ContractSummary

CSRF = {"X-Requested-With": "ClauseCheck"}
PASSWORD = "correct horse battery"
CONTRACT = "The Contractor shall deliver the work. Payment is due within 90 days of invoice. " * 2
SUMMARY = ContractSummary(contract_type="Services", parties=["A", "B"], overview="x", key_terms=[])
FLAGS = [ClauseFlag(clause_text="Payment is due within 90 days of invoice.", risk_level="Medium", explanation="Slow.")]


@pytest.fixture(autouse=True)
def setup(monkeypatch):
    monkeypatch.setenv("PLANS_ENABLED", "1")
    monkeypatch.setenv("DEMO_CHECKOUT", "1")
    monkeypatch.setattr(main, "rate_limiter", RateLimiter(1000, 100000))
    monkeypatch.setattr(main, "analysis_queue", AnalysisQueue(8, 1))
    monkeypatch.setattr("compare_router.rate_limiter", RateLimiter(1000, 100000))


@pytest.fixture
def ok_analysis(monkeypatch):
    calls = []

    def fake(text, lang="en", deadline=None):
        calls.append(text)
        return SUMMARY, FLAGS

    monkeypatch.setattr(main, "analyze_contract", fake)
    return calls


@pytest.fixture
def client():
    return TestClient(main.app, headers=CSRF)


def analyze(client, lang="en"):
    return client.post("/api/analyze", data={"text": CONTRACT, "lang": lang})


def signed_in_client(plan="free", email="user@example.com"):
    c = TestClient(main.app, headers=CSRF)
    assert c.post("/api/auth/signup", json={"email": email, "password": PASSWORD}).status_code == 200
    if plan != "free":
        assert c.post("/api/account/plan", json={"plan": plan}).status_code == 200
    return c


def set_clock(monkeypatch, year, month, day=15):
    monkeypatch.setattr(plans, "utcnow", lambda: datetime(year, month, day, 12, tzinfo=timezone.utc))


# --- guests -------------------------------------------------------------------

@pytest.mark.parametrize("lang", ["ru", "kk"])
def test_guest_gets_three_free_analyses_then_402(client, ok_analysis, lang):
    for n in range(1, 4):
        ok = analyze(client, lang)
        assert ok.status_code == 200
        assert ok.json()["usage"] | {"period": None} == {"plan": "free", "used": n, "limit": 3, "period": None}

    fourth = analyze(client, lang)
    assert fourth.status_code == 402
    assert fourth.headers["X-Quota-Exceeded"] == "1"
    body = fourth.json()
    assert isinstance(body["detail"], str)
    assert body["detail"] == msg("quota_exceeded", lang, used=3, limit=3, plan=msg("plan_free", lang))
    assert body["code"] == "quota_exceeded"
    assert body["usage"]["used"] == 3 and body["usage"]["limit"] == 3
    assert len(ok_analysis) == 3  # no AI call was made for the refused request


def test_guest_account_state_shows_usage(client, ok_analysis):
    state = client.get("/api/account").json()
    assert state | {"period": None} == {
        "signed_in": False, "plan": "free", "used": 0, "limit": 3, "period": None, "plans_enabled": True,
        "demo_checkout": True, "features": {"summary": False, "pdf_report": False},
    }
    analyze(client)
    assert client.get("/api/account").json()["used"] == 1


def test_guests_are_counted_per_client_ip(client, ok_analysis, monkeypatch):
    monkeypatch.setenv("TRUST_PROXY", "1")
    a = {"X-Forwarded-For": "10.0.0.1"}
    b = {"X-Forwarded-For": "10.0.0.2"}
    for _ in range(3):
        assert client.post("/api/analyze", data={"text": CONTRACT}, headers=a).status_code == 200
    assert client.post("/api/analyze", data={"text": CONTRACT}, headers=a).status_code == 402
    assert client.post("/api/analyze", data={"text": CONTRACT}, headers=b).status_code == 200


def test_quota_check_happens_after_input_validation(client, ok_analysis):
    assert client.post("/api/analyze", data={"text": "too short"}).status_code == 400
    assert client.post("/api/analyze", data={"lang": "en"}).status_code == 400
    assert client.get("/api/account").json()["used"] == 0


# --- signed-in users ----------------------------------------------------------

def test_basic_plan_allows_fifteen_per_month(ok_analysis):
    c = signed_in_client("basic")
    for n in range(1, 16):
        r = analyze(c)
        assert r.status_code == 200, n
        assert r.json()["usage"]["used"] == n and r.json()["usage"]["limit"] == 15
    r = analyze(c)
    assert r.status_code == 402
    assert r.json()["detail"] == msg("quota_exceeded", "en", used=15, limit=15, plan="Basic")


def test_upgrade_after_quota_unlocks_more_analyses(ok_analysis):
    c = signed_in_client("free")
    for _ in range(3):
        assert analyze(c).status_code == 200
    assert analyze(c).status_code == 402
    assert c.post("/api/account/plan", json={"plan": "basic"}).json()["limit"] == 15
    r = analyze(c)
    assert r.status_code == 200 and r.json()["usage"] == {**r.json()["usage"], "used": 4, "limit": 15, "plan": "basic"}


def test_user_and_guest_quotas_are_separate(client, ok_analysis):
    assert analyze(client).status_code == 200  # guest unit from this IP
    c = signed_in_client("free")
    assert analyze(c).status_code == 200  # the account has its own counter


def test_analyze_with_session_cookie_requires_csrf_header(ok_analysis):
    c = signed_in_client("basic")
    del c.headers["X-Requested-With"]
    r = c.post("/api/analyze", data={"text": CONTRACT, "lang": "ru"})
    assert r.status_code == 403
    assert r.json()["detail"] == msg("csrf_failed", "ru")
    assert ok_analysis == []


def test_guest_analyze_without_cookie_needs_no_csrf_header(ok_analysis):
    assert TestClient(main.app).post("/api/analyze", data={"text": CONTRACT}).status_code == 200


# --- only successes count -----------------------------------------------------

def test_failed_analysis_is_not_counted(client, monkeypatch):
    def boom(text, lang="en", deadline=None):
        raise AnalysisError(msg("ai_failed", lang), status=502)

    monkeypatch.setattr(main, "analyze_contract", boom)
    assert analyze(client).status_code == 502
    assert analyze(client).status_code == 502
    assert client.get("/api/account").json()["used"] == 0


def test_unexpected_crash_is_refunded_too(monkeypatch):
    def crash(text, lang="en", deadline=None):
        raise RuntimeError("bug")

    monkeypatch.setattr(main, "analyze_contract", crash)
    c = TestClient(main.app, headers=CSRF, raise_server_exceptions=False)
    assert analyze(c).status_code == 500
    assert c.get("/api/account").json()["used"] == 0


def test_busy_queue_is_not_counted(client, ok_analysis, monkeypatch):
    monkeypatch.setattr(main, "analysis_queue", AnalysisQueue(1, 0.05))
    with main.analysis_queue.slot():  # occupy the only slot
        assert analyze(client).status_code == 503
    assert client.get("/api/account").json()["used"] == 0
    assert analyze(client).status_code == 200


# --- calendar month (UTC) -----------------------------------------------------

def test_quota_resets_on_month_rollover(client, ok_analysis, monkeypatch):
    set_clock(monkeypatch, 2026, 11, 30)
    for _ in range(3):
        assert analyze(client).status_code == 200
    assert analyze(client).status_code == 402
    set_clock(monkeypatch, 2026, 12, 1)
    r = analyze(client)
    assert r.status_code == 200 and r.json()["usage"]["period"] == "2026-12"
    set_clock(monkeypatch, 2027, 1, 1)
    assert client.get("/api/account").json() | {"signed_in": None} == {
        "signed_in": None, "plan": "free", "used": 0, "limit": 3, "period": "2027-01", "plans_enabled": True,
        "demo_checkout": True, "features": {"summary": False, "pdf_report": False},
    }


def test_refund_goes_back_to_the_month_it_was_taken_from(monkeypatch):
    set_clock(monkeypatch, 2026, 11, 30)
    who = plans.guest("1.1.1.1")
    reservation = plans.reserve(who)
    set_clock(monkeypatch, 2026, 12, 1)
    plans.refund(reservation)
    assert plans.used(who.key, "2026-11") == 0
    assert plans.used(who.key, "2026-12") == 0


# --- races --------------------------------------------------------------------

def test_concurrent_reservations_never_exceed_the_limit():
    who = plans.user(42, "x@example.com", "basic")
    results = []
    barrier = threading.Barrier(30)

    def worker():
        barrier.wait()
        try:
            plans.reserve(who)
            results.append("ok")
        except plans.QuotaExceeded:
            results.append("quota")

    threads = [threading.Thread(target=worker) for _ in range(30)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert results.count("ok") == 15 and results.count("quota") == 15
    assert plans.used(who.key) == 15


def test_concurrent_requests_through_the_api_never_exceed_the_limit(client, ok_analysis):
    statuses = []
    barrier = threading.Barrier(6)

    def worker():
        barrier.wait()
        statuses.append(analyze(client).status_code)

    threads = [threading.Thread(target=worker) for _ in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(statuses) == [200] * 3 + [402] * 3
    assert client.get("/api/account").json()["used"] == 3


# --- what is not counted ------------------------------------------------------

def test_compare_does_not_use_the_analysis_quota(client, ok_analysis):
    for _ in range(3):
        r = client.post("/api/compare", json={"v1": "1. PAYMENT. 30 days.", "v2": "1. PAYMENT. 90 days."})
        assert r.status_code == 200
    v1 = CONTRACT.encode()
    v2 = CONTRACT.replace("90", "120").encode()
    files = {"v1": ("a.txt", v1, "text/plain"), "v2": ("b.txt", v2, "text/plain")}
    assert client.post("/api/compare/files", files=files).status_code == 200
    assert client.get("/api/account").json()["used"] == 0
    assert analyze(client).status_code == 200


def test_bundled_example_does_not_use_the_quota(client, ok_analysis):
    sample = client.get("/api/sample").json()["text"].replace(chr(10), chr(13) + chr(10))  # CRLF, as a browser sends it
    for _ in range(3):
        r = client.post("/api/analyze", data={"text": sample})
        assert r.status_code == 200 and r.json()["usage"]["used"] == 0
    for _ in range(3):
        assert analyze(client).status_code == 200
    assert analyze(client).status_code == 402
    edited = sample.replace("Contractor", "Supplier", 1)
    assert edited != sample
    assert client.post("/api/analyze", data={"text": edited}).status_code == 402


def test_plans_disabled_means_no_quota(client, ok_analysis, monkeypatch):
    monkeypatch.setenv("PLANS_ENABLED", "0")
    for _ in range(5):
        r = analyze(client)
        assert r.status_code == 200
        assert r.json()["usage"]["limit"] is None
    state = client.get("/api/account").json()
    assert state["plans_enabled"] is False and state["used"] == 0 and state["limit"] is None


def test_402_exposes_quota_header_to_cors_clients(client):
    r = client.options(
        "/api/analyze",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"},
    )
    assert r.status_code == 200
    r = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert "x-quota-exceeded" in r.headers["access-control-expose-headers"].lower()


# --- plan features: summary (US6) and PDF report (US7) are Business-only ---------

LOCKED = {"summary": False, "pdf_report": False}
UNLOCKED = {"summary": True, "pdf_report": True}


def test_guest_gets_no_summary(client, ok_analysis):
    body = analyze(client).json()
    assert body["summary"] is None
    assert body["features"] == LOCKED
    assert body["flags"]  # the risk analysis itself is still delivered
    assert "Services" not in str(body)  # the generated summary never leaves the server


@pytest.mark.parametrize("plan", ["free", "basic"])
def test_free_and_basic_get_no_summary(ok_analysis, plan):
    c = signed_in_client(plan)
    body = analyze(c).json()
    assert body["summary"] is None and body["features"] == LOCKED
    assert c.get("/api/account").json()["features"] == LOCKED


def test_business_gets_summary_and_pdf(ok_analysis):
    c = signed_in_client("business")
    body = analyze(c).json()
    assert body["features"] == UNLOCKED
    assert body["summary"] == SUMMARY.model_dump()
    assert c.get("/api/account").json()["features"] == UNLOCKED


def test_upgrade_unlocks_summary_on_the_next_analysis(ok_analysis):
    c = signed_in_client("free")
    assert analyze(c).json()["summary"] is None
    c.post("/api/account/plan", json={"plan": "business"})
    assert analyze(c).json()["summary"] == SUMMARY.model_dump()


def test_bundled_example_follows_the_callers_plan(client, ok_analysis):
    sample = client.get("/api/sample").json()["text"]
    body = client.post("/api/analyze", data={"text": sample}).json()
    assert body["summary"] is None and body["features"] == LOCKED
    c = signed_in_client("business")
    assert c.post("/api/analyze", data={"text": sample}).json()["summary"] == SUMMARY.model_dump()


def test_plans_disabled_allows_every_feature(client, ok_analysis, monkeypatch):
    monkeypatch.setenv("PLANS_ENABLED", "0")
    body = analyze(client).json()
    assert body["features"] == UNLOCKED and body["summary"] == SUMMARY.model_dump()
    assert client.get("/api/account").json()["features"] == UNLOCKED


def test_plans_endpoint_exposes_feature_map(client):
    features = {p["id"]: p["features"] for p in client.get("/api/plans").json()["plans"]}
    assert features == {"free": LOCKED, "basic": LOCKED, "business": UNLOCKED}
