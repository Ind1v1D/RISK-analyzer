"""S4-03: OCR of scanned PDFs. Gemini is always mocked."""

from io import BytesIO
import logging
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from google.genai import errors as genai_errors
from pypdf import PdfWriter

import compare_router
import main
import ocr
from analysis import AnalysisError
from extraction import ExtractionError, ScannedPdf, extract_text
from limits import AnalysisQueue, RateLimiter
from messages import msg
from prompts import ClauseFlag, ContractSummary

OCR_TEXT = "1. Payment. The client shall pay every invoice within thirty days of receipt."
SUMMARY = ContractSummary(contract_type="T", parties=["A"], overview="O", key_terms=["k"])
FLAGS = [ClauseFlag(clause_text="pay every invoice", risk_level="Low", explanation="ok")]
TXT = b"1. PAYMENT. The client must pay the approved invoice within 30 days after receiving the deliverable."


def blank_pdf(pages: int = 1) -> bytes:
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=200, height=200)  # no text layer: like a scan
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


def text_pdf() -> bytes:
    """A real text-layer PDF (hand-built, one page)."""
    body = "BT /F1 12 Tf 20 150 Td (" + "This agreement covers services and payment terms in full. " * 2 + ") Tj ET"
    objs = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 2000 200] /Contents 4 0 R "
        "/Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(body)} >>\nstream\n{body}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out, offsets = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n".encode()
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return out


@pytest.fixture(autouse=True)
def limits(monkeypatch):
    monkeypatch.setattr(main, "rate_limiter", RateLimiter(100, 1000))
    monkeypatch.setattr(main, "analysis_queue", AnalysisQueue(2, 0.1))
    monkeypatch.setattr(compare_router, "rate_limiter", RateLimiter(100, 1000))
    monkeypatch.setattr(compare_router, "analysis_queue", AnalysisQueue(2, 0.1))
    monkeypatch.delenv("OCR_ENABLED", raising=False)
    monkeypatch.delenv("OCR_MAX_PAGES", raising=False)


@pytest.fixture
def client():
    return TestClient(main.app)


@pytest.fixture
def mocks(monkeypatch):
    """Mock OCR and analysis; records the call order."""
    calls = []

    def fake_ocr(content, lang="en", pages=None, deadline=None):
        calls.append(("ocr", lang))
        return OCR_TEXT

    def fake_analyze(text, lang="en", deadline=None):
        calls.append(("analyze", text))
        return SUMMARY, FLAGS

    monkeypatch.setattr(main, "ocr_pdf", fake_ocr)
    monkeypatch.setattr(compare_router, "ocr_pdf", fake_ocr)
    monkeypatch.setattr(main, "analyze_contract", fake_analyze)
    return calls


def upload(client, content, lang="en", name="scan.pdf"):
    return client.post("/api/analyze", files={"file": (name, content, "application/pdf")}, data={"lang": lang})


# --- extraction ---------------------------------------------------------------

def test_image_only_pdf_raises_scanned_pdf_with_page_count():
    with pytest.raises(ScannedPdf) as err:
        extract_text("scan.pdf", blank_pdf(3))
    assert err.value.key == "no_text" and err.value.pages == 3
    assert isinstance(err.value, ExtractionError)


def test_text_pdf_is_extracted_without_ocr():
    assert "agreement covers services" in extract_text("a.pdf", text_pdf())


# --- /api/analyze -------------------------------------------------------------

def test_scanned_pdf_is_ocrd_then_analyzed(client, mocks):
    r = upload(client, blank_pdf())
    assert r.status_code == 200
    body = r.json()
    assert body["ocr"] is True and body["full_text"] == OCR_TEXT
    assert [c[0] for c in mocks] == ["ocr", "analyze"] and mocks[1][1] == OCR_TEXT


def test_text_pdf_does_not_call_ocr(client, mocks):
    r = upload(client, text_pdf())
    assert r.status_code == 200 and r.json()["ocr"] is False
    assert [c[0] for c in mocks] == ["analyze"]


def test_ocr_and_analysis_share_one_queue_slot(client, mocks, monkeypatch):
    entered = []

    class CountingQueue(AnalysisQueue):
        def slot(self, timeout=None):
            entered.append(1)
            return super().slot(timeout)

    monkeypatch.setattr(main, "analysis_queue", CountingQueue(1, 0.1))
    assert upload(client, blank_pdf()).status_code == 200
    assert len(entered) == 1


def test_ocr_with_too_little_text_returns_no_text(client, mocks, monkeypatch):
    monkeypatch.setattr(main, "ocr_pdf", lambda *a, **k: "")
    r = upload(client, blank_pdf(), lang="ru")
    assert r.status_code == 400 and r.json()["detail"] == msg("no_text", "ru")
    assert not any(c[0] == "analyze" for c in mocks)


@pytest.mark.parametrize("lang", ["en", "ru", "kk"])
def test_too_many_pages_is_translated(client, mocks, monkeypatch, lang):
    monkeypatch.setenv("OCR_MAX_PAGES", "2")
    monkeypatch.setattr(main, "ocr_pdf", lambda *a, **k: pytest.fail("OCR must not run"))
    r = upload(client, blank_pdf(3), lang=lang)
    assert r.status_code == 400
    assert r.json()["detail"] == msg("scan_too_many_pages", lang, pages=3, max=2)


def test_ocr_disabled_keeps_old_no_text_error(client, mocks, monkeypatch):
    monkeypatch.setenv("OCR_ENABLED", "0")
    r = upload(client, blank_pdf())
    assert r.status_code == 400 and r.json()["detail"] == msg("no_text", "en")
    assert mocks == []


def test_ocr_quota_error_returns_429_with_retry_after(client, mocks, monkeypatch):
    def boom(*a, **k):
        raise AnalysisError("quota", status=429, retry_after=60)

    monkeypatch.setattr(main, "ocr_pdf", boom)
    r = upload(client, blank_pdf())
    assert r.status_code == 429 and r.headers["Retry-After"] == "60"


# --- /api/compare/files -------------------------------------------------------

def test_compare_files_with_one_scanned_file(client, mocks):
    r = client.post("/api/compare/files", files={
        "v1": ("old.txt", TXT, "text/plain"),
        "v2": ("new.pdf", blank_pdf(), "application/pdf"),
    })
    assert r.status_code == 200
    assert r.json()["ocr"] is True
    assert mocks == [("ocr", "en")]  # only the scanned file is OCR'd


def test_compare_files_without_scans_reports_no_ocr(client, mocks):
    r = client.post("/api/compare/files", files={
        "v1": ("a.txt", TXT, "text/plain"), "v2": ("b.txt", TXT, "text/plain"),
    })
    assert r.status_code == 200 and r.json()["ocr"] is False and mocks == []


def test_compare_ocr_quota_returns_429(client, monkeypatch):
    def boom(*a, **k):
        raise AnalysisError("quota", status=429, retry_after=60)

    monkeypatch.setattr(compare_router, "ocr_pdf", boom)
    r = client.post("/api/compare/files", files={
        "v1": ("a.txt", TXT, "text/plain"), "v2": ("b.pdf", blank_pdf(), "application/pdf"),
    })
    assert r.status_code == 429 and r.headers["Retry-After"] == "60"


# --- ocr_pdf itself (fake Gemini client) --------------------------------------

class FakeModels:
    def __init__(self, result):
        self.result, self.calls = result, []

    def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        if isinstance(self.result, Exception):
            raise self.result
        if isinstance(self.result, SimpleNamespace):
            return self.result
        return SimpleNamespace(text=self.result)

    def list(self, **kw):
        return []


def resp(text="some text", finish=None, block=None):
    cands = [SimpleNamespace(finish_reason=finish)] if finish is not None else []
    return SimpleNamespace(
        text=text, candidates=cands, prompt_feedback=SimpleNamespace(block_reason=block)
    )


def fake_client(monkeypatch, result):
    models = FakeModels(result)
    monkeypatch.setattr(ocr, "make_client", lambda lang="en": SimpleNamespace(models=models))
    return models


def test_ocr_pdf_sends_pdf_inline_with_temperature_zero(monkeypatch):
    models = fake_client(monkeypatch, "  hello text  ")
    pdf = blank_pdf()
    assert ocr.ocr_pdf(pdf, "en") == "hello text"
    call = models.calls[0]
    part, prompt = call["contents"]
    assert part.inline_data.mime_type == "application/pdf" and part.inline_data.data == pdf
    assert "verbatim" in prompt
    assert call["config"].temperature == 0


def test_ocr_pdf_caps_output(monkeypatch):
    fake_client(monkeypatch, "x" * (ocr.MAX_CHARS + 50))
    assert len(ocr.ocr_pdf(blank_pdf())) == ocr.MAX_CHARS


def test_ocr_pdf_none_text_is_empty(monkeypatch):
    fake_client(monkeypatch, None)
    assert ocr.ocr_pdf(blank_pdf()) == ""


def test_ocr_pdf_quota_maps_to_429(monkeypatch):
    fake_client(monkeypatch, genai_errors.APIError(429, {"error": {"status": "RESOURCE_EXHAUSTED", "message": "q"}}))
    with pytest.raises(AnalysisError) as err:
        ocr.ocr_pdf(blank_pdf(), "ru")
    assert err.value.status == 429 and err.value.retry_after and str(err.value) == msg("ai_quota", "ru")


def test_ocr_pdf_other_error_maps_to_502(monkeypatch):
    fake_client(monkeypatch, ValueError("bad"))
    with pytest.raises(AnalysisError) as err:
        ocr.ocr_pdf(blank_pdf())
    assert err.value.status == 502


def test_ocr_pdf_missing_key_is_the_analyze_error(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY")
    with pytest.raises(AnalysisError) as err:
        ocr.ocr_pdf(blank_pdf())
    assert err.value.status == 503 and str(err.value) == msg("missing_api_key", "en")


@pytest.mark.parametrize("reason", ["RECITATION", "SAFETY", "BLOCKLIST", "OTHER"])
def test_ocr_blocked_finish_reason_maps_to_502(monkeypatch, reason):
    fake_client(monkeypatch, resp("", finish=SimpleNamespace(name=reason)))
    with pytest.raises(AnalysisError) as err:
        ocr.ocr_pdf(blank_pdf(), "ru")
    assert err.value.status == 502 and str(err.value) == msg("ai_failed", "ru")


def test_ocr_blocked_prompt_maps_to_502(monkeypatch):
    fake_client(monkeypatch, resp("", block=SimpleNamespace(name="SAFETY")))
    with pytest.raises(AnalysisError) as err:
        ocr.ocr_pdf(blank_pdf())
    assert err.value.status == 502


def test_ocr_stop_reason_is_fine_and_logged(monkeypatch, caplog):
    fake_client(monkeypatch, resp("fine", finish="STOP"))
    with caplog.at_level(logging.INFO, logger="clausecheck.ocr"):
        assert ocr.ocr_pdf(blank_pdf()) == "fine"
    assert "STOP" in caplog.text


def test_ocr_max_tokens_keeps_partial_text_with_warning(monkeypatch, caplog):
    fake_client(monkeypatch, resp("partial", finish=SimpleNamespace(name="MAX_TOKENS")))
    with caplog.at_level(logging.WARNING, logger="clausecheck.ocr"):
        assert ocr.ocr_pdf(blank_pdf()) == "partial"
    assert "token limit" in caplog.text


def test_ocr_truncation_is_logged(monkeypatch, caplog):
    fake_client(monkeypatch, resp("x" * (ocr.MAX_CHARS + 5), finish="STOP"))
    with caplog.at_level(logging.WARNING, logger="clausecheck.ocr"):
        assert len(ocr.ocr_pdf(blank_pdf())) == ocr.MAX_CHARS
    assert "truncated" in caplog.text


def test_ocr_deadline_is_capped_by_request_deadline(monkeypatch):
    models = fake_client(monkeypatch, resp("ok", finish="STOP"))
    monkeypatch.setattr(ocr.time, "monotonic", lambda: 1000.0)
    ocr.ocr_pdf(blank_pdf(), deadline=1000.0 + 20)
    timeout_ms = models.calls[0]["config"].http_options.timeout
    assert timeout_ms <= 20_000


# --- shared request deadline --------------------------------------------------

class Clock:
    def __init__(self):
        self.now = 1000.0

    def monotonic(self):
        return self.now


def test_one_deadline_is_passed_to_ocr_and_analysis(client, monkeypatch):
    clock = Clock()
    monkeypatch.setattr(main, "time", clock)
    seen = {}

    def fake_ocr(content, lang="en", pages=None, deadline=None):
        seen["ocr"] = deadline
        clock.now += 30
        return OCR_TEXT

    def fake_analyze(text, lang="en", deadline=None):
        seen["analyze"] = deadline
        return SUMMARY, FLAGS

    monkeypatch.setattr(main, "ocr_pdf", fake_ocr)
    monkeypatch.setattr(main, "analyze_contract", fake_analyze)
    assert upload(client, blank_pdf()).status_code == 200
    request_deadline = 1000.0 + main.REQUEST_BUDGET_SECONDS
    assert seen["ocr"] == seen["analyze"] == request_deadline
    assert main.REQUEST_BUDGET_SECONDS < 150


def test_analysis_is_not_started_when_budget_is_used_up(client, monkeypatch):
    clock = Clock()
    monkeypatch.setattr(main, "time", clock)

    def slow_ocr(content, lang="en", pages=None, deadline=None):
        clock.now += main.REQUEST_BUDGET_SECONDS - 2  # leaves 2 s: not enough
        return OCR_TEXT

    monkeypatch.setattr(main, "ocr_pdf", slow_ocr)
    monkeypatch.setattr(main, "analyze_contract", lambda *a, **k: pytest.fail("must not start"))
    r = upload(client, blank_pdf(), lang="ru")
    assert r.status_code == 502 and r.json()["detail"] == msg("ai_failed", "ru")


def test_analyze_contract_deadline_is_min_of_own_and_request(monkeypatch):
    import analysis

    seen = []
    monkeypatch.setattr(analysis, "make_client", lambda lang="en": object())
    monkeypatch.setattr(analysis, "_generate", lambda c, m, t, l, d, n=None: seen.append(d) or (None, TimeoutError("timed out")))
    monkeypatch.setattr(analysis.time, "monotonic", lambda: 1000.0)
    with pytest.raises(AnalysisError):
        analysis.analyze_contract("text", "en", deadline=1000.0 + 15)
    # every model gets only a share of the time; none exceeds the request deadline
    assert seen and max(seen) <= 1015.0


def test_compare_files_shares_one_deadline_with_ocr(client, monkeypatch):
    clock = Clock()
    monkeypatch.setattr(compare_router, "time", clock)
    seen = []

    def fake_ocr(content, lang="en", pages=None, deadline=None):
        seen.append(deadline)
        return OCR_TEXT

    monkeypatch.setattr(compare_router, "ocr_pdf", fake_ocr)
    r = client.post("/api/compare/files", files={
        "v1": ("a.txt", TXT, "text/plain"), "v2": ("b.pdf", blank_pdf(), "application/pdf"),
    })
    assert r.status_code == 200
    assert seen == [1000.0 + compare_router.REQUEST_BUDGET_SECONDS]


# --- S4-06: OCR shares the fallback chain ---------------------------------------

class ChainModels(FakeModels):
    def __init__(self, script):
        super().__init__(None)
        self.script = script

    def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        outcome = self.script.get(kwargs["model"], SimpleNamespace(text="scanned text"))
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def test_ocr_uses_the_fallback_chain_and_skips_404_models(monkeypatch):
    import analysis

    models = ChainModels({
        analysis.MODEL: genai_errors.APIError(504, {"error": {"status": "DEADLINE_EXCEEDED", "message": "slow"}}),
        "gemini-3.1-flash-lite": genai_errors.APIError(404, {"error": {"status": "NOT_FOUND", "message": "gone"}}),
    })
    monkeypatch.setattr(ocr, "make_client", lambda lang="en": SimpleNamespace(models=models))
    assert ocr.ocr_pdf(blank_pdf()) == "scanned text"
    used = [c["model"] for c in models.calls]
    assert used[0] == analysis.MODEL and used[-1] == "gemini-3-flash-preview"
    assert analysis._is_dead("gemini-3.1-flash-lite")
    # OCR requests still carry the PDF part and the OCR prompt
    assert models.calls[-1]["contents"][1] == ocr.OCR_PROMPT


def test_ocr_pdf_rejected_key_maps_to_503_without_fallback(monkeypatch):
    from google.genai import errors as genai_errors

    exc = genai_errors.APIError(401, {"error": {
        "code": 401, "status": "UNAUTHENTICATED", "message": "API key not valid",
        "details": [{"reason": "ACCESS_TOKEN_TYPE_UNSUPPORTED"}],
    }})
    models = fake_client(monkeypatch, exc)
    with pytest.raises(AnalysisError) as err:
        ocr.ocr_pdf(blank_pdf(), "ru")
    assert err.value.status == 503 and str(err.value) == msg("invalid_api_key", "ru")
    assert len(models.calls) == 1


def test_ocr_pdf_400_api_key_invalid_maps_to_503(monkeypatch):
    exc = genai_errors.APIError(400, {"error": {
        "code": 400, "status": "INVALID_ARGUMENT",
        "message": "API key not valid. Please pass a valid API key.",
        "details": [{"reason": "API_KEY_INVALID"}],
    }})
    models = fake_client(monkeypatch, exc)
    with pytest.raises(AnalysisError) as err:
        ocr.ocr_pdf(blank_pdf(), "en")
    assert err.value.status == 503 and err.value.reason == "invalid_api_key"
    assert len(models.calls) == 1
