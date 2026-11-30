"""FastAPI app — HTTP entry point for the analysis pipeline.

POST /api/analyze  accepts an uploaded file (PDF/DOCX/TXT) or pasted text and
returns { full_text, summary, flags, ocr, usage, features } (summary is null
when the caller's plan doesn't include it). The upload is never stored: it
lives in memory for the duration of the request only. The only things persisted
(SQLite, S4-05) are accounts, sessions and the monthly analysis counters.
Scanned (image-only) PDFs are read by Gemini OCR first (ocr.py), inside the same
concurrency-queue slot as the analysis.
"""

import functools
import json
import logging
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import parse_qs

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

import accounts
import db
import plans
from account_router import current_principal, has_session_cookie, require_csrf
from account_router import router as account_router
from analysis import MIN_ATTEMPT_SECONDS, AnalysisError, analyze_contract
from extraction import ExtractionError, ScannedPdf, extract_text, finish_text, prepare_pasted_text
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
from compare_router import router as compare_router
from ocr import check_page_limit, ocr_enabled, ocr_pdf
from prompts import MAX_FLAGS

logger = logging.getLogger("clausecheck")

BODY_OVERHEAD_BYTES = 512 * 1024  # multipart framing + the other form fields

ROOT_DIR = Path(__file__).resolve().parent.parent
SAMPLE_PATH = ROOT_DIR / "samples" / "freelance-agreement.txt"
DIST_DIR = ROOT_DIR / "frontend" / "dist"  # built frontend; served if present

DEFAULT_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"
ALLOWED_ORIGINS = [
    o.strip() for o in os.getenv("ALLOWED_ORIGINS", DEFAULT_ORIGINS).split(",") if o.strip()
]

# Small JSON endpoints (S4-05): credentials / plan id only, so a tiny cap.
SMALL_JSON_PATHS = {"/api/auth/signup", "/api/auth/signin", "/api/auth/signout", "/api/account/plan"}
SMALL_JSON_LIMIT = 16 * 1024

# POST endpoints that get the early body-size check (before parsing, CSRF and rate limits).
GUARDED_PATHS = {"/api/analyze", "/api/compare", "/api/compare/files"} | SMALL_JSON_PATHS


class BodySizeLimitMiddleware:
    """Reject oversized upload POST bodies (analyze, compare/files) before they are buffered.

    Checks Content-Length up front, and also counts bytes of chunked/streamed
    bodies, answering 413 (translated, lang from the query string) as soon as
    the limit is passed.
    """

    def __init__(self, app):
        self.app = app

    @staticmethod
    def limit(path: str = "/api/analyze") -> int:
        if path in SMALL_JSON_PATHS:
            return SMALL_JSON_LIMIT
        if path == "/api/compare":  # JSON with two texts (worst case 4 bytes/char in UTF-8 or escapes)
            return 2 * MAX_CHARS * 4 + BODY_OVERHEAD_BYTES
        files = 2 if path == "/api/compare/files" else 1  # compare uploads two files
        return files * MAX_FILE_BYTES + BODY_OVERHEAD_BYTES

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST" or scope["path"] not in GUARDED_PATHS:
            return await self.app(scope, receive, send)

        limit = self.limit(scope["path"])
        headers = {k.lower(): v for k, v in scope["headers"]}
        try:
            declared = int(headers.get(b"content-length", b"0"))
        except ValueError:
            declared = 0
        if declared > limit:
            return await self._reject(scope, send)

        state = {"seen": 0, "rejected": False, "started": False}

        async def counting_receive():
            if state["rejected"]:
                return {"type": "http.disconnect"}
            message = await receive()
            if message["type"] == "http.request":
                state["seen"] += len(message.get("body", b""))
                if state["seen"] > limit and not state["started"]:
                    state["rejected"] = True
                    await self._reject(scope, send)
                    return {"type": "http.disconnect"}
            return message

        async def guarded_send(message):
            if state["rejected"]:
                return  # our 413 was already sent; drop whatever the app emits
            if message["type"] == "http.response.start":
                state["started"] = True
            await send(message)

        await self.app(scope, counting_receive, guarded_send)

    @staticmethod
    async def _reject(scope, send):
        query = parse_qs(scope.get("query_string", b"").decode("latin-1"))
        lang = normalize_lang((query.get("lang") or ["en"])[0])
        if scope["path"] == "/api/compare":
            text = msg("compare_too_long", lang, limit=MAX_CHARS)
        elif scope["path"] in SMALL_JSON_PATHS:
            text = msg("request_too_large", lang)
        else:
            text = msg("file_too_large", lang)
        body = json.dumps({"detail": text}).encode("utf-8")
        await send({
            "type": "http.response.start",
            "status": 413,
            "headers": [
                (b"content-type", b"application/json"),
                (b"content-length", str(len(body)).encode()),
                (b"connection", b"close"),
            ],
        })
        await send({"type": "http.response.body", "body": body})


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.configure()  # creates the data directory and the schema
    accounts.seed_demo_accounts()
    yield
    db.close()


app = FastAPI(title="Contract Risk Analysis Assistant", version="0.3.0", lifespan=lifespan)
app.include_router(compare_router)
app.include_router(account_router)

app.add_middleware(BodySizeLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Retry-After", "X-Quota-Exceeded"],
)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Malformed bodies (wrong JSON types, missing upload fields): keep 422, but answer
    with a translated string like every other error and never echo the input back."""
    lang = normalize_lang(request.query_params.get("lang"))
    return JSONResponse(status_code=422, content={"detail": msg("invalid_request", lang)})


# `async def` for the trivial endpoints: they run on the event loop and never
# wait for a free worker thread while analyses occupy the thread pool.
@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok"}


@app.get("/api/config")
async def config() -> dict:
    """Public limits, so the UI doesn't have to hard-code them."""
    return {
        "max_file_mb": MAX_FILE_BYTES // (1024 * 1024),
        "max_chars": MAX_CHARS,
        "max_flags": MAX_FLAGS,
    }


@app.get("/api/sample")
def sample(lang: str = "en") -> dict:
    """The demo contract, for the 'See Example Analysis' button."""
    if not SAMPLE_PATH.exists():
        raise HTTPException(404, msg("sample_missing", normalize_lang(lang)))
    return {"text": SAMPLE_PATH.read_text(encoding="utf-8")}


def _check_rate_limit(request: Request, lang: str) -> None:
    try:
        rate_limiter.check(client_id(request))
    except RateLimitExceeded as exc:
        raise HTTPException(
            429,
            msg("rate_limited", lang),
            headers={"Retry-After": str(exc.retry_after)},
        ) from exc


@functools.lru_cache(maxsize=1)
def _sample_fingerprint() -> str | None:
    try:
        return " ".join(SAMPLE_PATH.read_text(encoding="utf-8").split())
    except OSError:
        return None


def _is_sample(text: str) -> bool:
    """The bundled demo contract ("See Example Analysis"), compared ignoring
    whitespace (browsers send newlines as CRLF in multipart bodies)."""
    fingerprint = _sample_fingerprint()
    return fingerprint is not None and " ".join(text.split()) == fingerprint


def _quota_response(exc: plans.QuotaExceeded, lang: str) -> JSONResponse:
    """402 with a translated string `detail` plus machine-readable fields for the UI."""
    plan_name = msg(f"plan_{exc.plan}", lang)
    return JSONResponse(
        status_code=402,
        content={
            "detail": msg("quota_exceeded", lang, used=exc.used, limit=exc.limit, plan=plan_name),
            "code": "quota_exceeded",
            "usage": {"plan": exc.plan, "used": exc.used, "limit": exc.limit, "period": exc.period},
        },
        headers={"X-Quota-Exceeded": "1"},
    )


# A plain `def` endpoint: FastAPI runs it in a worker thread, so the blocking
# Gemini call and retry sleeps never stall the event loop.
@app.post("/api/analyze")
def analyze(
    request: Request,
    file: UploadFile | None = File(default=None),
    text: str | None = Form(default=None),
    lang: str = Form(default="en"),  # UI language: en / ru / kk
):
    lang = normalize_lang(lang)
    # CSRF: a request that carries our session cookie spends that account's
    # quota, so it must also carry the custom header a cross-site form can't send.
    if has_session_cookie(request):
        require_csrf(request, lang)
    principal = current_principal(request)
    # One deadline for the whole request (queue wait + OCR + analysis); it stays
    # below the frontend's own timeout.
    deadline = time.monotonic() + REQUEST_BUDGET_SECONDS

    # --- Step 1: get plain text from either the upload or the paste --------
    # Counting policy (see limits.py): uploads are rate-limited BEFORE parsing
    # because parsing is the expensive part; pasted text is counted only once
    # it has passed validation.
    counted = False
    scanned: ScannedPdf | None = None  # image-only PDF waiting for OCR
    content = b""
    try:
        if file is not None and file.filename:
            _check_rate_limit(request, lang)
            counted = True
            # Read at most one byte over the limit instead of the whole upload.
            content = file.file.read(MAX_FILE_BYTES + 1)
            if len(content) > MAX_FILE_BYTES:
                raise HTTPException(413, msg("file_too_large", lang))
            try:
                full_text = extract_text(file.filename, content)
            except ScannedPdf as exc:
                if not ocr_enabled():
                    raise
                check_page_limit(exc.pages)  # fail fast, before taking a queue slot
                scanned, full_text = exc, ""
        elif text and text.strip():
            full_text = prepare_pasted_text(text)
        else:
            raise HTTPException(400, msg("no_input", lang))
    except ExtractionError as exc:
        raise HTTPException(400, msg(exc.key, lang, **exc.params)) from exc

    if not scanned and len(full_text) > MAX_CHARS:
        raise HTTPException(
            413, msg("too_long", lang, length=len(full_text), limit=MAX_CHARS)
        )

    if not counted:
        _check_rate_limit(request, lang)

    # --- Monthly plan quota (plans.py): reserve one unit before taking a queue
    # slot, refund it below if the analysis fails, so only successes count.
    # The bundled example is free, so trying it never uses up a guest's one
    # analysis (it is still rate-limited like everything else).
    reservation = None
    if not (file is None and _is_sample(full_text)):
        try:
            reservation = plans.reserve(principal)
        except plans.QuotaExceeded as exc:
            return _quota_response(exc, lang)

    # --- Steps 3-4: LLM call + validation, behind the concurrency queue ----
    succeeded = False
    try:
        with analysis_queue.slot(deadline - time.monotonic()):  # one slot covers OCR + analysis
            if scanned:
                # OCR output is capped at MAX_CHARS, so no 413 check is needed after it.
                full_text = finish_text(ocr_pdf(content, lang, pages=scanned.pages, deadline=deadline))
                content = b""  # the PDF is no longer needed
            if deadline - time.monotonic() < MIN_ATTEMPT_SECONDS:
                logger.error("Request budget used up before the analysis could start")
                raise AnalysisError(msg("ai_failed", lang), status=502)
            summary, flags = analyze_contract(full_text, lang, deadline=deadline)
        succeeded = True
    except ExtractionError as exc:  # OCR found too little text
        raise HTTPException(400, msg(exc.key, lang, **exc.params)) from exc
    except Busy as exc:
        raise HTTPException(
            503, msg("server_busy", lang), headers={"Retry-After": "30"}
        ) from exc
    except AnalysisError as exc:
        headers = {"Retry-After": str(exc.retry_after)} if exc.retry_after else None
        raise HTTPException(exc.status, str(exc), headers=headers) from exc
    finally:
        if not succeeded:  # any failure (including unexpected ones): the unit goes back
            plans.refund(reservation)

    # --- Step 5: hand the frontend everything it needs to render ----------
    # Plan features are enforced here: without "summary" (Free/Basic, guests)
    # the summary is generated by the model but never leaves the server.
    features = plans.features_for(principal.plan)
    return {
        "full_text": full_text,
        "summary": summary.model_dump() if features["summary"] else None,
        "features": features,
        "flags": [f.model_dump() for f in flags],
        "ocr": scanned is not None,
        "usage": plans.usage(principal),
    }


# --- Static frontend (single-service deploy) ---------------------------------
# Registered last so /api/* routes always win. Only active when the frontend
# has been built (frontend/dist exists), e.g. inside the Docker image.
if (DIST_DIR / "index.html").is_file():

    @app.get("/{path:path}", include_in_schema=False)
    async def frontend(path: str):
        if path == "api" or path.startswith("api/"):
            raise HTTPException(404, "Not found")
        root = DIST_DIR.resolve()
        candidate = (root / path).resolve()
        if path and candidate.is_file() and candidate.is_relative_to(root):
            headers = None
            if path.startswith("assets/"):
                # Vite fingerprints asset file names, so they can be cached forever.
                headers = {"Cache-Control": "public, max-age=31536000, immutable"}
            return FileResponse(candidate, headers=headers)
        # Missing assets or anything that looks like a file must be a real 404,
        # not index.html (which would break scripts/styles with HTML).
        if path.startswith("assets/") or "." in path.rsplit("/", 1)[-1]:
            raise HTTPException(404, "Not found")
        return FileResponse(root / "index.html")  # SPA fallback
