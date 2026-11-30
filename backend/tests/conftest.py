import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture(autouse=True)
def _no_real_gemini(monkeypatch):
    """Safety net: tests must never reach the real API or sleep on retries."""
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    import analysis

    monkeypatch.setattr(analysis.time, "sleep", lambda s: None)
    monkeypatch.delenv("GEMINI_FALLBACK_MODELS", raising=False)
    monkeypatch.setattr(analysis, "_DEAD_MODELS", {})  # per-test isolation
    monkeypatch.setattr(analysis, "_DISCOVERY_CACHE", None)


@pytest.fixture(autouse=True)
def _fresh_database(monkeypatch, tmp_path):
    """Every test gets its own SQLite file, plan quotas OFF and a fresh auth limiter.

    Quotas are switched off by default so the older analyze/compare/OCR tests
    keep testing what they were written for; tests/test_accounts.py and
    tests/test_plans.py turn PLANS_ENABLED on explicitly.
    """
    import account_router
    import db
    from limits import RateLimiter

    monkeypatch.setenv("PLANS_ENABLED", "0")
    monkeypatch.delenv("DEMO_ACCOUNTS", raising=False)
    monkeypatch.delenv("DEMO_PASSWORD", raising=False)
    monkeypatch.delenv("DEMO_CHECKOUT", raising=False)  # off unless a test enables it
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "test.db"))
    monkeypatch.setattr(account_router, "auth_limiter", RateLimiter(1000, 100000))
    db.configure()
    yield
    db.close()
