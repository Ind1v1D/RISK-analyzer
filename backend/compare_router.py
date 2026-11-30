"""API routes for comparing two versions of a contract.

Same protections as /api/analyze: per-client rate limit, the shared
concurrency queue (the comparison is CPU-bound), size limits and translated
errors. Both endpoints are plain `def`, so FastAPI runs them in worker threads
and the event loop stays free.
"""

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from pydantic import BaseModel

from contract_compare import MAX_CLAUSES, TooManyClauses, compare_contracts
from extraction import ExtractionError, extract_text
from limits import (
    MAX_CHARS,
    MAX_FILE_BYTES,
    Busy,
    RateLimitExceeded,
    analysis_queue,
    client_id,
    rate_limiter,
)
from messages import msg, normalize_lang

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


def _run_compare(v1: str, v2: str, lang: str):
    """The CPU-bound part, behind the shared concurrency queue."""
    try:
        with analysis_queue:
            return compare_contracts(v1, v2)
    except Busy as exc:
        raise HTTPException(
            503, msg("server_busy", lang), headers={"Retry-After": "30"}
        ) from exc
    except TooManyClauses as exc:
        raise HTTPException(413, msg("compare_too_many_clauses", lang, limit=MAX_CLAUSES)) from exc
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


def _read_version(file: UploadFile, lang: str) -> str:
    filename = file.filename or ""
    content = file.file.read(MAX_FILE_BYTES + 1)  # at most one byte over the limit
    if len(content) > MAX_FILE_BYTES:
        raise HTTPException(413, msg("compare_file_too_large", lang, name=filename, mb=MAX_FILE_BYTES // (1024 * 1024)))
    try:
        extracted = extract_text(filename, content)
    except ExtractionError as exc:
        raise HTTPException(400, msg(exc.key, lang, **exc.params)) from exc
    if len(extracted) > MAX_CHARS:
        raise HTTPException(413, msg("compare_file_too_long", lang, name=filename, limit=MAX_CHARS))
    return extracted


@router.post("/api/compare/files")
def compare_files(
    request: Request,
    v1: UploadFile = File(...),
    v2: UploadFile = File(...),
    lang: str = "en",
):
    """Compare two uploaded files. Both uploads are read and discarded in memory."""
    lang = normalize_lang(lang)
    _check_extension(v1, lang)
    _check_extension(v2, lang)
    _check_rate_limit(request, lang)  # before parsing, which is the expensive part
    first, second = _read_version(v1, lang), _read_version(v2, lang)
    _validate(first, second, lang)
    return _run_compare(first, second, lang)
