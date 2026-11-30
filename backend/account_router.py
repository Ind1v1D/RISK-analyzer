"""HTTP routes for accounts, sessions and plans (S4-05).

  POST /api/auth/signup     {email, password}  -> account state + session cookie
  POST /api/auth/signin     {email, password}  -> account state + session cookie
  POST /api/auth/signout                       -> guest account state, cookie cleared
  GET  /api/account                            -> {signed_in, email?, plan, used, limit, period, plans_enabled, demo_checkout, features}
  POST /api/account/plan    {plan}             -> DEMO checkout (DEMO_CHECKOUT=1): switches the plan, no payment
  GET  /api/plans                              -> the plan table (prices in KZT, monthly limits)

The language of messages comes from the `lang` query parameter (like /api/compare).

CSRF: the session cookie is SameSite=Lax (not sent on cross-site POSTs) and,
on top of that, every state-changing request must carry the header
`X-Requested-With: ClauseCheck`. A cross-site HTML form cannot set custom
headers, and a cross-origin fetch() with one needs a CORS preflight that only
ALLOWED_ORIGINS pass.
"""

import os

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel

import accounts
import plans
from limits import RateLimitExceeded, RateLimiter, _env_int, client_id
from messages import msg, normalize_lang

router = APIRouter()

SESSION_COOKIE = "clausecheck_session"
CSRF_HEADER = "x-requested-with"
CSRF_VALUE = "ClauseCheck"

# Separate bucket from /api/analyze: sign-in/sign-up attempts per client IP.
auth_limiter = RateLimiter(
    _env_int("AUTH_RATE_LIMIT_PER_MINUTE", 10),
    _env_int("AUTH_RATE_LIMIT_PER_DAY", 200),
    max_clients=_env_int("MAX_TRACKED_CLIENTS", 10_000),
)


# --- helpers shared with main.py ---------------------------------------------

def require_csrf(request: Request, lang: str) -> None:
    if request.headers.get(CSRF_HEADER) != CSRF_VALUE:
        raise HTTPException(403, msg("csrf_failed", lang))


def has_session_cookie(request: Request) -> bool:
    return SESSION_COOKIE in request.cookies


def current_principal(request: Request) -> plans.Principal:
    """The signed-in user (valid session cookie) or the guest for this client IP."""
    row = accounts.session_user(request.cookies.get(SESSION_COOKIE))
    if row is not None:
        return plans.user(row["id"], row["email"], row["plan"])
    return plans.guest(client_id(request))


def _is_https(request: Request) -> bool:
    if request.url.scheme == "https":
        return True
    if os.getenv("TRUST_PROXY", "0") == "1":
        # Behind Render/nginx uvicorn sees plain http; the proxy says what the
        # browser used. A client can only spoof this towards "https", which
        # merely makes its own cookie stricter, so any "https" entry is enough.
        proto = request.headers.get("x-forwarded-proto", "")
        return "https" in {p.strip().lower() for p in proto.split(",")}
    return False


def _set_session_cookie(response: Response, request: Request, token: str) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=accounts.SESSION_SECONDS,
        path="/",
        httponly=True,
        samesite="lax",
        secure=_is_https(request),
    )


def _clear_session_cookie(response: Response, request: Request) -> None:
    response.delete_cookie(SESSION_COOKIE, path="/", httponly=True, samesite="lax", secure=_is_https(request))


def demo_checkout_enabled() -> bool:
    """DEMO_CHECKOUT=1 enables the mock checkout (plan switch without payment).
    Off by default: it must stay off for a real launch."""
    return os.getenv("DEMO_CHECKOUT", "0").strip() == "1"


def account_state(principal: plans.Principal) -> dict:
    state = {
        "signed_in": principal.signed_in,
        **plans.usage(principal),
        "plans_enabled": plans.plans_enabled(),
        "demo_checkout": demo_checkout_enabled(),
        "features": plans.features_for(principal.plan),
    }
    if principal.signed_in:
        state["email"] = principal.email
    return state


def _check_auth_rate_limit(request: Request, lang: str) -> None:
    try:
        auth_limiter.check(client_id(request))
    except RateLimitExceeded as exc:
        raise HTTPException(429, msg("rate_limited", lang), headers={"Retry-After": str(exc.retry_after)}) from exc


# --- routes -------------------------------------------------------------------

class Credentials(BaseModel):
    # Defaults instead of required fields: a missing value gets the same
    # translated string error as a wrong one, not a pydantic error list.
    email: str = ""
    password: str = ""


class PlanChange(BaseModel):
    plan: str = ""


@router.post("/api/auth/signup")
def signup(body: Credentials, request: Request, response: Response, lang: str = "en"):
    lang = normalize_lang(lang)
    require_csrf(request, lang)
    _check_auth_rate_limit(request, lang)
    email = accounts.normalize_email(body.email)
    if email is None:
        raise HTTPException(422, msg("email_invalid", lang))
    if not accounts.password_ok(body.password):
        raise HTTPException(422, msg("password_length", lang, min=accounts.PASSWORD_MIN, max=accounts.PASSWORD_MAX))
    try:
        user_id = accounts.create_user(email, body.password)
    except accounts.EmailTaken as exc:
        raise HTTPException(409, msg("email_taken", lang)) from exc
    _set_session_cookie(response, request, accounts.create_session(user_id))
    return account_state(plans.user(user_id, email, plans.DEFAULT_PLAN))


@router.post("/api/auth/signin")
def signin(body: Credentials, request: Request, response: Response, lang: str = "en"):
    lang = normalize_lang(lang)
    require_csrf(request, lang)
    _check_auth_rate_limit(request, lang)
    # Over-long passwords can never match (sign-up rejects them); hash "" instead
    # so the request still costs the same and stays bounded.
    password = body.password if len(body.password) <= accounts.PASSWORD_MAX else ""
    row = accounts.authenticate(accounts.normalize_email(body.email), password)
    if row is None:
        raise HTTPException(401, msg("auth_failed", lang))  # same message for unknown email and wrong password
    _set_session_cookie(response, request, accounts.create_session(row["id"]))
    return account_state(plans.user(row["id"], row["email"], row["plan"]))


@router.post("/api/auth/signout")
def signout(request: Request, response: Response, lang: str = "en"):
    lang = normalize_lang(lang)
    require_csrf(request, lang)
    accounts.delete_session(request.cookies.get(SESSION_COOKIE))
    _clear_session_cookie(response, request)
    return account_state(plans.guest(client_id(request)))


@router.get("/api/account")
def account(request: Request, response: Response):
    principal = current_principal(request)
    if has_session_cookie(request) and not principal.signed_in:
        _clear_session_cookie(response, request)  # expired or unknown session
    return account_state(principal)


@router.post("/api/account/plan")
def change_plan(body: PlanChange, request: Request, lang: str = "en"):
    """DEMO checkout: switches the plan immediately. No payment is taken."""
    lang = normalize_lang(lang)
    require_csrf(request, lang)
    if not demo_checkout_enabled():
        raise HTTPException(403, msg("checkout_disabled", lang))
    principal = current_principal(request)
    if not principal.signed_in:
        raise HTTPException(401, msg("sign_in_required", lang))
    plan = body.plan.strip().lower()
    if plan not in plans.PLANS:
        raise HTTPException(422, msg("invalid_plan", lang))
    accounts.set_plan(principal.user_id, plan)
    return account_state(plans.user(principal.user_id, principal.email, plan))


@router.get("/api/plans")
async def list_plans() -> dict:
    return {
        "plans": plans.public_plans(),
        "currency": "KZT",
        "plans_enabled": plans.plans_enabled(),
        "demo_checkout": demo_checkout_enabled(),
    }
