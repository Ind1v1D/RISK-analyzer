"""OCR for scanned (image-only) PDFs, done by Gemini (card S4-03).

The PDF bytes are sent inline to Gemini, which transcribes the text. The file is
only ever held in memory: it is never written to disk or stored. Transient
errors are retried and the fallback-model logic is shared with analysis.py.

Opt out with OCR_ENABLED=0; the page limit is OCR_MAX_PAGES (default 20).
"""

import logging
import os
import time
from io import BytesIO

from google.genai import types

from analysis import (
    GEMINI_TIMEOUT_SECONDS,
    MAX_ATTEMPTS,
    MIN_ATTEMPT_SECONDS,
    MODEL,
    QUOTA_RETRY_AFTER,
    TEMPERATURE,
    AnalysisError,
    _is_fallback_worthy,
    _is_quota,
    _is_transient,
    _pick_fallback_model,
    make_client,
)
from extraction import ExtractionError
from limits import MAX_CHARS
from messages import msg

logger = logging.getLogger("clausecheck.ocr")

# Budget for all OCR attempts. Queue wait + OCR + analysis share one request,
# so this is deliberately shorter than ANALYSIS_DEADLINE_SECONDS.
OCR_DEADLINE_SECONDS = float(os.getenv("OCR_DEADLINE_SECONDS", "45"))

OCR_PROMPT = (
    "Transcribe all text in this document verbatim, in reading order. Keep clause "
    "numbering and paragraph breaks. Output plain text only: no commentary, no "
    "markdown, no translation, and do not describe images. If the document has no "
    "readable text, output nothing (an empty response)."
)


def ocr_enabled() -> bool:
    return os.getenv("OCR_ENABLED", "1").strip().lower() not in ("0", "false", "no", "off", "")


def max_pages() -> int:
    try:
        return int(os.getenv("OCR_MAX_PAGES", "20"))
    except ValueError:
        return 20


def check_page_limit(pages: int) -> None:
    """Raise ExtractionError('scan_too_many_pages') when the PDF is too long for OCR."""
    limit = max_pages()
    if pages > limit:
        raise ExtractionError("scan_too_many_pages", pages=pages, max=limit)


def _page_count(content: bytes) -> int:
    from pypdf import PdfReader

    try:
        return len(PdfReader(BytesIO(content)).pages)
    except Exception as exc:
        raise ExtractionError("pdf_unreadable", error=exc.__class__.__name__) from exc


def ocr_pdf(
    content: bytes, lang: str = "en", pages: int | None = None, deadline: float | None = None
) -> str:
    """Return the text Gemini reads from a scanned PDF ("" if nothing readable).

    `pages` may be passed when the caller already knows it; `deadline` is the
    caller's overall request deadline (time.monotonic value). Raises
    ExtractionError (too many pages) or AnalysisError (503 no key, 429 quota,
    502 other failure) with texts in `lang`.
    """
    check_page_limit(_page_count(content) if pages is None else pages)

    client = make_client(lang)
    part = types.Part.from_bytes(data=content, mime_type="application/pdf")
    own = time.monotonic() + OCR_DEADLINE_SECONDS
    deadline = own if deadline is None else min(own, deadline)

    response, last_exc = _generate(client, MODEL, part, deadline)
    if response is None and last_exc is not None and _is_fallback_worthy(last_exc):
        fallback = _pick_fallback_model(client)
        if fallback:
            logger.warning("%s unavailable for OCR; retrying with fallback: %s", MODEL, fallback)
            response, last_exc = _generate(client, fallback, part, deadline)

    if response is None:
        logger.error("Gemini OCR failed: %s: %s", last_exc.__class__.__name__, last_exc)
        if last_exc is not None and _is_quota(last_exc):
            raise AnalysisError(
                msg("ai_quota", lang), status=429, retry_after=QUOTA_RETRY_AFTER
            ) from last_exc
        raise AnalysisError(msg("ai_failed", lang), status=502) from last_exc

    _check_finish_reason(response, lang)
    text = (getattr(response, "text", None) or "").strip()
    if len(text) > MAX_CHARS:
        logger.warning("OCR output truncated from %d to %d characters", len(text), MAX_CHARS)
        text = text[:MAX_CHARS]
    return text


def _check_finish_reason(response, lang: str) -> None:
    """Log why generation stopped; blocked outputs become a 502, not a fake "no text"."""
    candidates = getattr(response, "candidates", None) or []
    reason = getattr(candidates[0], "finish_reason", None) if candidates else None
    name = getattr(reason, "name", reason)
    name = str(name).rsplit(".", 1)[-1] if name is not None else None
    logger.info("OCR finish_reason: %s", name)
    if not candidates:
        block = getattr(getattr(response, "prompt_feedback", None), "block_reason", None)
        if block:
            logger.error("OCR prompt blocked: %s", getattr(block, "name", block))
            raise AnalysisError(msg("ai_failed", lang), status=502)
        return
    if name in (None, "STOP", "FINISH_REASON_UNSPECIFIED"):
        return
    if name == "MAX_TOKENS":
        logger.warning("OCR output hit the token limit; keeping the partial text")
        return
    logger.error("OCR stopped with finish_reason %s", name)
    raise AnalysisError(msg("ai_failed", lang), status=502)


def _generate(client, model: str, part, deadline: float):
    """One Gemini call per attempt (transient errors retried); (response | None, error | None)."""
    last_exc: Exception | None = None
    for attempt in range(MAX_ATTEMPTS):
        remaining = deadline - time.monotonic()
        if remaining < MIN_ATTEMPT_SECONDS:
            break
        call_timeout = min(GEMINI_TIMEOUT_SECONDS, remaining)
        try:
            response = client.models.generate_content(
                model=model,
                contents=[part, OCR_PROMPT],
                config=types.GenerateContentConfig(
                    temperature=TEMPERATURE,
                    http_options=types.HttpOptions(timeout=int(call_timeout * 1000)),
                ),
            )
            return response, None
        except Exception as exc:
            last_exc = exc
            if _is_quota(exc) or not _is_transient(exc):
                return None, exc
            if attempt < MAX_ATTEMPTS - 1:
                delay = 2 ** (attempt + 1)
                if deadline - time.monotonic() < delay + MIN_ATTEMPT_SECONDS:
                    break
                time.sleep(delay)
    return None, last_exc
