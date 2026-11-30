"""API routes for comparing two versions of a contract."""

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from pydantic import BaseModel

from contract_compare import compare_contracts
from extraction import ExtractionError, extract_text
from limits import RateLimitExceeded, client_id, rate_limiter
from messages import msg, normalize_lang

router = APIRouter()
MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_CHARS = 200_000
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


def _validate(v1: str, v2: str) -> None:
    if not v1.strip() or not v2.strip():
        raise HTTPException(422, "Both contract versions are required.")
    if len(v1) > MAX_CHARS or len(v2) > MAX_CHARS:
        raise HTTPException(413, "Each version must be under 200,000 characters.")


def _compare(v1: str, v2: str):
    _validate(v1, v2)
    try:
        return compare_contracts(v1, v2)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.post("/api/compare")
def compare_text(body: CompareRequest, request: Request, lang: str = "en"):
    """Compare two pasted contract versions."""
    _validate(body.v1, body.v2)  # like pasted text in /api/analyze: count only valid requests
    _check_rate_limit(request, normalize_lang(lang))
    return _compare(body.v1, body.v2)


def _check_extension(file: UploadFile) -> None:
    filename = file.filename or ""
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(415, f"{filename or 'File'}: only PDF, DOCX, TXT, and MD are accepted.")


async def _read_version(file: UploadFile, lang: str) -> str:
    filename = file.filename or ""
    content = await file.read(MAX_FILE_BYTES + 1)
    if len(content) > MAX_FILE_BYTES:
        raise HTTPException(413, f"{filename} is larger than 10 MB.")
    try:
        extracted = extract_text(filename, content)
    except ExtractionError as exc:
        raise HTTPException(400, msg(exc.key, lang, **exc.params)) from exc
    if len(extracted) > MAX_CHARS:
        raise HTTPException(413, f"{filename} is over 200,000 characters.")
    return extracted


@router.post("/api/compare/files")
async def compare_files(
    request: Request,
    v1: UploadFile = File(...),
    v2: UploadFile = File(...),
    lang: str = "en",
):
    """Compare two uploaded files. Both uploads are read and discarded in memory."""
    lang = normalize_lang(lang)
    _check_extension(v1)
    _check_extension(v2)
    _check_rate_limit(request, lang)  # before parsing, which is the expensive part
    first, second = await _read_version(v1, lang), await _read_version(v2, lang)
    return _compare(first, second)
