"""Automated recall evaluation against reference set v2 (repays tech debt TD-2).

Runs the real analysis pipeline (analysis.analyze_contract) on the contracts in
samples/reference/ and compares the returned flags with the answer key
(samples/reference/reference.json): recall of the planted risky clauses,
agreement of the risk level, use of "Low", false flags on fair boilerplate and
stability between runs.

Usage (from backend/):
    python -m scripts.recall_eval --runs 2 --lang en --out ../docs/eval
    python -m scripts.recall_eval --contracts c1 c2 c3 --label baseline-tuning --out ../docs/eval

The key comes from backend/.env (GEMINI_API_KEY); it is never printed or
written to the reports.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REFERENCE = REPO_ROOT / "samples" / "reference" / "reference.json"

MATCH_THRESHOLD = 0.5   # share of the shorter text that must overlap
MIN_FLAG_CHARS = 10     # a tiny flag must not "fully contain-match" anything
LEVELS = ("High", "Medium", "Low")
LEVEL_RANK = {"High": 0, "Medium": 1, "Low": 2}


# ---------------------------------------------------------------- matching

def normalize(text: str) -> str:
    """Lower-case and collapse all whitespace runs to single spaces."""
    return " ".join(text.lower().split())


def overlap_score(flag_text: str, excerpt: str) -> float:
    """Longest common substring divided by the length of the shorter text (0..1)."""
    a, b = normalize(flag_text), normalize(excerpt)
    if not a or not b or len(a) < MIN_FLAG_CHARS:
        return 0.0
    if a in b or b in a:
        return 1.0
    m = SequenceMatcher(None, a, b, autojunk=False).find_longest_match(0, len(a), 0, len(b))
    return m.size / min(len(a), len(b))


def match_flags(flags: list[dict], items: list[dict], threshold: float = MATCH_THRESHOLD) -> list[dict]:
    """Greedy one-to-one assignment of flags to reference items by best overlap.

    Returns [{"flag": index, "item": item id, "score": float}], best first. Each
    flag matches at most one item and each item at most one flag.
    """
    pairs = []
    for fi, flag in enumerate(flags):
        for item in items:
            score = overlap_score(flag.get("clause_text", ""), item["excerpt"])
            if score >= threshold:
                pairs.append((score, fi, item["id"]))
    pairs.sort(key=lambda p: (-p[0], p[1], p[2]))
    used_flags: set[int] = set()
    used_items: set[str] = set()
    matches = []
    for score, fi, item_id in pairs:
        if fi in used_flags or item_id in used_items:
            continue
        used_flags.add(fi)
        used_items.add(item_id)
        matches.append({"flag": fi, "item": item_id, "score": round(score, 3)})
    return matches


# ----------------------------------------------------------------- metrics

def _ratio(num: int, den: int) -> float | None:
    return num / den if den else None


def compute_metrics(ref: dict, records: list[dict], contract_ids: list[str]) -> dict:
    """Aggregate metrics over `records` restricted to `contract_ids`.

    A record is {"contract", "run", "flags", "matches", "error"}. Records with an
    error are skipped (they count in "errors" only). Counts are summed over runs.
    """
    items = {it["id"]: it for it in ref["items"]}
    recs = [r for r in records if r["contract"] in contract_ids]
    ok = [r for r in recs if not r.get("error")]

    risky_total = found = 0
    by_level = {lv: {"total": 0, "found": 0} for lv in LEVELS}
    exact = within_one = 0
    low_flags = total_flags = unmatched = 0
    neg_total = neg_flagged = 0
    mismatches: dict[tuple[str, str, str], int] = {}

    for r in ok:
        risky_here = [it for it in ref["items"] if it["contract"] == r["contract"] and it["kind"] == "risky"]
        negs_here = [it for it in ref["items"] if it["contract"] == r["contract"] and it["kind"] == "negative"]
        matched = {m["item"]: m for m in r["matches"]}
        matched_flags = {m["flag"] for m in r["matches"]}
        total_flags += len(r["flags"])
        low_flags += sum(1 for f in r["flags"] if f.get("risk_level") == "Low")
        unmatched += sum(1 for i in range(len(r["flags"])) if i not in matched_flags)
        for it in risky_here:
            risky_total += 1
            by_level[it["level"]]["total"] += 1
            m = matched.get(it["id"])
            if not m:
                continue
            found += 1
            by_level[it["level"]]["found"] += 1
            got = r["flags"][m["flag"]]["risk_level"]
            dist = abs(LEVEL_RANK[got] - LEVEL_RANK[it["level"]])
            exact += dist == 0
            within_one += dist <= 1
            if dist:
                key = (it["id"], it["level"], got)
                mismatches[key] = mismatches.get(key, 0) + 1
        for it in negs_here:
            neg_total += 1
            neg_flagged += it["id"] in matched

    return {
        "contracts": contract_ids,
        "runs_ok": len(ok),
        "errors": len(recs) - len(ok),
        "risky_total": risky_total,
        "found": found,
        "recall": _ratio(found, risky_total),
        "recall_by_level": {
            lv: {**v, "recall": _ratio(v["found"], v["total"])} for lv, v in by_level.items()
        },
        "level_exact": _ratio(exact, found),
        "level_within_one": _ratio(within_one, found),
        "level_exact_count": exact,
        "level_within_one_count": within_one,
        "flags_total": total_flags,
        "low_flags": low_flags,
        "unmatched_flags": unmatched,
        "negatives_total": neg_total,
        "negatives_flagged": neg_flagged,
        "false_positive_rate": _ratio(neg_flagged, neg_total),
        "level_mismatches": [
            {"item": k[0], "expected": k[1], "got": k[2], "count": n,
             "type": items[k[0]]["type"]}
            for k, n in sorted(mismatches.items())
        ],
    }


def stability(records: list[dict], contract_ids: list[str]) -> dict:
    """Share of contracts whose runs found the same items with the same levels."""
    per_contract = {}
    for cid in contract_ids:
        sigs = []
        for r in records:
            if r["contract"] != cid or r.get("error"):
                continue
            sigs.append(frozenset(
                (m["item"], r["flags"][m["flag"]]["risk_level"]) for m in r["matches"]
            ))
        if len(sigs) >= 2:
            per_contract[cid] = len(set(sigs)) == 1
    stable = sum(per_contract.values())
    return {
        "per_contract": per_contract,
        "stable": stable,
        "compared": len(per_contract),
        "rate": _ratio(stable, len(per_contract)),
    }


def missed_items(ref: dict, records: list[dict]) -> list[dict]:
    """Risky items missed in at least one run, with how many runs missed them."""
    out = []
    for it in ref["items"]:
        if it["kind"] != "risky":
            continue
        runs = [r for r in records if r["contract"] == it["contract"] and not r.get("error")]
        missed = sum(1 for r in runs if it["id"] not in {m["item"] for m in r["matches"]})
        if missed:
            out.append({"id": it["id"], "level": it["level"], "type": it["type"],
                        "missed_runs": missed, "runs": len(runs), "excerpt": it["excerpt"]})
    return out


def flagged_negatives(ref: dict, records: list[dict]) -> list[dict]:
    items = {it["id"]: it for it in ref["items"]}
    counts: dict[str, int] = {}
    for r in records:
        if r.get("error"):
            continue
        for m in r["matches"]:
            if items[m["item"]]["kind"] == "negative":
                counts[m["item"]] = counts.get(m["item"], 0) + 1
    return [{"id": i, "runs_flagged": n, "excerpt": items[i]["excerpt"]} for i, n in sorted(counts.items())]


def build_summary(ref: dict, records: list[dict]) -> dict:
    """All metrics for the whole set, each split and each contract."""
    all_ids = list(ref["contracts"])
    summary = {
        "all": compute_metrics(ref, records, all_ids),
        "splits": {name: compute_metrics(ref, records, ids) for name, ids in ref["splits"].items()},
        "contracts": {cid: compute_metrics(ref, records, [cid]) for cid in all_ids},
        "stability": stability(records, all_ids),
        "missed": missed_items(ref, records),
        "negatives_flagged": flagged_negatives(ref, records),
    }
    return summary


# ------------------------------------------------------------------ report

def _pct(x: float | None) -> str:
    return "n/a" if x is None else f"{x * 100:.0f}%"


def _short(text: str, n: int = 90) -> str:
    text = " ".join(text.split())
    return text if len(text) <= n else text[: n - 1] + "…"


def render_markdown(ref: dict, records: list[dict], summary: dict, meta: dict) -> str:
    L = []
    L.append(f"# Recall evaluation, reference set {ref['version']}")
    L.append("")
    if meta.get("label"):
        L.append(f"- Label: {meta['label']}")
    L.append(f"- Run at: {meta['timestamp']}")
    L.append(f"- Contracts evaluated: {', '.join(meta.get('contracts') or list(ref['contracts']))}")
    L.append(f"- Model: `{meta['model']}`, explanation language: `{meta['lang']}`, runs per contract: {meta['runs']}")
    L.append(f"- Answer key status: {ref['status']}")
    L.append(f"- Rubric: {ref.get('rubric', 'backend/prompts.py rule 3')}")
    L.append("")
    L.append("## Headline")
    L.append("")
    L.append("| Scope | Recall | High | Medium | Low | Exact level | Within one | Low flags | Negatives flagged | Unmatched flags |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")

    def row(name: str, m: dict) -> str:
        bl = m["recall_by_level"]
        cell = lambda lv: f"{_pct(bl[lv]['recall'])} ({bl[lv]['found']}/{bl[lv]['total']})"  # noqa: E731
        return (
            f"| {name} | {_pct(m['recall'])} ({m['found']}/{m['risky_total']}) | {cell('High')} | "
            f"{cell('Medium')} | {cell('Low')} | {_pct(m['level_exact'])} | {_pct(m['level_within_one'])} | "
            f"{m['low_flags']}/{m['flags_total']} | {m['negatives_flagged']}/{m['negatives_total']} "
            f"({_pct(m['false_positive_rate'])}) | {m['unmatched_flags']} |"
        )

    has_items = lambda m: m["risky_total"] + m["negatives_total"] > 0  # noqa: E731
    if has_items(summary["all"]):
        L.append(row("all", summary["all"]))
    for name, m in summary["splits"].items():
        if has_items(m):
            L.append(row(f"{name} ({', '.join(m['contracts'])})", m))
    L.append("")
    L.append("## Per contract")
    L.append("")
    L.append("| Contract | Recall | Exact level | Low flags | Negatives flagged | Unmatched flags | Errors | Stable |")
    L.append("|---|---|---|---|---|---|---|---|")
    st = summary["stability"]["per_contract"]
    for cid, m in summary["contracts"].items():
        stable = "n/a" if cid not in st else ("yes" if st[cid] else "NO")
        L.append(
            f"| {cid} {ref['contracts'][cid]} | {_pct(m['recall'])} ({m['found']}/{m['risky_total']}) | "
            f"{_pct(m['level_exact'])} | {m['low_flags']}/{m['flags_total']} | "
            f"{m['negatives_flagged']}/{m['negatives_total']} | {m['unmatched_flags']} | {m['errors']} | {stable} |"
        )
    s = summary["stability"]
    L.append("")
    L.append(f"Stability across runs: {s['stable']}/{s['compared']} contracts gave the same found set and levels "
             f"({_pct(s['rate'])}).")
    L.append("")
    L.append("## Missed risky items")
    L.append("")
    if summary["missed"]:
        L.append("| Item | Level | Type | Missed in | Excerpt |")
        L.append("|---|---|---|---|---|")
        for m in summary["missed"]:
            L.append(f"| {m['id']} | {m['level']} | {m['type']} | {m['missed_runs']}/{m['runs']} runs | {_short(m['excerpt'])} |")
    else:
        L.append("None.")
    L.append("")
    L.append("## Level mismatches (expected → got)")
    L.append("")
    mism = summary["all"]["level_mismatches"]
    if mism:
        L.append("| Item | Type | Expected → got | Runs |")
        L.append("|---|---|---|---|")
        for m in mism:
            L.append(f"| {m['item']} | {m['type']} | {m['expected']} → {m['got']} | {m['count']} |")
    else:
        L.append("None.")
    L.append("")
    L.append("## Fair clauses flagged (false positives)")
    L.append("")
    if summary["negatives_flagged"]:
        L.append("| Item | Runs flagged | Excerpt |")
        L.append("|---|---|---|")
        for n in summary["negatives_flagged"]:
            L.append(f"| {n['id']} | {n['runs_flagged']} | {_short(n['excerpt'])} |")
    else:
        L.append("None.")
    L.append("")
    L.append("## Unmatched flags (informational)")
    L.append("")
    L.append("Flags that match no reference item. The model may have found real issues the key does not mark.")
    L.append("")
    seen = set()
    rows = []
    for r in records:
        if r.get("error"):
            continue
        matched = {m["flag"] for m in r["matches"]}
        for i, f in enumerate(r["flags"]):
            key = (r["contract"], normalize(f["clause_text"]))
            if i in matched or key in seen:
                continue
            seen.add(key)
            rows.append(f"| {r['contract']} | {f['risk_level']} | {_short(f['clause_text'], 110)} |")
    if rows:
        L.append("| Contract | Level | Clause |")
        L.append("|---|---|---|")
        L.extend(rows)
    else:
        L.append("None.")
    errs = [r for r in records if r.get("error")]
    if errs:
        L.append("")
        L.append("## Errors")
        L.append("")
        for r in errs:
            L.append(f"- {r['contract']} run {r['run']}: {r['error']}")
    L.append("")
    return "\n".join(L)


# ------------------------------------------------------------------ runner

class QuotaExhausted(RuntimeError):
    """The Gemini quota is used up (HTTP 429): more calls would only fail, so stop the run."""


class ApiKeyError(RuntimeError):
    """The API key is missing or rejected (TD-19): every call would fail, so stop the run."""


def load_reference(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def run_evaluation(ref: dict, ref_dir: Path, runs: int, lang: str, delay: float,
                   contract_ids: list[str] | None = None, analyze=None) -> list[dict]:
    """Call the analysis for every contract and run, sequentially. Errors are recorded."""
    if analyze is None:
        import analysis  # imported lazily: loads backend/.env
        analyze = analysis.analyze_contract
    records = []
    for cid in contract_ids or list(ref["contracts"]):
        text = (ref_dir / ref["contracts"][cid]).read_text(encoding="utf-8")
        items = [it for it in ref["items"] if it["contract"] == cid]
        for run in range(1, runs + 1):
            flags, error = None, None
            for attempt in (1, 2):
                try:
                    _summary, result = analyze(text, lang)
                    flags = [{"clause_text": f.clause_text, "risk_level": f.risk_level,
                              "explanation": f.explanation} for f in result]
                    error = None
                    break
                except Exception as exc:  # noqa: BLE001 - recorded, never fatal
                    if getattr(exc, "reason", None) in ("invalid_api_key", "missing_api_key"):
                        raise ApiKeyError(f"{cid} run {run}: {exc}") from exc
                    if getattr(exc, "status", None) == 429:
                        raise QuotaExhausted(f"{cid} run {run}: {exc}") from exc
                    error = f"{type(exc).__name__}: {exc}"
                    print(f"  {cid} run {run} attempt {attempt} failed: {error}", file=sys.stderr)
                    time.sleep(delay * 2)
            rec = {"contract": cid, "run": run, "flags": flags or [], "error": error,
                   "matches": match_flags(flags, items) if flags else []}
            records.append(rec)
            print(f"{cid} run {run}: " + (f"ERROR {error}" if error else f"{len(rec['flags'])} flags, "
                  f"{len(rec['matches'])} matched"))
            time.sleep(delay)
    return records


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Recall evaluation on reference set v2")
    ap.add_argument("--runs", type=int, default=2, help="runs per contract")
    ap.add_argument("--lang", default="en", choices=["en", "ru", "kk"], help="explanation language")
    ap.add_argument("--out", default="../docs/eval", help="output directory")
    ap.add_argument("--reference", default=str(DEFAULT_REFERENCE), help="path to reference.json")
    ap.add_argument("--contracts", nargs="*", help="only these contract ids (default: all)")
    ap.add_argument("--label", help='free-text label for the report header, e.g. "held-out", "post-calibration"')
    ap.add_argument("--delay", type=float, default=3.0, help="seconds between API calls")
    args = ap.parse_args(argv)

    ref_path = Path(args.reference)
    ref = load_reference(ref_path)
    try:
        records = run_evaluation(ref, ref_path.parent, args.runs, args.lang, args.delay, args.contracts)
    except QuotaExhausted as exc:
        print(f"Stopped, no report written: Gemini quota exhausted ({exc}). "
              "Retry later or set GEMINI_MODEL to a model with free quota.", file=sys.stderr)
        return 2
    except ApiKeyError as exc:
        print(f"Stopped, no report written: the Gemini API key is missing or was rejected ({exc}). "
              "Check GEMINI_API_KEY in backend/.env.", file=sys.stderr)
        return 2

    import analysis
    now = datetime.now()
    meta = {"timestamp": now.strftime("%Y-%m-%d %H:%M:%S"), "model": analysis.MODEL,
            "lang": args.lang, "runs": args.runs, "reference_version": ref["version"],
            "contracts": list(args.contracts or ref["contracts"]), "label": args.label}
    summary = build_summary(ref, records)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    stamp = now.strftime("%Y%m%d-%H%M%S")
    (out / f"recall-{stamp}.json").write_text(
        json.dumps({"meta": meta, "summary": summary, "records": records}, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8")
    (out / f"recall-{stamp}.md").write_text(render_markdown(ref, records, summary, meta), encoding="utf-8")
    a = summary["all"]
    print(f"recall {_pct(a['recall'])} ({a['found']}/{a['risky_total']}), exact level {_pct(a['level_exact'])}, "
          f"Low flags {a['low_flags']}, negatives flagged {a['negatives_flagged']}/{a['negatives_total']}")
    print(f"wrote {out / ('recall-' + stamp + '.md')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
