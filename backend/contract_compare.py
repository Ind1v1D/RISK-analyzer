"""Rule-based comparison of two contract versions.

The comparison is intentionally deterministic and keeps the original text in
the response. It highlights changed clauses and common commercial terms; it is
not a legal opinion.
"""

from __future__ import annotations

import re
from difflib import SequenceMatcher


# Work bounds: similarity and diffing are quadratic, so each request gets a
# fixed work budget (see tests/test_contract_compare.py). When a budget runs
# out the result degrades gracefully (removed + added instead of modified).
MAX_CLAUSES = 1000  # per side; more is rejected
SIMILARITY_BUDGET = 30_000_000  # work units (~ chars compared) for the pairing pass
MAX_SIMILARITY_CHARS = 5_000  # longer clauses are never paired by similarity
MAX_DIFF_TOKENS = 1_500  # per side for the word-level diff
DIFF_BUDGET = 20_000_000  # sum of len(old_tokens) * len(new_tokens) over all word diffs
SIMILARITY_THRESHOLD = 0.38
DISCLAIMER = "Automated rule-based comparison — not legal advice."
_NUMBERED = re.compile(r"^\s*(\d+(?:\.\d+)*\.?)[)\s]+(.*)$")
_AMOUNTS = re.compile(
    r"(?i)(?:\b\d[\d,]{0,15}(?:\.\d+)?\s{0,5}(?:%|percent|days?|years?|months?)"
    r"|\$\s?\d[\d,]{0,15}(?:\.\d+)?|\b\d[\d,]{0,15}(?:\.\d+)?\s{0,5}(?:kzt|usd|eur)\b)"
)
_HIGH = (
    re.compile(r"\bnon[- ]compete\b", re.I),
    re.compile(r"waiv(?:e|es|er)\b.{0,200}?\bfees?\b", re.I),
    re.compile(r"unlimited\s{1,20}(?:liability|damages|claims)", re.I),
    re.compile(r"sole\s{1,20}and\s{1,20}absolute\s{1,20}discretion", re.I),
    re.compile(r"indemnif(?:y|ication)\b.{0,200}?\bunlimited\b", re.I),
)
_MEDIUM = (
    re.compile(r"\b(?:ninety|sixty|forty[- ]five)\s{0,20}\(?(?:\d{1,6})?\)?\s{0,20}days?\b|\b(?:60|90|120)\s{1,20}days?\b", re.I),
    re.compile(r"\bwithout\s{1,20}limitation\b|\bunlimited\s{1,20}(?:number|scope|revisions)\b", re.I),
    re.compile(r"\bautomatic(?:ally)?\s{1,20}renew", re.I),
    re.compile(r"\bterminate\b.{0,60}\bany\s{1,20}time\b", re.I),
    re.compile(r"\bno\s{1,20}liability\s{1,20}cap\b", re.I),
)
_LOW = (
    re.compile(r"\bcommercially\s{1,20}reasonable\b|\breasonable\s{1,20}efforts\b", re.I),
    re.compile(r"\bpromptly\b|\bin a timely manner\b", re.I),
)
_PROTECTIVE = re.compile(
    r"\b(?:liability\s{1,20})?cap\b|\blimit(?:ation)?\s{1,20}of\s{1,20}liability\b|"
    r"\bliability\s{1,20}shall\s{1,20}not\s{1,20}exceed\b|\bmaximum\s{1,20}liability\b",
    re.I,
)


class TooManyClauses(ValueError):
    """One side of the comparison has more than MAX_CLAUSES clauses."""


def _normal(text: str) -> str:
    return " ".join(text.split()).casefold()


def _body_signature(text: str) -> str:
    text = _NUMBERED.sub(r"\2", text, count=1)
    return _normal(text)


def split_clauses(text: str) -> list[dict[str, str]]:
    """Split numbered clauses, or fall back to non-empty paragraphs."""
    text = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not text:
        return []

    clauses: list[dict[str, str]] = []
    current: list[str] = []
    current_id = ""
    saw_numbered = False
    for line in text.split("\n"):
        cleaned = line.strip()
        match = _NUMBERED.match(cleaned)
        if match:
            saw_numbered = True
            if current:
                clauses.append({"clause_id": current_id, "text": " ".join(current).strip()})
            current_id = match.group(1).rstrip(".")
            current = [cleaned]
        elif saw_numbered:
            if cleaned:
                current.append(cleaned)
        elif cleaned:
            current.append(cleaned)
        elif current:
            clauses.append({"clause_id": "", "text": " ".join(current).strip()})
            current = []

    if current:
        clauses.append({"clause_id": current_id, "text": " ".join(current).strip()})

    if not saw_numbered:
        return [c for c in clauses if c["text"]]
    return [c for c in clauses if c["text"]]


def risk_level(text: str) -> str | None:
    if any(pattern.search(text) for pattern in _HIGH):
        return "High"
    if any(pattern.search(text) for pattern in _MEDIUM):
        return "Medium"
    if any(pattern.search(text) for pattern in _LOW):
        return "Low"
    return None


def _key_terms(before: str, after: str) -> list[dict[str, str]]:
    left = [m.group(0).strip() for m in _AMOUNTS.finditer(before)]
    right = [m.group(0).strip() for m in _AMOUNTS.finditer(after)]
    terms = []
    for index in range(max(len(left), len(right))):
        old = left[index] if index < len(left) else "—"
        new = right[index] if index < len(right) else "—"
        if old.casefold() != new.casefold():
            terms.append({"before": old, "after": new})
    return terms


def _word_diff(before: str, after: str, budget: list[int] | None = None) -> list[dict[str, str]]:
    """Word-level diff. `budget` is a one-item list shared by the whole request."""
    old_tokens = re.findall(r"\s+|[^\s]+", before)
    new_tokens = re.findall(r"\s+|[^\s]+", after)
    cost = len(old_tokens) * len(new_tokens)
    too_big = len(old_tokens) > MAX_DIFF_TOKENS or len(new_tokens) > MAX_DIFF_TOKENS
    if budget is not None and not too_big:
        too_big = cost > budget[0]
        if not too_big:
            budget[0] -= cost
    if too_big:
        # Too big for a fine-grained diff: show the whole clause as replaced.
        fallback = []
        if before:
            fallback.append({"kind": "removed", "text": before})
        if after:
            fallback.append({"kind": "added", "text": after})
        return fallback
    chunks = []
    for tag, a1, a2, b1, b2 in SequenceMatcher(None, old_tokens, new_tokens, autojunk=False).get_opcodes():
        if tag in ("equal", "delete", "replace") and a1 != a2:
            chunks.append({"kind": "removed" if tag != "equal" else "same", "text": "".join(old_tokens[a1:a2])})
        if tag in ("insert", "replace") and b1 != b2:
            chunks.append({"kind": "added", "text": "".join(new_tokens[b1:b2])})
    return chunks


def _pair_clauses(old: list[dict], new: list[dict]):
    """Pair matching text first, then same headings / most similar clauses."""
    pairs: list[tuple[int | None, int | None, str]] = []
    old_free = set(range(len(old)))
    new_free = set(range(len(new)))

    # Sequence matching preserves unchanged clauses when an insertion shifts
    # their displayed numbers/positions; exact leftovers are true moves.
    old_signatures = [_body_signature(c["text"]) for c in old]
    new_signatures = [_body_signature(c["text"]) for c in new]
    for block in SequenceMatcher(None, old_signatures, new_signatures, autojunk=False).get_matching_blocks():
        for offset in range(block.size):
            oi, ni = block.a + offset, block.b + offset
            pairs.append((oi, ni, "unchanged"))
            old_free.discard(oi)
            new_free.discard(ni)
    for oi in sorted(tuple(old_free)):
        signature = old_signatures[oi]
        match = next((ni for ni in sorted(new_free) if new_signatures[ni] == signature), None)
        if match is not None:
            pairs.append((oi, match, "moved"))
            old_free.remove(oi)
            new_free.remove(match)

    # If clause numbers/labels agree, treat changed wording as a modification.
    for oi in sorted(tuple(old_free)):
        clause_id = old[oi]["clause_id"]
        if not clause_id:
            continue
        ni = next((n for n in sorted(new_free) if new[n]["clause_id"] == clause_id), None)
        if ni is not None:
            pairs.append((oi, ni, "modified"))
            old_free.remove(oi)
            new_free.remove(ni)

    # Greedy best similarity handles unnumbered clauses and renumbering.
    # Bounded by a work budget charged only for real comparisons; when it runs
    # out we stop and keep the pairs found so far (the rest stay removed/added).
    candidates = []
    budget = SIMILARITY_BUDGET
    matcher = SequenceMatcher(None)
    for ni in sorted(new_free):
        b = new_signatures[ni]
        if len(b) > MAX_SIMILARITY_CHARS:
            continue
        matcher.set_seq2(b)
        for oi in sorted(old_free):
            a = old_signatures[oi]
            if len(a) > MAX_SIMILARITY_CHARS:
                continue
            matcher.set_seq1(a)
            if matcher.real_quick_ratio() < SIMILARITY_THRESHOLD:
                continue
            budget -= len(a)  # quick_ratio walks `a`
            if matcher.quick_ratio() < SIMILARITY_THRESHOLD:
                continue
            budget -= len(a) * len(b)
            ratio = matcher.ratio()
            if ratio >= SIMILARITY_THRESHOLD:
                candidates.append((ratio, oi, ni))
        if budget <= 0:
            break
    for _, oi, ni in sorted(candidates, reverse=True):
        if oi in old_free and ni in new_free:
            pairs.append((oi, ni, "modified"))
            old_free.remove(oi)
            new_free.remove(ni)

    pairs.extend((oi, None, "removed") for oi in sorted(old_free))
    pairs.extend((None, ni, "added") for ni in sorted(new_free))
    return sorted(pairs, key=lambda p: (p[1] if p[1] is not None else 10**6,
                                        p[0] if p[0] is not None else 10**6))


_WEIGHTS = {None: 0, "Low": 1, "Medium": 2, "High": 5}


def _risk_delta(status: str, before: str, after: str, old_level, new_level):
    weights = {None: 0, "Low": 1, "Medium": 2, "High": 5}
    protection_removed = status == "removed" and bool(_PROTECTIVE.search(before))
    if protection_removed:
        return 5, "Protection removed"
    delta = weights[new_level] - weights[old_level]
    if status == "added":
        delta = weights[new_level]
    elif status == "removed":
        delta = -weights[old_level]
    return delta, "Risk increased" if delta > 0 else "Risk decreased" if delta < 0 else "No material risk change"


def _similarity(before: str, after: str) -> float:
    matcher = SequenceMatcher(None, _normal(before), _normal(after))
    if len(before) > MAX_SIMILARITY_CHARS or len(after) > MAX_SIMILARITY_CHARS:
        return round(matcher.quick_ratio(), 3)  # upper bound; ratio() would be quadratic
    return round(matcher.ratio(), 3)


def compare_contracts(v1: str, v2: str) -> dict:
    if not v1 or not v1.strip() or not v2 or not v2.strip():
        raise ValueError("Both contract versions are required.")
    old = split_clauses(v1)
    new = split_clauses(v2)
    if len(old) > MAX_CLAUSES or len(new) > MAX_CLAUSES:
        raise TooManyClauses(f"More than {MAX_CLAUSES} clauses in one version.")
    old_levels = [risk_level(c["text"]) for c in old]  # computed once per clause
    new_levels = [risk_level(c["text"]) for c in new]
    diff_budget = [DIFF_BUDGET]
    changes = []
    total_delta = 0
    for oi, ni, status in _pair_clauses(old, new):
        before = old[oi]["text"] if oi is not None else ""
        after = new[ni]["text"] if ni is not None else ""
        old_level = old_levels[oi] if oi is not None else None
        new_level = new_levels[ni] if ni is not None else None
        delta, risk_change = _risk_delta(status, before, after, old_level, new_level)
        total_delta += delta
        changes.append({
            "status": status,
            "before_text": before,
            "after_text": after,
            "before_risk": old_level,
            "after_risk": new_level,
            "risk_change": risk_change,
            "risk_delta": delta,
            "key_terms": _key_terms(before, after),
            "word_diff": _word_diff(before, after, diff_budget),
            "similarity": _similarity(before, after) if before and after else 0.0,
        })

    counts = {key: sum(1 for item in changes if item["status"] == key)
              for key in ("added", "removed", "modified", "moved", "unchanged")}
    if not any(counts[k] for k in ("added", "removed", "modified", "moved")):
        verdict = "No changes"
    elif total_delta > 0:
        verdict = "Riskier"
    elif total_delta < 0:
        verdict = "Safer"
    else:
        verdict = "No material risk change"
    return {
        "verdict": verdict,
        "risk_score_before": sum(_WEIGHTS[level] for level in old_levels),
        "risk_score_after": sum(_WEIGHTS[level] for level in new_levels),
        "risk_delta": total_delta,
        "summary": counts,
        "changes": changes,
        "disclaimer": DISCLAIMER,
    }
