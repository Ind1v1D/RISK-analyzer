"""Steps 3-4 of the analysis pipeline: call Gemini, validate structured output.

Flow:
  contract text -> Gemini (JSON-schema-constrained) -> AnalysisResult (Pydantic)
  -> deduped, capped list of ClauseFlag objects for the frontend.

Resilience: transient errors (503 demand spikes, 429 rate limits) are retried
with exponential backoff. The primary model may use only PRIMARY_BUDGET_SHARE of
the time budget; if it fails we walk an ordered fallback chain (GEMINI_FALLBACK_MODELS,
then auto-discovered models). Models that answer 404 are remembered and skipped.
Every failed attempt is logged with its real cause.
"""

import json
import logging
import os
import re
import threading
import time

import httpx
from dotenv import load_dotenv
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import ValidationError

from messages import msg
from prompts import MAX_FLAGS, AnalysisResult, ClauseFlag, ContractSummary, build_system_prompt

load_dotenv()  # reads backend/.env into the environment

logger = logging.getLogger("clausecheck.analysis")

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
MAX_KEY_TERMS = 6
# IMP-2 (stable results): the same contract must give the same risk levels, so
# sampling randomness is removed (temperature 0 + fixed seed) and the output
# order is deterministic (see _postprocess).
TEMPERATURE = 0.0
SEED = int(os.getenv("GEMINI_SEED", "42"))
RISK_ORDER = {"High": 0, "Medium": 1, "Low": 2}
MAX_ATTEMPTS = 4    # tries per model for transient errors (2s, 4s, 8s backoff)
# Time budget. The frontend gives up after 150 s; queue wait (<= QUEUE_TIMEOUT,
# 30 s default) + this deadline must stay below that.
GEMINI_TIMEOUT_SECONDS = float(os.getenv("GEMINI_TIMEOUT_SECONDS", "40"))  # one HTTP call
ANALYSIS_DEADLINE_SECONDS = float(os.getenv("ANALYSIS_DEADLINE_SECONDS", "110"))  # all attempts
MIN_ATTEMPT_SECONDS = 10  # don't start a call that can't plausibly finish
# A slot cut to exactly MIN_ATTEMPT_SECONDS (see budget() in _run_with_fallbacks) is
# a few microseconds shorter by the time it is checked. Without this slack the check
# skips the call on Linux, whose clock is fine-grained (Windows' ~15 ms tick hid it).
CLOCK_SLACK_SECONDS = 0.25
FALLBACK_MAX_ATTEMPTS = 2  # per fallback model: one try + at most 1 retry
MAX_DISCOVERED_FALLBACKS = 3  # cap on auto-discovered candidates appended to the chain
DEFAULT_FALLBACK_MODELS = "gemini-3.5-flash-lite,gemini-3.1-flash-lite,gemini-3-flash-preview"


def _share_from_env() -> float:
    try:
        value = float(os.getenv("PRIMARY_BUDGET_SHARE", "0.6"))
    except ValueError:
        return 0.6
    return value if 0 < value <= 1 else 0.6


# Max share of the remaining time the primary model may use, so fallbacks always
# get a real attempt.
PRIMARY_BUDGET_SHARE = _share_from_env()

def _float_env(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except ValueError:
        return default


# Models that answered 404 (e.g. "no longer available to new users") mapped to the
# time.monotonic() value until which later requests skip them. Entries expire so a
# model that comes back (or a transient 404) is not lost until a restart.
DEAD_MODEL_TTL_SECONDS = _float_env("DEAD_MODEL_TTL_SECONDS", 600)
_DEAD_MODELS: dict[str, float] = {}

# Cache of the model list from client.models.list() (10 minutes), behind a lock.
DISCOVERY_TTL_SECONDS = 600
DISCOVERY_LIST_TIMEOUT_SECONDS = 5
_DISCOVERY_LOCK = threading.Lock()
_DISCOVERY_CACHE: tuple[float, list[str]] | None = None


def _is_dead(model: str) -> bool:
    expiry = _DEAD_MODELS.get(model)
    if expiry is None:
        return False
    if expiry <= time.monotonic():
        _DEAD_MODELS.pop(model, None)  # expired
        return False
    return True


def _mark_dead(model: str) -> None:
    _DEAD_MODELS[model] = time.monotonic() + DEAD_MODEL_TTL_SECONDS
QUOTA_RETRY_AFTER = 60  # seconds suggested to the client when Gemini quota is out

# HTTP status codes from the Gemini API.
QUOTA_CODES = {429}
TRANSIENT_CODES = {408, 429, 500, 502, 503, 504}
FALLBACK_CODES = TRANSIENT_CODES | {404}
# Fallback only for errors that are NOT APIError (network/timeouts), where no
# structured status exists.
_NETWORK_MARKERS = ("UNAVAILABLE", "DEADLINE_EXCEEDED", "timed out", "timeout", "connection")

# Model-name fragments we never pick as an automatic fallback.
_UNSTABLE_FRAGMENTS = ("preview", "exp", "tts", "image", "live", "embedding")


class AnalysisError(Exception):
    """Raised when the LLM call or its output can't be used; message is user-safe.

    Already translated. `status` is the HTTP status the API should answer with
    (502 AI failure, 429 AI quota, 503 not configured); `retry_after` (seconds) is
    sent as a header. `reason` is a machine-readable tag for configuration errors
    ("missing_api_key", "invalid_api_key") so scripts can stop instead of retrying.
    """

    def __init__(
        self, message: str, status: int = 502, retry_after: int | None = None,
        reason: str | None = None,
    ):
        super().__init__(message)
        self.status = status
        self.retry_after = retry_after
        self.reason = reason


def make_client(lang: str = "en"):
    """Gemini client with the per-call timeout; 503 AnalysisError when no API key is set."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        logger.error("GEMINI_API_KEY is not set: add it to backend/.env or the host's environment")
        raise AnalysisError(msg("missing_api_key", lang), status=503, reason="missing_api_key")
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=int(GEMINI_TIMEOUT_SECONDS * 1000)),  # ms
    )


def analyze_contract(
    full_text: str, lang: str = "en", deadline: float | None = None
) -> tuple[ContractSummary, list[ClauseFlag]]:
    """Return (summary, validated flags); texts/errors are in `lang` (en/ru/kk).

    `deadline` (time.monotonic value) is the caller's overall request deadline;
    the effective one is the earlier of it and ANALYSIS_DEADLINE_SECONDS.
    """
    client = make_client(lang)
    own = time.monotonic() + ANALYSIS_DEADLINE_SECONDS
    deadline = own if deadline is None else min(own, deadline)

    response, last_exc = generate_with_fallback(
        client,
        lambda model, dl, attempts: _generate(client, model, full_text, lang, dl, attempts),
        deadline,
    )

    if response is None:
        # Details go to the server log only; users get a generic translated text.
        _log_failure("Gemini request failed", last_exc)
        raise failure_error(last_exc, lang) from last_exc

    result = _parse(response, lang)
    return _clean_summary(result.summary), _postprocess(result.flags, full_text)


def _status_code(exc: Exception) -> int | None:
    """Structured HTTP status of a Gemini SDK error, if it has one."""
    if isinstance(exc, genai_errors.APIError):
        code = getattr(exc, "code", None)
        return code if isinstance(code, int) else None
    return None


# Reasons (google.rpc.ErrorInfo.reason) that mean "this API key is not accepted".
_KEY_REASONS = {
    "API_KEY_INVALID", "ACCESS_TOKEN_TYPE_UNSUPPORTED", "API_KEY_SERVICE_BLOCKED",
    "API_KEY_HTTP_REFERRER_BLOCKED", "API_KEY_IP_ADDRESS_BLOCKED", "API_KEY_EXPIRED",
    "CREDENTIALS_MISSING", "SERVICE_DISABLED",
}
_KEY_MESSAGE_MARKERS = ("api key not valid", "api key expired", "api key was reported")


def _error_reasons(exc: Exception) -> set[str]:
    """All `reason` strings in the error's details (Gemini nests ErrorInfo objects)."""
    reasons: set[str] = set()

    def walk(node) -> None:
        if isinstance(node, dict):
            reason = node.get("reason")
            if isinstance(reason, str):
                reasons.add(reason.upper())
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(getattr(exc, "details", None))
    return reasons


def _is_key_error(exc: Exception) -> bool:
    """The API key itself is rejected (TD-19): the same for every model.

    401 / UNAUTHENTICATED always. Any other code (the usual bad-key answer is
    400 INVALID_ARGUMENT with reason API_KEY_INVALID, also 403) only when the reason
    or message is about the key. Transient 5xx/429 never carry those. A 403 without
    a key reason is model-specific ("this model is not available to this key"):
    PR #6 skips such a fallback candidate and goes on.
    """
    if not isinstance(exc, genai_errors.APIError):
        return False
    status = getattr(exc, "status", None)
    if _status_code(exc) == 401 or status == "UNAUTHENTICATED":
        return True
    if _error_reasons(exc) & _KEY_REASONS:
        return True
    message = str(getattr(exc, "message", "") or exc).lower()
    return any(marker in message for marker in _KEY_MESSAGE_MARKERS)


def failure_error(exc: Exception | None, lang: str) -> AnalysisError:
    """User-safe AnalysisError for a failed generate_with_fallback (analysis and OCR)."""
    if exc is not None and _is_key_error(exc):
        return AnalysisError(msg("invalid_api_key", lang), status=503, reason="invalid_api_key")
    if exc is not None and _is_quota(exc):
        return AnalysisError(msg("ai_quota", lang), status=429, retry_after=QUOTA_RETRY_AFTER)
    return AnalysisError(msg("ai_failed", lang), status=502)


def _is_quota(exc: Exception) -> bool:
    if isinstance(exc, genai_errors.APIError):
        return _status_code(exc) in QUOTA_CODES or getattr(exc, "status", None) == "RESOURCE_EXHAUSTED"
    return False


def _is_transient(exc: Exception) -> bool:
    """Temporary problem worth retrying the same model."""
    if isinstance(exc, genai_errors.APIError):
        return _status_code(exc) in TRANSIENT_CODES or getattr(exc, "status", None) in (
            "UNAVAILABLE", "RESOURCE_EXHAUSTED", "DEADLINE_EXCEEDED", "INTERNAL",
        )
    # Not an SDK error: network/timeout failures. Structured types first,
    # then a conservative text fallback.
    if isinstance(exc, (httpx.TransportError, TimeoutError, ConnectionError)):
        return True
    text = str(exc)
    return any(marker.lower() in text.lower() for marker in _NETWORK_MARKERS)


def _is_fallback_worthy(exc: Exception) -> bool:
    """Switching model may help: transient, or the model is gone (404)."""
    if isinstance(exc, genai_errors.APIError):
        return _status_code(exc) in FALLBACK_CODES or _is_transient(exc) or (
            getattr(exc, "status", None) == "NOT_FOUND"
        )
    return _is_transient(exc)


def _is_model_unavailable(exc: Exception) -> bool:
    """404 NOT_FOUND / 403: this model is not usable by this key; try the next one."""
    if isinstance(exc, genai_errors.APIError):
        return _status_code(exc) in (403, 404) or getattr(exc, "status", None) in (
            "NOT_FOUND", "PERMISSION_DENIED",
        )
    return False


def _is_not_found(exc: Exception) -> bool:
    if isinstance(exc, genai_errors.APIError):
        return _status_code(exc) == 404 or getattr(exc, "status", None) == "NOT_FOUND"
    return False


def _log_attempt(model: str, attempt: int, exc: Exception, started: float) -> None:
    """One WARNING per failed call: model, attempt, error class, status, message, elapsed."""
    code = _status_code(exc)
    status = getattr(exc, "status", None) if isinstance(exc, genai_errors.APIError) else None
    logger.warning(
        "Gemini attempt failed: model=%s attempt=%d error=%s code=%s status=%s elapsed=%.1fs message=%s",
        model, attempt, exc.__class__.__name__, code, status,
        time.monotonic() - started, str(exc)[:200],
    )


def _call_with_retries(call, model: str, deadline: float | None, max_attempts: int):
    """Run `call(model, timeout_seconds)`; returns (response | None, error | None).

    Retries only transient errors (2s/4s/8s backoff) and stops when `deadline`
    (time.monotonic value) leaves no room for another attempt. Quota errors (429)
    are NOT retried here: they return at once so the caller can try a fallback
    model a single time and then report "quota reached". (None, None) means no
    attempt could be made because the deadline was already too close.
    """
    last_exc: Exception | None = None
    for attempt in range(max_attempts):
        remaining = None if deadline is None else deadline - time.monotonic()
        if remaining is not None and remaining < MIN_ATTEMPT_SECONDS - CLOCK_SLACK_SECONDS:
            break
        call_timeout = GEMINI_TIMEOUT_SECONDS
        if remaining is not None:
            call_timeout = min(call_timeout, remaining)
        started = time.monotonic()
        try:
            return call(model, call_timeout), None
        except Exception as exc:
            last_exc = exc
            _log_attempt(model, attempt + 1, exc, started)
            if _is_key_error(exc):
                return None, exc  # rejected key: retrying cannot help
            if _is_quota(exc):
                return None, exc  # quota: no backoff retries on the same model
            if not _is_transient(exc):
                return None, exc  # permanent error: don't waste retries
            if attempt < max_attempts - 1:
                delay = 2 ** (attempt + 1)
                if deadline is not None and deadline - time.monotonic() < delay + MIN_ATTEMPT_SECONDS:
                    break  # next attempt would not fit in the budget
                time.sleep(delay)
    return None, last_exc


def _generate(
    client, model: str, full_text: str, lang: str = "en", deadline: float | None = None,
    max_attempts: int = MAX_ATTEMPTS,
):
    """Analysis call with retries; returns (response | None, error | None)."""
    def call(model_name: str, timeout: float):
        return client.models.generate_content(
            model=model_name,
            contents=f"Review this contract:\n\n{full_text}",
            config=types.GenerateContentConfig(
                system_instruction=build_system_prompt(lang),
                # Constrain output to our schema so parsing never depends
                # on the model cooperating with free-form instructions.
                response_mime_type="application/json",
                response_schema=AnalysisResult,
                temperature=TEMPERATURE,
                seed=SEED,
                http_options=types.HttpOptions(timeout=int(timeout * 1000)),
            ),
        )

    return _call_with_retries(call, model, deadline, max_attempts)


def _configured_fallbacks() -> list[str]:
    """GEMINI_FALLBACK_MODELS in order (previews allowed), without MODEL or duplicates."""
    raw = os.getenv("GEMINI_FALLBACK_MODELS", DEFAULT_FALLBACK_MODELS)
    out: list[str] = []
    for name in (m.strip().removeprefix("models/") for m in raw.split(",")):
        if name and name != MODEL and name not in out:
            out.append(name)
    return out


def _fallback_candidates(client, deadline: float | None = None):
    """Yield the fallback chain lazily: configured models first, then discovered ones.

    Discovery (a models.list() call) only happens once the configured models are
    exhausted, and is bounded by `deadline`. Never yields MODEL or duplicates.
    """
    seen = {MODEL}
    for name in _configured_fallbacks():
        seen.add(name)
        yield name
    for name in _discover_fallback_models(client, deadline)[:MAX_DISCOVERED_FALLBACKS]:
        if name not in seen:
            seen.add(name)
            yield name


def _error_rank(exc: Exception) -> int:
    """How informative an error is: a 404/403 says less than a timeout or quota."""
    return 0 if _is_model_unavailable(exc) else 1


def _log_failure(label: str, exc: Exception | None, log: logging.Logger | None = None) -> None:
    """Final ERROR line; never 'NoneType: None' when no model was actually called."""
    log = log or logger
    if exc is None:
        log.error("%s: no model attempted: deadline reached", label)
    elif _is_key_error(exc):
        log.error(
            "Gemini API key rejected (%s %s): check GEMINI_API_KEY",
            _status_code(exc), getattr(exc, "status", None),
        )
    else:
        log.error("%s: %s: %s", label, exc.__class__.__name__, exc)


def generate_with_fallback(client, generate, deadline: float | None):
    """Primary model, then the fallback chain, within one deadline.

    `generate(model, deadline, max_attempts)` -> (response | None, error | None).
    Returns (response | None, most informative error | None). Shared by analysis
    and OCR.
    """
    if deadline is None:
        deadline = time.monotonic() + ANALYSIS_DEADLINE_SECONDS
    best_exc: Exception | None = None

    def keep(exc: Exception | None) -> None:
        nonlocal best_exc
        if exc is not None and (best_exc is None or _error_rank(exc) >= _error_rank(best_exc)):
            best_exc = exc

    def budget(share: float) -> float:
        now = time.monotonic()
        remaining = deadline - now
        return now + max(remaining * share, min(remaining, MIN_ATTEMPT_SECONDS))

    # 1. Primary model, limited to a share of the time so fallbacks get a turn.
    # A known-404 primary is skipped only while some other configured model is
    # alive; if nothing else is left it is tried anyway.
    skip_primary = _is_dead(MODEL)
    if skip_primary and not any(not _is_dead(m) for m in _configured_fallbacks()):
        logger.warning("All candidates recently returned 404; retrying %s anyway", MODEL)
        skip_primary = False
    if skip_primary:
        logger.warning("Skipping %s (answered 404 recently)", MODEL)
    else:
        response, primary_exc = generate(MODEL, budget(PRIMARY_BUDGET_SHARE), MAX_ATTEMPTS)
        if response is not None:
            return response, None
        keep(primary_exc)
        if primary_exc is None:
            logger.warning("deadline reached before %s could be tried", MODEL)
        elif _is_not_found(primary_exc):
            _mark_dead(MODEL)
        elif _is_key_error(primary_exc):
            return None, primary_exc  # same key for every model: no fallback chain
        elif not _is_fallback_worthy(primary_exc):
            return None, best_exc  # e.g. 400 bad request: another model will not help

    # 2. Fallback chain (lazy: list() runs only after the configured models).
    for model in _fallback_candidates(client, deadline):
        if _is_dead(model):
            continue
        if deadline - time.monotonic() < MIN_ATTEMPT_SECONDS - CLOCK_SLACK_SECONDS:
            logger.warning("deadline reached before %s could be tried", model)
            break
        logger.warning("Trying fallback model %s", model)
        response, exc = generate(model, budget(0.5), FALLBACK_MAX_ATTEMPTS)
        if response is not None:
            return response, None
        if exc is None:
            logger.warning("deadline reached before %s could be tried", model)
            continue
        if _is_key_error(exc):
            return None, exc  # key-related 401/403 is not about this model: stop the chain
        keep(exc)
        if _is_not_found(exc):
            _mark_dead(model)  # remembered for DEAD_MODEL_TTL_SECONDS
        if _is_quota(exc):
            break  # quota: one fallback try, then report ai_quota
    return None, best_exc


def _version_key(name: str) -> tuple[int, int, str]:
    """Newest 'gemini-X.Y' first (numeric), then by name; unknown versions last."""
    m = re.match(r"gemini-(\d+)(?:\.(\d+))?", name)
    if not m:
        return (0, 0, name)
    return (-int(m.group(1)), -int(m.group(2) or 0), name)


def _listed_models(client, deadline: float | None) -> list[str]:
    """Stable generateContent model names from models.list(): cached, time-bounded."""
    global _DISCOVERY_CACHE
    with _DISCOVERY_LOCK:
        now = time.monotonic()
        if _DISCOVERY_CACHE and _DISCOVERY_CACHE[0] > now:
            return _DISCOVERY_CACHE[1]
        timeout = DISCOVERY_LIST_TIMEOUT_SECONDS
        if deadline is not None:
            remaining = deadline - now
            if remaining < MIN_ATTEMPT_SECONDS + 5:
                return []  # not worth spending the time left on discovery
            timeout = min(timeout, remaining - MIN_ATTEMPT_SECONDS)
        try:
            entries = list(
                client.models.list(
                    config=types.ListModelsConfig(
                        http_options=types.HttpOptions(timeout=int(timeout * 1000))
                    )
                )
            )
        except Exception as exc:
            logger.warning("Model discovery failed: %s: %s", exc.__class__.__name__, str(exc)[:200])
            return []
        names = set()
        for entry in entries:
            name = (getattr(entry, "name", "") or "").removeprefix("models/")
            actions = getattr(entry, "supported_actions", None)
            if actions and "generateContent" not in actions:
                continue  # skip embeddings/image/etc. when metadata is available
            if not name:
                continue
            if any(fragment in name.lower() for fragment in _UNSTABLE_FRAGMENTS):
                continue  # never auto-pick preview/experimental/special models
            names.add(name)
        result = sorted(names, key=_version_key)
        _DISCOVERY_CACHE = (time.monotonic() + DISCOVERY_TTL_SECONDS, result)
        return result


def _discover_fallback_models(client, deadline: float | None = None) -> list[str]:
    """Other text models this API key lists, best first (stable only).

    Order: 'lite' variants of the same version, other 'lite', then flash-class;
    newest version first inside each group. Models known to 404 are left out.
    """
    names = [n for n in _listed_models(client, deadline) if n != MODEL and not _is_dead(n)]

    version = MODEL[: MODEL.find("-flash")] if "-flash" in MODEL else "gemini"
    same_version = [n for n in names if n.startswith(version)]

    ordered: list[str] = []
    groups = (
        [n for n in same_version if "lite" in n],
        [n for n in names if "lite" in n],
        [n for n in same_version if "flash" in n],
        [n for n in names if "flash" in n],
    )
    for group in groups:
        for n in group:
            if n not in ordered:
                ordered.append(n)
    return ordered


def _parse(response, lang: str = "en") -> AnalysisResult:
    """Use the SDK's parsed object when available, else validate raw JSON."""
    parsed = getattr(response, "parsed", None)
    if isinstance(parsed, AnalysisResult):
        return parsed

    raw = getattr(response, "text", None)
    if not raw:
        raise AnalysisError(msg("ai_empty", lang))
    try:
        return AnalysisResult.model_validate(json.loads(raw))
    except (json.JSONDecodeError, ValidationError) as exc:
        raise AnalysisError(msg("ai_unreadable", lang)) from exc


def _norm(text: str) -> str:
    """Whitespace/case-insensitive form used for matching excerpts."""
    return " ".join(text.split()).lower()


def _postprocess(flags: list[ClauseFlag], full_text: str = "") -> list[ClauseFlag]:
    """Drop duplicates / empty excerpts, order deterministically, then cap.

    - Duplicates (same excerpt ignoring case/spacing): keep the most serious one;
      ties are broken by the text itself, never by the order the model listed them.
    - Order = High, Medium, Low; within a level, by position in the contract.
    - The cap keeps the most serious flags rather than the first ones listed.
    So the same set of model findings always produces the same result.
    """
    def severity(flag: ClauseFlag) -> int:
        return RISK_ORDER.get(flag.risk_level, len(RISK_ORDER))

    best: dict[str, ClauseFlag] = {}
    for flag in flags:
        excerpt = _norm(flag.clause_text)
        if not excerpt:
            continue
        rank = (severity(flag), flag.clause_text, flag.explanation)
        current = best.get(excerpt)
        if current is None or rank < (severity(current), current.clause_text, current.explanation):
            best[excerpt] = flag

    haystack = _norm(full_text)

    def sort_key(item: tuple[str, ClauseFlag]):
        excerpt, flag = item
        position = haystack.find(excerpt)
        return (
            severity(flag),
            position if position >= 0 else len(haystack),  # unmatched excerpts last
            excerpt,
        )

    ordered = [flag for _, flag in sorted(best.items(), key=sort_key)]
    return ordered[:MAX_FLAGS]


def _clean_summary(summary: ContractSummary) -> ContractSummary:
    """Trim whitespace, drop empty entries, cap key_terms."""
    return ContractSummary(
        contract_type=summary.contract_type.strip(),
        parties=[p.strip() for p in summary.parties if p.strip()],
        overview=summary.overview.strip(),
        key_terms=[t.strip() for t in summary.key_terms if t.strip()][:MAX_KEY_TERMS],
    )
