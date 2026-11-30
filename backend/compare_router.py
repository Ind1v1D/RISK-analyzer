"""API routes for comparing two versions of a contract.

Same protections as /api/analyze: per-client rate limit, the shared
concurrency queue (the comparison is CPU-bound), size limits and translated
errors. The comparison itself makes no AI call; the only exception is OCR of
scanned PDFs (Gemini), which runs inside the same queue slot. Both endpoints are plain `def`, so FastAPI runs them in worker threads
and the event loop stays free.
"""

import time

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from pydantic import BaseModel

from analysis import AnalysisError
from contract_compare import MAX_CLAUSES, TooManyClauses, compare_contracts
from extraction import ExtractionError, ScannedPdf, extract_text, finish_text
from limits import (
    MAX_CHARS,
    MAX_FILE_BYTES,
    REQUEST_BUDGET_SECONDS,
    Busy,
    RateLimitExceeded,
    analysis_queue,
    client_id,
    rate_limiter,
)
from messages import msg, normalize_lang
from ocr import check_page_limit, ocr_enabled, ocr_pdf

router = APIRouter()
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}


class CompareRequest(BaseModel):
    v1: str
    v2: str


def _check_rate_limit(request: Request, lang: str) -> None:
    """Same per-client limiter as /api/analyze."""
    try:
        rate_limiter.check(client_id(request))
    except RateLimitExceeded as exc:
        raise HTTPException(
            429,
            msg("rate_limited", lang),
            headers={"Retry-After": str(exc.retry_after)},
        ) from exc


def _validate(v1: str, v2: str, lang: str) -> None:
    if not v1.strip() or not v2.strip():
        raise HTTPException(422, msg("compare_both_required", lang))
    if len(v1) > MAX_CHARS or len(v2) > MAX_CHARS:
        raise HTTPException(413, msg("compare_too_long", lang, limit=MAX_CHARS))


def _run_compare(v1: str, v2: str, lang: str, prepare=None, deadline: float | None = None):
    """The CPU-bound part, behind the shared concurrency queue.

    `prepare(deadline)` (optional) runs inside the slot first and returns the
    final (v1, v2); used to OCR scanned files with a single queue acquisition.
    `deadline` is the request's shared time.monotonic deadline.
    """
    wait = None if deadline is None else deadline - time.monotonic()
    try:
        with analysis_queue.slot(wait):
            if prepare:
                v1, v2 = prepare(deadline)
            return compare_contracts(v1, v2)
    except Busy as exc:
        raise HTTPException(
            503, msg("server_busy", lang), headers={"Retry-After": "30"}
        ) from exc
    except TooManyClauses as exc:
        raise HTTPException(413, msg("compare_too_many_clauses", lang, limit=MAX_CLAUSES)) from exc
    except AnalysisError as exc:  # OCR (Gemini) failed
        headers = {"Retry-After": str(exc.retry_after)} if exc.retry_after else None
        raise HTTPException(exc.status, str(exc), headers=headers) from exc
    except ExtractionError as exc:  # OCR found too little text
        raise HTTPException(400, msg(exc.key, lang, **exc.params)) from exc
    except ValueError as exc:
        raise HTTPException(422, msg("compare_both_required", lang)) from exc


@router.post("/api/compare")
def compare_text(body: CompareRequest, request: Request, lang: str = "en"):
    """Compare two pasted contract versions."""
    lang = normalize_lang(lang)
    _validate(body.v1, body.v2, lang)  # like pasted text in /api/analyze: count only valid requests
    _check_rate_limit(request, lang)
    return _run_compare(body.v1, body.v2, lang)


def _check_extension(file: UploadFile, lang: str) -> None:
    filename = file.filename or ""
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(415, msg("compare_bad_type", lang, name=filename or "File"))


class _Version:
    """One uploaded version: extracted text, or a scanned PDF still to be OCR'd."""

    def __init__(self, name: str, text: str = "", scan: ScannedPdf | None = None, content: bytes = b""):
        self.name, self.text, self.scan, self.content = name, text, scan, content


def _read_version(file: UploadFile, lang: str) -> _Version:
    filename = file.filename or ""
    content = file.file.read(MAX_FILE_BYTES + 1)  # at most one byte over the limit
    if len(content) > MAX_FILE_BYTES:
        raise HTTPException(413, msg("compare_file_too_large", lang, name=filename, mb=MAX_FILE_BYTES // (1024 * 1024)))
    try:
        try:
            extracted = extract_text(filename, content)
        except ScannedPdf as exc:
            if not ocr_enabled():
                raise
            check_page_limit(exc.pages)  # fail fast, before taking a queue slot
            return _Version(filename, scan=exc, content=content)
    except ExtractionError as exc:
        raise HTTPException(400, msg(exc.key, lang, **exc.params)) from exc
    return _Version(filename, text=extracted)


def _check_length(version: _Version, lang: str) -> None:
    if len(version.text) > MAX_CHARS:
        raise HTTPException(413, msg("compare_file_too_long", lang, name=version.name, limit=MAX_CHARS))


@router.post("/api/compare/files")
def compare_files(
    request: Request,
    v1: UploadFile = File(...),
    v2: UploadFile = File(...),
    lang: str = "en",
):
    """Compare two uploaded files. Both uploads are read and discarded in memory."""
    lang = normalize_lang(lang)
    deadline = time.monotonic() + REQUEST_BUDGET_SECONDS  # shared by queue wait and OCR
    _check_extension(v1, lang)
    _check_extension(v2, lang)
    _check_rate_limit(request, lang)  # before parsing, which is the expensive part
    versions = [_read_version(v1, lang), _read_version(v2, lang)]
    for version in versions:
        _check_length(version, lang)
    scanned = [v for v in versions if v.scan]
    if not scanned:
        _validate(versions[0].text, versions[1].text, lang)
        return {**_run_compare(versions[0].text, versions[1].text, lang), "ocr": False}

    def prepare(deadline: float | None) -> tuple[str, str]:
        # Inside the queue slot: OCR each scanned file (OCR output is capped at MAX_CHARS).
        for version in scanned:
            version.text = finish_text(ocr_pdf(version.content, lang, pages=version.scan.pages, deadline=deadline))
            version.content = b""  # drop the PDF as soon as it is read
        return versions[0].text, versions[1].text

    return {**_run_compare("", "", lang, prepare, deadline), "ocr": True}
