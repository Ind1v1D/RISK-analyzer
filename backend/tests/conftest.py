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
