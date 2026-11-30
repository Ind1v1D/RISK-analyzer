"""Freemium plans and monthly analysis quotas (S4-05).

The business-case numbers live in PLANS and nowhere else; the frontend reads
them from GET /api/plans.

Quota rule: a calendar month in UTC ("YYYY-MM"). Signed-in users are counted
per account ("user:<id>"); guests per client IP ("guest:<ip>", the same key the
rate limiter uses) on the Free quota. Only successful analyses count.

Race handling — reserve-then-refund:
  reserve()  runs before the analysis takes a queue slot. In ONE write
             transaction it does `UPDATE ... SET count = count + 1 WHERE
             count < limit`; if no row changed, the quota is used up and
             QuotaExceeded is raised. The conditional UPDATE is atomic, so
             parallel requests can never push the counter past the limit.
  refund()   gives the unit back if the analysis then fails (AI error, OCR
             error, busy queue, timeout ...), so failures are not counted.
Compared with "check first, increment after success", this never runs a
Gemini call the user cannot pay for and never lets two parallel requests both
slip through on the last unit. The cost: while an analysis is running its unit
already shows as used, and a crash between the two steps keeps the unit spent
(acceptable for a demo on an ephemeral disk).

Features (business case): the contract summary (US6) and the PDF report
download (US7) are Business-only. features_for() is the single gate; with
PLANS_ENABLED=0 every feature is allowed (the pre-S4-05 behaviour).

PLANS_ENABLED=0 switches quotas off entirely (nothing is checked or counted).
"""

import os
from dataclasses import dataclass
from datetime import datetime, timezone

import db

# Business case: Free 0 KZT / 1 per month, Basic 2,990 KZT / 10, Business 9,990 KZT / 40;
# contract summary and PDF report download on Business only.
PLANS: dict[str, dict] = {
    "free": {"price_kzt": 0, "monthly_limit": 1, "features": {"summary": False, "pdf_report": False}},
    "basic": {"price_kzt": 2990, "monthly_limit": 10, "features": {"summary": False, "pdf_report": False}},
    "business": {"price_kzt": 9990, "monthly_limit": 40, "features": {"summary": True, "pdf_report": True}},
}
DEFAULT_PLAN = "free"
FEATURES = ("summary", "pdf_report")


def plans_enabled() -> bool:
    return os.getenv("PLANS_ENABLED", "1").strip().lower() in ("1", "true", "yes", "on")


def utcnow() -> datetime:
    """The clock used for periods (patched in tests)."""
    return datetime.now(timezone.utc)


def current_period() -> str:
    return utcnow().strftime("%Y-%m")


def monthly_limit(plan: str) -> int:
    return PLANS.get(plan, PLANS[DEFAULT_PLAN])["monthly_limit"]


def features_for(plan: str) -> dict[str, bool]:
    """What this plan may use. Everything when plans are disabled; unknown plans get Free's."""
    if not plans_enabled():
        return {name: True for name in FEATURES}
    return dict(PLANS.get(plan, PLANS[DEFAULT_PLAN])["features"])


def public_plans() -> list[dict]:
    return [{"id": plan_id, **info, "features": dict(info["features"])} for plan_id, info in PLANS.items()]


@dataclass(frozen=True)
class Principal:
    """Who an analysis is counted for."""

    key: str  # usage key: "user:<id>" or "guest:<client id>"
    plan: str
    user_id: int | None = None
    email: str | None = None

    @property
    def signed_in(self) -> bool:
        return self.user_id is not None


def guest(client: str) -> Principal:
    return Principal(key=f"guest:{client}", plan=DEFAULT_PLAN)


def user(user_id: int, email: str, plan: str) -> Principal:
    return Principal(key=f"user:{user_id}", plan=plan if plan in PLANS else DEFAULT_PLAN, user_id=user_id, email=email)


class QuotaExceeded(Exception):
    def __init__(self, used: int, limit: int, plan: str, period: str):
        self.used, self.limit, self.plan, self.period = used, limit, plan, period
        super().__init__(f"monthly quota used: {used}/{limit} ({plan})")


@dataclass(frozen=True)
class Reservation:
    key: str
    period: str  # the month the unit was taken from (refunds go back to it)


def used(key: str, period: str | None = None) -> int:
    with db.reader() as conn:
        row = conn.execute(
            "SELECT count FROM usage WHERE user_or_guest_key = ? AND period = ?",
            (key, period or current_period()),
        ).fetchone()
    return row["count"] if row else 0


def usage(principal: Principal) -> dict:
    """{plan, used, limit, period}; limit is None when plans are disabled."""
    period = current_period()
    return {
        "plan": principal.plan,
        "used": used(principal.key, period),
        "limit": monthly_limit(principal.plan) if plans_enabled() else None,
        "period": period,
    }


def reserve(principal: Principal) -> Reservation | None:
    """Take one unit of this month's quota or raise QuotaExceeded (None when plans are off)."""
    if not plans_enabled():
        return None
    period = current_period()
    limit = monthly_limit(principal.plan)
    with db.transaction() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO usage (user_or_guest_key, period, count) VALUES (?, ?, 0)",
            (principal.key, period),
        )
        taken = conn.execute(
            "UPDATE usage SET count = count + 1 "
            "WHERE user_or_guest_key = ? AND period = ? AND count < ?",
            (principal.key, period, limit),
        ).rowcount
        if not taken:
            current = conn.execute(
                "SELECT count FROM usage WHERE user_or_guest_key = ? AND period = ?",
                (principal.key, period),
            ).fetchone()["count"]
            raise QuotaExceeded(current, limit, principal.plan, period)
    return Reservation(principal.key, period)


def refund(reservation: Reservation | None) -> None:
    """Give back a unit taken by reserve() (the analysis failed)."""
    if reservation is None:
        return
    with db.transaction() as conn:
        conn.execute(
            "UPDATE usage SET count = count - 1 "
            "WHERE user_or_guest_key = ? AND period = ? AND count > 0",
            (reservation.key, reservation.period),
        )
