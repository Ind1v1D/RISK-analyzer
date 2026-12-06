"""Rule-based comparison of two contract versions.

The comparison is intentionally deterministic and keeps the original text in
the response. It highlights changed clauses and common commercial terms; it is
not a legal opinion. Everything here is plain Python (no AI call), so it is
free, instant and keeps working when the Gemini API is down.

Besides the raw diff, every change carries structured, translatable data for
the UI: `clause_ref` (number + title), `topic`, `explain` (a list of
{key, params}), `importance` and the position of the clause in the new text.
Formatting noise (print headers/footers with timestamps, page markers, bare
URLs) is classified as status "noise" and excluded from counts and the verdict.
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

# Contract-meaning numbers: durations, percentages and money. A difference in
# one of these is always a real change, never formatting noise.
_UNITS = (
    r"(?:%|percent|per\s?cent|(?:business\s)?days?|weeks?|months?|years?|hours?"
    r"|kzt|usd|eur|rub|tenge|dollars?|euros?"
    r"|дн(?:ей|я|ь)|день|недел[ьиюя]|месяц(?:а|ев)?|лет|года?|час(?:а|ов)?|тенге|руб(?:\.|лей|ля|ль)?"
    r"|күн|апта|ай|жыл|сағат|теңге)"
)
_AMOUNTS = re.compile(
    r"(?i)(?:[$€£₸₽]\s?\d[\d,]{0,15}(?:\.\d+)?"
    r"|\b\d[\d,]{0,15}(?:\.\d+)?\)?\s{0,5}" + _UNITS + r"(?!\w))"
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

# --------------------------------------------------------------------------
# Formatting noise: print headers/footers, page markers, bare URLs.
#
# These regexes only ever run on lines/clauses of at most NOISE_MAX_CHARS
# characters, so their cost is bounded no matter how large the document is.
# --------------------------------------------------------------------------
NOISE_MAX_CHARS = 160
_MAX_HEADER_WORDS = 8  # words left after removing dates/times/page markers/URLs
_MONTHS = (
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?"
    r"|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?"
    r"|январ[яь]|феврал[яь]|марта?|апрел[яь]|ма[йя]|июн[яь]|июл[яь]|августа?|сентябр[яь]"
    r"|октябр[яь]|ноябр[яь]|декабр[яь]|янв|фев|апр|авг|сент?|окт|нояб?|дек"
    r"|қаңтар|ақпан|наурыз|сәуір|мамыр|маусым|шілде|тамыз|қыркүйек|қазан|қараша|желтоқсан)\.?"
)
_YEAR_SUFFIX = r"(?:\s{0,3}(?:г\.|года|гг\.|ж\.|жыл(?:ғы)?)(?!\w))?"
_TIME = r"\b\d{1,2}:\d{2}(?::\d{2})?(?:\s{0,2}(?:[ap]\.?\s?m\.?)(?!\w))?"
_DATE_NUMERIC = r"\b\d{1,4}[./-]\d{1,2}[./-]\d{1,4}\b" + _YEAR_SUFFIX
_DATE_NAMED = (
    r"\b\d{1,2}\s{0,3}" + _MONTHS + r"(?!\w)(?:,?\s{0,3}\d{4}\b)?" + _YEAR_SUFFIX
    + r"|(?<!\w)" + _MONTHS + r"(?!\w)\s{0,3}\d{1,2}\b(?:,?\s{0,3}\d{4}\b)?"
)
_PAGE = (
    r"(?<!\w)(?:page|p\.|pg\.|стр\.?|страница|бет)\s{0,3}\d{1,4}(?:\s{0,3}(?:of|из|/)\s{0,3}\d{1,4})?\b"
    r"|\b\d{1,4}\s{0,2}-?\s{0,2}бет\b"
)
_URL = r"(?:https?://|www\.)\S+"
_FRACTION = r"\b\d{1,4}\s{0,2}/\s{0,2}\d{1,4}\b"
_NOISE_TOKENS = re.compile(
    "|".join((_URL, _PAGE, _DATE_NAMED, _DATE_NUMERIC, _TIME, _FRACTION)), re.I
)
# For lines that still contain words: dates are kept (they may be deadlines);
# only clock times, page markers, URLs and fractions are ignored.
_SOFT_NOISE_TOKENS = re.compile(
    "|".join((_URL, _PAGE, "(?P<date>" + _DATE_NAMED + "|" + _DATE_NUMERIC + ")", _TIME, _FRACTION)), re.I
)
_STARTS_WITH_DATE = re.compile(r"\s*(?:" + _DATE_NAMED + "|" + _DATE_NUMERIC + ")", re.I)
# A TIMESTAMP is a date with a clock time right next to it ("11/30/26, 10:31 PM",
# "30 ноября 2026 г. в 22:30", "2026-11-30T10:31", "10:31 PM, 11/30/26"). In a
# header-like line it is stripped as a whole, so headers printed on different
# days still match. A date on its own is kept (it may be a deadline).
_DATE_ANY = "(?:" + _DATE_NAMED + "|" + _DATE_NUMERIC + ")"
_CLOCK = r"(?<!\d)\d{1,2}:\d{2}(?::\d{2})?(?:\s{0,2}(?:[ap]\.?\s?m\.?)(?!\w))?"
_STAMP_SEP = r"(?:T|,?\s{1,3}(?:(?:at|в)\s{1,3})?|,)"
_TIMESTAMP = re.compile(
    r"\b\d{4}-\d{2}-\d{2}T" + _CLOCK  # ISO 8601: no word boundary before the T
    + "|" + _DATE_ANY + _STAMP_SEP + _CLOCK + "|" + _CLOCK + _STAMP_SEP + _DATE_ANY,
    re.I,
)
# Narrow companion rule: an ISO date glued to a file-name-like word
# ("ClauseCheck-report-2026-11-30", "export_2026-12-01") is stripped too, but
# only in a header-like line that also has a timestamp (browser print headers
# put the dated document title right after the timestamp).
_FILE_DATE = re.compile(r"(?<=[^\W\d_][-_])\d{4}-\d{2}-\d{2}(?!\d)")
# Words that make a line an obligation (a deadline, an effective date), never a print header.
_OBLIGATION_WORDS = {"due", "by", "until", "до"}
_OBLIGATION_STEMS = ("pay", "deliver", "deadline", "effectiv", "срок", "оплат", "постав", "вступа",
                     "мерзім", "төле", "жеткіз", "күшіне")
_OBLIGATION_PHRASE = re.compile(r"\bno\s+later\b|\bне\s+позднее\b", re.I)
# "Printed by Chrome", "Generated by ClauseCheck": authorship, not a deadline "by".
_AUTHOR_BY = re.compile(r"\b(?:printed|created|generated|exported|made|produced)\s{1,3}by\b", re.I)
_HAS_TIME = re.compile(_TIME, re.I)
_HAS_PAGE = re.compile(_PAGE + "|" + _URL, re.I)
_BARE_PAGE = re.compile(r"[-–—\s]*(?:\d{1,4}|\d{1,4}\s{0,3}(?:/|of|из)\s{0,3}\d{1,4})[-–—\s]*", re.I)
_WORD = re.compile(r"[^\W\d_]+")  # letters only

# --------------------------------------------------------------------------
# Topics and clause titles
# --------------------------------------------------------------------------
# Checked in order; the clause title wins over the body. Several entries reuse
# the risk regexes above (non-compete, automatic renewal, liability caps).
_TOPICS = (
    ("non_compete", (_HIGH[0], re.compile(r"non-?competition|неконкур|не\s(?:вправе\s)?конкурир|бәсекелес", re.I))),
    ("ip", (re.compile(
        r"intellectual\s{1,5}property|copyright|work\s{1,5}product|\blicen[cs]e|интеллектуальн|авторск|"
        r"исключительн\w{0,4}\s{1,5}прав|зияткерлік|авторлық", re.I),)),
    ("confidentiality", (re.compile(
        r"confidential|non-?disclosure|\bnda\b|конфиденциальн|коммерческ\w{0,4}\s{1,5}тайн|құпия", re.I),)),
    ("liability", (_PROTECTIVE, re.compile(
        r"liabilit|indemnif|damages|ответственност|возмещ|убытк|жауапкершілік|залал", re.I))),
    ("renewal", (_MEDIUM[2], re.compile(r"\brenew|пролонг|продлен|ұзарт", re.I))),
    ("termination", (re.compile(
        r"terminat|cancel|расторж|прекращ|бұзу|тоқтат", re.I),)),
    ("fees", (_HIGH[1], re.compile(
        r"late\s{1,5}fee|penalt|interest\s{1,5}(?:rate|of|at)|expenses?|\bcosts?\b|неустойк|штраф|пен[яи]\b|расход|"
        r"айыппұл|өсімпұл|шығын", re.I))),
    ("payment", (re.compile(
        r"\bpay|invoice|compensation|оплат|плат[её]ж|вознагражд|\bсч[её]т|төле|ақы", re.I),)),
    ("revisions", (re.compile(r"revision|правк|доработ|түзет", re.I),)),
    ("governing_law", (re.compile(
        r"governing\s{1,5}law|jurisdiction|arbitration|disputes?\b|применим\w{0,4}\s{1,5}прав|подсудн|арбитраж|"
        r"\bспор|қолданылатын\s{1,5}құқық|\bдау", re.I),)),
)
_TOPIC_BODY_CHARS = 2_000
_HEADING = re.compile(r"\s*([^.:;!?]{1,60}?)\s*(?:([.:])(?:\s|$)|$)")


class TooManyClauses(ValueError):
    """One side of the comparison has more than MAX_CLAUSES clauses."""


def _normal(text: str) -> str:
    return " ".join(text.split()).casefold()


def _body_signature(text: str) -> str:
    text = _NUMBERED.sub(r"\2", text, count=1)
    return _normal(text)


def _prepare(text: str) -> str:
    """Normalised newlines, stripped. Idempotent; clause offsets refer to this text."""
    return text.replace("\r\n", "\n").replace("\r", "\n").strip()


# ------------------------------- noise ------------------------------------

def _residual_words(text: str) -> list[str]:
    """Words left once dates, times, page markers, URLs and numbers are removed."""
    return _WORD.findall(_NOISE_TOKENS.sub(" ", text))


def is_noise_line(text: str) -> bool:
    """A short line that is only a page marker, a bare URL or a date/time stamp."""
    text = text.strip()
    if not text or len(text) > NOISE_MAX_CHARS:
        return False
    if _BARE_PAGE.fullmatch(text) or re.fullmatch(_URL, text, re.I):
        return True
    return bool(_NOISE_TOKENS.search(text)) and not _residual_words(text)


def _has_obligation(text: str) -> bool:
    """Contains a deadline/obligation word (due, pay, deliver, by, until, срок, до, мерзім…)."""
    if _OBLIGATION_PHRASE.search(text):
        return True
    for word in _WORD.findall(_AUTHOR_BY.sub(" ", text).casefold()):
        if word in _OBLIGATION_WORDS or word.startswith(_OBLIGATION_STEMS):
            return True
    return False


def _starts_numbered_clause(text: str) -> bool:
    """'4. FEES. …' yes; '30 ноября 2026 г. …' / '30.11.2026 22:30' no (a date, not a clause number)."""
    return bool(_NUMBERED.match(text)) and not _STARTS_WITH_DATE.match(text)


def is_header_like(text: str) -> bool:
    """Short line that looks like a print header/footer rather than contract text.

    Either pure noise (see is_noise_line), or a line with a clock time, page
    marker or URL that is not a sentence (no closing period) and has only a
    few other words, e.g. "11/30/26, 10:31 PM ClauseCheck-report-2026-11-30".
    A date alone is not enough: dates in contract lines are often deadlines.
    Never header-like: the first line of a numbered clause ("4. FEES. … page 3"),
    or a line with an obligation word ("Payment is due by 5:00 PM …").
    """
    text = text.strip()
    if not text or len(text) > NOISE_MAX_CHARS:
        return False
    if is_noise_line(text):
        return True
    if text.endswith((".", ";")) or _starts_numbered_clause(text) or _has_obligation(text):
        return False
    if not (_HAS_TIME.search(text) or _TIMESTAMP.search(text) or _HAS_PAGE.search(text)):
        return False
    return len(_residual_words(text)) <= _MAX_HEADER_WORDS


def _noise_signature(text: str) -> str:
    """What must stay equal for two lines to count as the same header.

    Pure-noise lines ignore everything (dates included). Lines with real words
    ignore whole timestamps (date + clock time) and, next to one, a dated
    file name; other dates are kept verbatim, so "Effective 15 December" vs
    "15 January" is never noise. Times, page markers, URLs and fractions are
    ignored. Only called for header-like lines (no obligation words, not the
    first line of a numbered clause).
    """
    text = text.casefold()
    if not _residual_words(text):
        text = _NOISE_TOKENS.sub(" ", text)
        return " ".join(re.sub(r"[\W_]+", " ", re.sub(r"\d+", "#", text)).split())
    text, stamps = _TIMESTAMP.subn(" ", text)
    dates: list[str] = []
    if stamps:
        text = _FILE_DATE.sub(" ", text)
    else:
        # Without a timestamp a dated file name is a plain date: keep it.
        dates.extend(_FILE_DATE.findall(text))

    def keep_dates(match: re.Match) -> str:
        if match.group("date"):
            dates.append(" ".join(match.group(0).split()))
            return " § "
        return " "

    text = _SOFT_NOISE_TOKENS.sub(keep_dates, text)
    text = " ".join(re.sub(r"[\W_]+", " ", re.sub(r"\d+", "#", text)).split())
    return text + " | " + " | ".join(dates)


def is_noise_pair(before: str, after: str) -> bool:
    """Two short header-like lines that differ only in dates/times/page numbers.

    Digits in contract-meaning context (days, %, currency) are never noise.
    """
    if not (is_header_like(before) and is_header_like(after)):
        return False
    if _key_terms(before, after) or _has_obligation(before) or _has_obligation(after):
        return False
    return _noise_signature(before) == _noise_signature(after)


def _is_noise_change(status: str, before: str, after: str) -> bool:
    if status in ("added", "removed"):
        return is_noise_line(before or after)
    if status in ("modified", "moved"):
        return is_noise_pair(before, after)
    return False


# ------------------------------ splitting ---------------------------------

def split_clauses(text: str) -> list[dict]:
    """Split numbered clauses, or fall back to non-empty paragraphs.

    Each clause has `clause_id`, `text` and `start`/`end` offsets into
    `_prepare(text)`. Header-like lines (print headers, page markers) become
    clauses of their own instead of being glued into the clause they
    interrupt, so a changed timestamp can't turn a real clause into "modified".
    """
    text = _prepare(text)
    if not text:
        return []

    clauses: list[dict] = []
    current: list[tuple[int, int, str]] = []  # (start, end, cleaned line)
    current_id = ""
    saw_numbered = False

    def flush(clause_id: str) -> None:
        if current:
            clauses.append({
                "clause_id": clause_id,
                "text": " ".join(part for _, _, part in current).strip(),
                "start": current[0][0],
                "end": current[-1][1],
            })

    position = 0
    for line in text.split("\n"):
        line_start = position
        position += len(line) + 1
        cleaned = line.strip()
        start = line_start + (len(line) - len(line.lstrip()))
        end = start + len(cleaned)
        if cleaned and len(cleaned) <= NOISE_MAX_CHARS and is_header_like(cleaned):
            clauses.append({"clause_id": "", "text": cleaned, "start": start, "end": end})
            continue
        match = _NUMBERED.match(cleaned)
        if match:
            saw_numbered = True
            flush(current_id)
            current_id = match.group(1).rstrip(".")
            current = [(start, end, cleaned)]
        elif cleaned:
            current.append((start, end, cleaned))
        elif current and not saw_numbered:
            flush("")
            current = []

    flush(current_id)
    clauses.sort(key=lambda c: c["start"])
    return [c for c in clauses if c["text"]]


# ------------------------------ risk & terms ------------------------------

def risk_level(text: str) -> str | None:
    if any(pattern.search(text) for pattern in _HIGH):
        return "High"
    if any(pattern.search(text) for pattern in _MEDIUM):
        return "Medium"
    if any(pattern.search(text) for pattern in _LOW):
        return "Low"
    return None


def _amounts(text: str) -> list[str]:
    # "ninety (90) days" -> "90 days"; "$6,000," -> "$6,000" (sentence punctuation)
    return [" ".join(m.group(0).replace(")", " ").split()).rstrip(",.;:") for m in _AMOUNTS.finditer(text)]


def _key_terms(before: str, after: str) -> list[dict[str, str]]:
    left = _amounts(before)
    right = _amounts(after)
    terms = []
    for index in range(max(len(left), len(right))):
        old = left[index] if index < len(left) else "—"
        new = right[index] if index < len(right) else "—"
        if old.casefold() != new.casefold():
            terms.append({"before": old, "after": new})
    return terms


_DURATION = re.compile(r"^(\d[\d,]{0,15}(?:\.\d+)?)\s*(.+)$")
_DURATION_UNITS = (
    ("business_day", re.compile(r"^business\s?days?$", re.I)),
    ("day", re.compile(r"^(?:days?|дн(?:ей|я|ь)|день|күн)$", re.I)),
    ("week", re.compile(r"^(?:weeks?|недел[ьиюя]|апта)$", re.I)),
    ("month", re.compile(r"^(?:months?|месяц(?:а|ев)?|ай)$", re.I)),
    ("year", re.compile(r"^(?:years?|лет|года?|жыл)$", re.I)),
    ("hour", re.compile(r"^(?:hours?|час(?:а|ов)?|сағат)$", re.I)),
)
# Direction-aware terms: for these topics a longer period is worse for the
# user (paid later / restricted for longer) and a shorter one is better.
_DURATION_KEYS = {
    "payment": ("payment_later", "payment_sooner"),
    "non_compete": ("restriction_longer", "restriction_shorter"),
}
_TERM_DELTA = 2  # same weight as a Medium risk


def _duration(term: str) -> tuple[float, str] | None:
    """'90 days' -> (90.0, 'day'); None for money, percentages and '—'."""
    match = _DURATION.match(term.strip())
    if not match:
        return None
    unit = next((name for name, pattern in _DURATION_UNITS if pattern.match(match.group(2).strip())), None)
    if unit is None:
        return None
    return float(match.group(1).replace(",", "")), unit


def term_directions(topic_name: str, terms: list[dict]) -> list[dict]:
    """[{key, before, after, sign}] for duration changes whose direction matters.

    Only like is compared with like: "30 days" vs "90 days", never days vs months.
    """
    keys = _DURATION_KEYS.get(topic_name)
    if not keys:
        return []
    found = []
    for term in terms:
        old, new = _duration(term["before"]), _duration(term["after"])
        if not old or not new or old[1] != new[1] or old[0] == new[0]:
            continue
        sign = 1 if new[0] > old[0] else -1
        found.append({"key": keys[0] if sign > 0 else keys[1],
                      "before": term["before"], "after": term["after"], "sign": sign})
    return found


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


TITLE_SIMILARITY = 0.6  # titles at least this similar may still be the same clause
TITLE_OVERRIDE_RATIO = 0.8  # bodies this similar pair even when the titles differ
MAX_NUMBER_CANDIDATES = 5  # title checks per clause in the same-number pass


def _clause_title(text: str) -> str:
    """Normalised heading title ("compensation"), or "" when there is none."""
    head = text[:200]
    match = _NUMBERED.match(head)
    return _normal(_heading(match.group(2) if match else head))


def _titles_conflict(a: str, b: str) -> bool:
    """Both clauses have a title and the titles are clearly different."""
    if not a or not b or a == b:
        return False
    matcher = SequenceMatcher(None, a, b)  # titles are <= 60 chars
    if matcher.real_quick_ratio() < TITLE_SIMILARITY or matcher.quick_ratio() < TITLE_SIMILARITY:
        return True  # cheap upper bounds already rule it out
    return matcher.ratio() < TITLE_SIMILARITY


def _pair_clauses(old: list[dict], new: list[dict]):
    """Pair identical text first, then moves, same titles, same numbers, most similar clauses."""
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
    by_signature: dict[str, list[int]] = {}
    for ni in sorted(new_free):
        by_signature.setdefault(new_signatures[ni], []).append(ni)
    for oi in sorted(tuple(old_free)):
        same_text = by_signature.get(old_signatures[oi])
        if same_text:
            match = same_text.pop(0)  # first free one, in document order
            pairs.append((oi, match, "moved"))
            old_free.remove(oi)
            new_free.remove(match)

    # Same heading title -> the same clause, reworded (e.g. "3. COMPENSATION"
    # renumbered to "4. COMPENSATION"). Titles go before numbers: after an
    # insertion, equal numbers usually point at different clauses.
    old_titles = [_clause_title(c["text"]) for c in old]
    new_titles = [_clause_title(c["text"]) for c in new]
    by_title: dict[str, list[int]] = {}
    for ni in sorted(new_free):
        if new_titles[ni]:
            by_title.setdefault(new_titles[ni], []).append(ni)
    for oi in sorted(tuple(old_free)):
        candidates_for_title = by_title.get(old_titles[oi]) if old_titles[oi] else None
        if candidates_for_title:
            ni = candidates_for_title.pop(0)  # same title twice: pair in order
            pairs.append((oi, ni, "modified"))
            old_free.remove(oi)
            new_free.remove(ni)

    # If clause numbers/labels agree, treat changed wording as a modification,
    # unless both clauses have clearly different titles. Indexed by number and
    # capped at MAX_NUMBER_CANDIDATES title checks per clause, so a document
    # where every clause is "1." stays linear.
    by_id: dict[str, list[int]] = {}
    for ni in sorted(new_free):
        if new[ni]["clause_id"]:
            by_id.setdefault(new[ni]["clause_id"], []).append(ni)
    for oi in sorted(tuple(old_free)):
        same_number = by_id.get(old[oi]["clause_id"]) if old[oi]["clause_id"] else None
        if not same_number:
            continue
        ni = next((n for n in same_number[:MAX_NUMBER_CANDIDATES]
                   if not _titles_conflict(old_titles[oi], new_titles[n])), None)
        if ni is not None:
            same_number.remove(ni)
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
            # The title check runs only after a budget-charged ratio(), so it
            # adds at most one short (<= 60 chars) comparison per charged pair.
            if ratio >= SIMILARITY_THRESHOLD and (
                ratio >= TITLE_OVERRIDE_RATIO or not _titles_conflict(old_titles[oi], new_titles[ni])
            ):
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


def _protection_lost(status: str, before: str, after: str) -> bool:
    """A liability cap / limitation that the new version no longer has."""
    if status == "removed":
        return bool(_PROTECTIVE.search(before))
    if status == "modified":
        return bool(_PROTECTIVE.search(before)) and not _PROTECTIVE.search(after)
    return False


def _risk_delta(status: str, before: str, after: str, old_level, new_level):
    weights = _WEIGHTS
    if _protection_lost(status, before, after):
        return max(5, weights[new_level] - weights[old_level]), "Protection removed"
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


# ------------------------- plain-language metadata ------------------------

def _heading(rest: str) -> str:
    """'PAYMENT. Client shall…' -> 'PAYMENT'; '' when there is no clear heading."""
    match = _HEADING.match(rest)
    if not match:
        return ""
    candidate = match.group(1).strip()
    if not any(ch.isalpha() for ch in candidate):
        return ""
    words = candidate.split()
    if candidate.upper() == candidate:
        return candidate  # "PAYMENT", "LIMITATION OF LIABILITY"
    if len(words) <= 5 and all(w[0].isupper() for w in words if len(w) > 3 and w[0].isalpha()):
        return candidate  # "Payment Terms"
    if match.group(2) == ":" and len(words) <= 4:
        return candidate  # "Payment terms: …"
    return ""


def clause_ref(text: str) -> dict[str, str]:
    """{number, title} of a clause; title falls back to the first ~8 words."""
    head = text[:200]
    match = _NUMBERED.match(head)
    number, rest = (match.group(1).rstrip("."), match.group(2)) if match else ("", head)
    title = _heading(rest)
    if not title:
        words = rest.split()
        title = " ".join(words[:8]) + ("…" if len(words) > 8 else "")
    return {"number": number, "title": title}


def _topic_of(text: str) -> str | None:
    if not text:
        return None
    head = text[:200]
    match = _NUMBERED.match(head)
    title = _heading(match.group(2) if match else head)
    for part in (title, text[:_TOPIC_BODY_CHARS]):
        if not part:
            continue
        for topic, patterns in _TOPICS:
            if any(pattern.search(part) for pattern in patterns):
                return topic
    return None


def topic(before: str, after: str) -> str:
    """One of the _TOPICS keys, or "other"."""
    return _topic_of(after) or _topic_of(before) or "other"


def _level(level: str | None) -> str:
    return level or "None"


def _explain(status, before, after, old_level, new_level, risk_change, terms, old_id, new_id, directions=()):
    items: list[dict] = []
    directed = {(d["before"], d["after"]): d["key"] for d in directions}
    protection_lost = risk_change == "Protection removed"
    if status == "moved":
        items.append({"key": "moved", "params": {"from_ref": old_id, "to_ref": new_id}})
    elif status == "added":
        if new_level:
            items.append({"key": "risky_clause_added", "params": {"level": new_level}})
        else:
            items.append({"key": "clause_added", "params": {}})
        if _PROTECTIVE.search(after):
            items.append({"key": "protection_added", "params": {}})
    elif status == "removed":
        if protection_lost:
            items.append({"key": "protection_removed", "params": {}})
        elif old_level:
            items.append({"key": "risky_clause_removed", "params": {"level": old_level}})
        else:
            items.append({"key": "clause_removed", "params": {}})
    elif status == "modified":
        if protection_lost:
            items.append({"key": "protection_removed", "params": {}})
        elif _PROTECTIVE.search(after) and not _PROTECTIVE.search(before):
            items.append({"key": "protection_added", "params": {}})
        for term in terms[:3]:
            key = directed.get((term["before"], term["after"]), "term_changed")
            items.append({"key": key, "params": {"before": term["before"], "after": term["after"]}})
        if old_level != new_level:
            key = "risk_up" if _WEIGHTS[new_level] > _WEIGHTS[old_level] else "risk_down"
            items.append({"key": key, "params": {"from": _level(old_level), "to": _level(new_level)}})
        if not items:
            items.append({"key": "wording_changed", "params": {}})
    return items


def _importance(status: str, delta: int, risk_change: str, new_level, terms) -> str:
    if status in ("unchanged", "noise"):
        return "low"
    if risk_change == "Protection removed" or abs(delta) >= 3 or (delta > 0 and new_level == "High"):
        return "high"
    if delta != 0 or terms or status in ("added", "removed"):
        return "medium"
    return "low"  # moved, or wording only


_IMPORTANCE_RANK = {"high": 0, "medium": 1, "low": 2}
_REAL = ("added", "removed", "modified", "moved")


def compare_contracts(v1: str, v2: str) -> dict:
    if not v1 or not v1.strip() or not v2 or not v2.strip():
        raise ValueError("Both contract versions are required.")
    new_text = _prepare(v2)
    old = split_clauses(v1)
    new = split_clauses(new_text)
    if len(old) > MAX_CLAUSES or len(new) > MAX_CLAUSES:
        raise TooManyClauses(f"More than {MAX_CLAUSES} clauses in one version.")
    old_levels = [risk_level(c["text"]) for c in old]  # computed once per clause
    new_levels = [risk_level(c["text"]) for c in new]
    pairs = _pair_clauses(old, new)
    # Anchors for removed clauses ignore moved clauses: their new position says
    # nothing about where the removed text used to be.
    old_to_new = {oi: ni for oi, ni, status in pairs
                  if oi is not None and ni is not None and status != "moved"}

    diff_budget = [DIFF_BUDGET]
    changes = []
    total_delta = 0
    for oi, ni, status in pairs:
        before = old[oi]["text"] if oi is not None else ""
        after = new[ni]["text"] if ni is not None else ""
        old_level = old_levels[oi] if oi is not None else None
        new_level = new_levels[ni] if ni is not None else None
        if status != "unchanged" and _is_noise_change(status, before, after):
            status = "noise"
        if status == "noise":
            delta, risk_change = 0, "No material risk change"
        else:
            delta, risk_change = _risk_delta(status, before, after, old_level, new_level)
        terms = _key_terms(before, after)
        topic_name = topic(before, after)
        directions = term_directions(topic_name, terms) if status == "modified" else []
        if delta == 0 and directions:
            # The risk level didn't move (e.g. the clause was already High),
            # but paying later / a longer restriction is still worse for the user.
            sign = sum(d["sign"] for d in directions)
            if sign:
                delta = _TERM_DELTA if sign > 0 else -_TERM_DELTA
                risk_change = "Risk increased" if sign > 0 else "Risk decreased"
        total_delta += delta

        # Where the clause sits in the new text. A removed clause is anchored
        # right after the nearest earlier clause that still exists.
        anchor = None
        if ni is not None:
            position = (ni, 0, 0)
        else:
            prev = next((old_to_new[j] for j in range(oi - 1, -1, -1) if j in old_to_new), None)
            anchor = new[prev]["end"] if prev is not None else 0
            position = (prev if prev is not None else -1, 1, oi)

        old_id = old[oi]["clause_id"] if oi is not None else ""
        new_id = new[ni]["clause_id"] if ni is not None else ""
        explain = [] if status in ("unchanged", "noise") else _explain(
            status, before, after, old_level, new_level, risk_change, terms, old_id, new_id, directions)
        changes.append({
            "status": status,
            "before_text": before,
            "after_text": after,
            "before_risk": old_level,
            "after_risk": new_level,
            "risk_change": risk_change,
            "risk_delta": delta,
            "key_terms": terms,
            "word_diff": _word_diff(before, after, diff_budget),
            "similarity": _similarity(before, after) if before and after else 0.0,
            "clause_ref": clause_ref(after or before),
            "topic": topic_name,
            "explain": explain,
            "importance": _importance(status, delta, risk_change, new_level, terms),
            "after_start": new[ni]["start"] if ni is not None else None,
            "after_end": new[ni]["end"] if ni is not None else None,
            "anchor": anchor,
            "_position": position,
        })

    # Document order first, then: real changes by importance, unchanged, noise.
    changes.sort(key=lambda c: c["_position"])
    for order, change in enumerate(changes):
        change["order"] = order
        del change["_position"]
    group = {"unchanged": 1, "noise": 2}
    changes.sort(key=lambda c: (group.get(c["status"], 0), _IMPORTANCE_RANK[c["importance"]], c["order"]))

    counts = {key: sum(1 for item in changes if item["status"] == key)
              for key in ("added", "removed", "modified", "moved", "unchanged")}
    noise_count = sum(1 for item in changes if item["status"] == "noise")
    real = [item for item in changes if item["status"] in _REAL]
    if not real:
        verdict = "No changes"
    elif total_delta > 0:
        verdict = "Riskier"
    elif total_delta < 0:
        verdict = "Safer"
    else:
        verdict = "No material risk change"
    topics_changed = []
    for item in real:
        if item["topic"] not in topics_changed:
            topics_changed.append(item["topic"])
    protections_removed = sum(1 for item in real if item["risk_change"] == "Protection removed")
    conclusion = {
        "verdict": verdict,
        "highlights": list(range(min(3, len(real)))),  # real changes come first, most important first
        "counts": {key: counts[key] for key in _REAL},
        "unchanged": counts["unchanged"],
        "noise_count": noise_count,
        "topics_changed": topics_changed,
        "riskier": sum(1 for item in real if item["risk_delta"] > 0 and item["risk_change"] != "Protection removed"),
        "safer": sum(1 for item in real if item["risk_delta"] < 0),
        "protections_removed": protections_removed,
    }
    return {
        "verdict": verdict,
        "risk_score_before": sum(_WEIGHTS[level] for level in old_levels),
        "risk_score_after": sum(_WEIGHTS[level] for level in new_levels),
        "risk_delta": total_delta,
        "summary": {**counts, "noise": noise_count},
        "conclusion": conclusion,
        "changes": changes,
        "new_text": new_text,
        "disclaimer": DISCLAIMER,
    }
