"""Tests for the recall evaluation script and the reference set v2 (no API calls)."""

import json
from collections import Counter
from pathlib import Path

import pytest

from scripts import recall_eval as ev

REF_DIR = Path(__file__).resolve().parents[2] / "samples" / "reference"
COMMON_TYPES = {
    "unlimited_liability", "auto_renewal", "hidden_fees", "one_sided_termination", "long_payment",
    "non_compete", "ip_transfer", "unilateral_changes", "vague_terms", "waiver",
}


@pytest.fixture(scope="module")
def reference():
    return json.loads((REF_DIR / "reference.json").read_text(encoding="utf-8"))


# ---- reference set integrity -------------------------------------------------

def test_every_excerpt_is_verbatim_substring(reference):
    texts = {c: (REF_DIR / f).read_text(encoding="utf-8") for c, f in reference["contracts"].items()}
    for it in reference["items"]:
        assert it["excerpt"] in texts[it["contract"]], it["id"]


def test_reference_shape_and_counts(reference):
    items = reference["items"]
    ids = [it["id"] for it in items]
    assert len(ids) == len(set(ids))
    risky = [it for it in items if it["kind"] == "risky"]
    neg = [it for it in items if it["kind"] == "negative"]
    assert 36 <= len(risky) <= 40
    assert len(neg) >= 15
    assert all(it["level"] in ev.LEVELS for it in risky)
    split_ids = [c for v in reference["splits"].values() for c in v]
    assert sorted(split_ids) == sorted(reference["contracts"])
    for cid in reference["contracts"]:
        n = sum(1 for it in risky if it["contract"] == cid)
        assert 7 <= n <= 8, cid
        assert sum(1 for it in neg if it["contract"] == cid) >= 3, cid


def test_each_risk_type_appears_at_least_twice(reference):
    counts = Counter(it["type"] for it in reference["items"] if it["kind"] == "risky")
    assert set(counts) <= COMMON_TYPES
    for t in COMMON_TYPES:
        assert counts[t] >= 2, t


def test_items_do_not_overlap_each_other(reference):
    """Two marked items in one contract must not match the same flag text."""
    by_contract = {}
    for it in reference["items"]:
        by_contract.setdefault(it["contract"], []).append(it)
    for items in by_contract.values():
        for i, a in enumerate(items):
            for b in items[i + 1:]:
                assert ev.overlap_score(a["excerpt"], b["excerpt"]) < ev.MATCH_THRESHOLD, (a["id"], b["id"])


# ---- matching ----------------------------------------------------------------

def test_normalize_whitespace_and_case():
    assert ev.normalize("  Hello\n  WORLD\t x ") == "hello world x"


def test_full_containment_either_way_matches():
    ex = "Studio may terminate this Agreement at any time"
    assert ev.overlap_score(ex, ex) == 1.0
    assert ev.overlap_score("Intro. " + ex + " without notice, and more text.", ex) == 1.0
    assert ev.overlap_score("may terminate this Agreement", ex) == 1.0


def test_whitespace_and_case_are_ignored():
    assert ev.overlap_score("studio   MAY terminate\nthis agreement at any time", "Studio may terminate this Agreement at any time") == 1.0


def test_half_overlap_threshold():
    ex = "aaaaaaaaaabbbbbbbbbb"            # 20 chars
    half = "aaaaaaaaaaXXXXXXXXXXXXXXXXXXXX"  # shares 10 chars of the shorter text? shorter = 20
    assert ev.overlap_score(half, ex) == pytest.approx(0.5)
    flags = [{"clause_text": half, "risk_level": "High"}]
    assert ev.match_flags(flags, [{"id": "x", "excerpt": ex}])  # 0.5 counts


def test_unrelated_text_does_not_match():
    assert ev.overlap_score("The weather is nice today in Almaty", "Supplier shall be liable without any limit") < 0.5


def test_tiny_flag_never_matches():
    assert ev.overlap_score("the", "the quick brown fox jumps") == 0.0


def test_each_flag_matches_at_most_one_item_and_vice_versa():
    items = [
        {"id": "a", "excerpt": "Supplier shall be liable for all losses without any limit"},
        {"id": "b", "excerpt": "Supplier shall be liable for all losses without any limit whatsoever"},
    ]
    flags = [{"clause_text": "Supplier shall be liable for all losses without any limit", "risk_level": "High"}]
    m = ev.match_flags(flags, items)
    assert len(m) == 1 and m[0]["item"] == "a"  # best overlap, tie -> first id

    flags2 = flags + [{"clause_text": "Supplier shall be liable for all losses without any limit whatsoever", "risk_level": "High"}]
    m2 = {x["item"]: x["flag"] for x in ev.match_flags(flags2, items)}
    assert m2 == {"a": 0, "b": 1}


def test_greedy_prefers_best_overlap():
    items = [{"id": "a", "excerpt": "Client shall pay within ninety days after acceptance"},
             {"id": "b", "excerpt": "Client waives all claims for defects reported late"}]
    flags = [{"clause_text": "Client waives all claims for defects reported late", "risk_level": "Medium"},
             {"clause_text": "Client shall pay within ninety days after acceptance", "risk_level": "High"}]
    got = {x["item"]: x["flag"] for x in ev.match_flags(flags, items)}
    assert got == {"a": 1, "b": 0}


# ---- metrics -----------------------------------------------------------------

def _mini_ref():
    return {
        "version": "t", "status": "x", "rubric": "r",
        "splits": {"tune": ["c1"], "heldout": ["c2"]},
        "contracts": {"c1": "c1.txt", "c2": "c2.txt"},
        "items": [
            {"id": "c1-r1", "contract": "c1", "kind": "risky", "level": "High", "type": "t1", "excerpt": "unlimited liability clause text"},
            {"id": "c1-r2", "contract": "c1", "kind": "risky", "level": "Medium", "type": "t2", "excerpt": "payment after ninety days text"},
            {"id": "c1-r3", "contract": "c1", "kind": "risky", "level": "Low", "type": "t3", "excerpt": "reasonable time to deliver goods"},
            {"id": "c1-n1", "contract": "c1", "kind": "negative", "excerpt": "this agreement may be signed in counterparts"},
            {"id": "c2-r1", "contract": "c2", "kind": "risky", "level": "High", "type": "t1", "excerpt": "terminate at any time without notice"},
            {"id": "c2-n1", "contract": "c2", "kind": "negative", "excerpt": "governed by the laws of England and Wales"},
        ],
    }


def _record(ref, cid, run, flags, error=None):
    items = [it for it in ref["items"] if it["contract"] == cid]
    return {"contract": cid, "run": run, "flags": flags, "error": error,
            "matches": ev.match_flags(flags, items)}


def _flag(text, level):
    return {"clause_text": text, "risk_level": level, "explanation": ""}


def test_metrics_recall_levels_negatives_and_unmatched():
    ref = _mini_ref()
    recs = [
        _record(ref, "c1", 1, [
            _flag("unlimited liability clause text", "High"),          # found, exact
            _flag("payment after ninety days text", "Low"),            # found, 1 level off
            _flag("this agreement may be signed in counterparts", "Low"),  # false positive
            _flag("something else entirely different here", "Medium"),     # unmatched
        ]),
        _record(ref, "c2", 1, [_flag("terminate at any time without notice", "Medium")]),  # found, 1 off
    ]
    a = ev.compute_metrics(ref, recs, ["c1", "c2"])
    assert (a["risky_total"], a["found"]) == (4, 3)
    assert a["recall"] == pytest.approx(0.75)
    assert a["recall_by_level"]["High"] == {"total": 2, "found": 2, "recall": 1.0}
    assert a["recall_by_level"]["Medium"]["found"] == 1
    assert a["recall_by_level"]["Low"] == {"total": 1, "found": 0, "recall": 0.0}
    assert a["level_exact"] == pytest.approx(1 / 3)
    assert a["level_within_one"] == pytest.approx(1.0)
    assert a["low_flags"] == 2 and a["flags_total"] == 5
    assert a["negatives_total"] == 2 and a["negatives_flagged"] == 1
    assert a["false_positive_rate"] == pytest.approx(0.5)
    assert a["unmatched_flags"] == 1
    assert {(m["item"], m["expected"], m["got"]) for m in a["level_mismatches"]} == {
        ("c1-r2", "Medium", "Low"), ("c2-r1", "High", "Medium")}


def test_split_restricts_contracts_and_skips_errors():
    ref = _mini_ref()
    recs = [
        _record(ref, "c1", 1, [_flag("unlimited liability clause text", "High")]),
        _record(ref, "c2", 1, [], error="boom"),
    ]
    tune = ev.compute_metrics(ref, recs, ref["splits"]["tune"])
    held = ev.compute_metrics(ref, recs, ref["splits"]["heldout"])
    assert tune["found"] == 1 and tune["risky_total"] == 3
    assert held["errors"] == 1 and held["risky_total"] == 0 and held["recall"] is None


def test_runs_are_summed():
    ref = _mini_ref()
    f = [_flag("terminate at any time without notice", "High")]
    recs = [_record(ref, "c2", 1, f), _record(ref, "c2", 2, [])]
    m = ev.compute_metrics(ref, recs, ["c2"])
    assert (m["risky_total"], m["found"]) == (2, 1)


def test_stability():
    ref = _mini_ref()
    same = [_flag("terminate at any time without notice", "High")]
    other_level = [_flag("terminate at any time without notice", "Medium")]
    stable = ev.stability([_record(ref, "c2", 1, same), _record(ref, "c2", 2, same)], ["c2"])
    assert stable["rate"] == 1.0
    unstable = ev.stability([_record(ref, "c2", 1, same), _record(ref, "c2", 2, other_level)], ["c2"])
    assert unstable["per_contract"] == {"c2": False} and unstable["rate"] == 0.0
    assert ev.stability([_record(ref, "c2", 1, same)], ["c2"])["rate"] is None


def test_missed_items_and_report_render():
    ref = _mini_ref()
    recs = [_record(ref, "c1", 1, [_flag("unlimited liability clause text", "High")]),
            _record(ref, "c2", 1, [_flag("terminate at any time without notice", "Low")])]
    missed = ev.missed_items(ref, recs)
    assert {m["id"] for m in missed} == {"c1-r2", "c1-r3"}
    summary = ev.build_summary(ref, recs)
    md = ev.render_markdown(ref, recs, summary, {"timestamp": "now", "model": "m", "lang": "en", "runs": 1})
    assert "c1-r2" in md and "High → Low" in md and "Headline" in md


def test_run_evaluation_retries_once_then_records_error(tmp_path):
    ref = _mini_ref()
    (tmp_path / "c1.txt").write_text("x", encoding="utf-8")
    (tmp_path / "c2.txt").write_text("y", encoding="utf-8")

    class F:
        clause_text = "terminate at any time without notice"
        risk_level = "High"
        explanation = "e"

    calls = {"c1": 0, "c2": 0}

    def fake(text, lang):
        key = "c1" if text == "x" else "c2"
        calls[key] += 1
        if key == "c1":
            raise RuntimeError("always fails")
        if calls[key] == 1:
            raise RuntimeError("flaky")
        return None, [F()]

    recs = ev.run_evaluation(ref, tmp_path, runs=1, lang="en", delay=0, analyze=fake)
    assert calls == {"c1": 2, "c2": 2}
    by = {r["contract"]: r for r in recs}
    assert by["c1"]["error"] and by["c1"]["flags"] == []
    assert by["c2"]["error"] is None and by["c2"]["matches"][0]["item"] == "c2-r1"


def test_level_two_steps_off_is_not_within_one():
    ref = _mini_ref()
    recs = [_record(ref, "c1", 1, [_flag("unlimited liability clause text", "Low")])]
    m = ev.compute_metrics(ref, recs, ["c1"])
    assert m["level_exact"] == 0.0 and m["level_within_one"] == 0.0


def test_quota_error_aborts_the_run_without_retry(tmp_path):
    ref = _mini_ref()
    (tmp_path / "c1.txt").write_text("x", encoding="utf-8")
    (tmp_path / "c2.txt").write_text("y", encoding="utf-8")
    calls = []

    class QuotaErr(Exception):
        status = 429

    def fake(text, lang):
        calls.append(text)
        raise QuotaErr("quota")

    with pytest.raises(ev.QuotaExhausted):
        ev.run_evaluation(ref, tmp_path, runs=2, lang="en", delay=0, analyze=fake)
    assert len(calls) == 1


def test_rejected_key_aborts_the_run_at_once(tmp_path):
    from analysis import AnalysisError

    ref = _mini_ref()
    (tmp_path / "c1.txt").write_text("x", encoding="utf-8")
    (tmp_path / "c2.txt").write_text("y", encoding="utf-8")
    calls = []

    def fake(text, lang):
        calls.append(text)
        raise AnalysisError("key", status=503, reason="invalid_api_key")

    with pytest.raises(ev.ApiKeyError):
        ev.run_evaluation(ref, tmp_path, runs=2, lang="en", delay=0, analyze=fake)
    assert len(calls) == 1  # no per-contract retry, no further contracts


def test_400_api_key_invalid_aborts_the_run_through_real_analysis(tmp_path, monkeypatch):
    from google.genai import errors as genai_errors
    from types import SimpleNamespace

    import analysis

    exc = genai_errors.APIError(400, {"error": {
        "code": 400, "status": "INVALID_ARGUMENT",
        "message": "API key not valid. Please pass a valid API key.",
        "details": [{"reason": "API_KEY_INVALID"}],
    }})
    calls = []

    class Models:
        def generate_content(self, model, **kw):
            calls.append(model)
            raise exc

        def list(self, *a, **k):
            return []

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(analysis.genai, "Client", lambda api_key, **kw: SimpleNamespace(models=Models()))
    monkeypatch.setattr(analysis.time, "sleep", lambda s: None)
    ref = _mini_ref()
    (tmp_path / "c1.txt").write_text("x", encoding="utf-8")
    (tmp_path / "c2.txt").write_text("y", encoding="utf-8")
    with pytest.raises(ev.ApiKeyError):
        ev.run_evaluation(ref, tmp_path, runs=2, lang="en", delay=0)
    assert len(calls) == 1


def test_main_writes_no_report_on_rejected_key(tmp_path, monkeypatch):
    def boom(*a, **k):
        raise ev.ApiKeyError("c1 run 1: key")

    monkeypatch.setattr(ev, "run_evaluation", boom)
    out = tmp_path / "out"
    assert ev.main(["--out", str(out), "--runs", "1"]) == 2
    assert not out.exists()


def test_report_header_has_contracts_and_label_and_drops_empty_rows():
    ref = _mini_ref()
    recs = [_record(ref, "c1", 1, [_flag("unlimited liability clause text", "High")])]
    summary = ev.build_summary(ref, recs)
    meta = {"timestamp": "now", "model": "m", "lang": "en", "runs": 1,
            "contracts": ["c1"], "label": "post-calibration"}
    md = ev.render_markdown(ref, recs, summary, meta)
    assert "- Contracts evaluated: c1" in md
    assert "- Label: post-calibration" in md
    assert "| tune (c1)" in md
    assert "heldout" not in md  # split with 0 evaluated items is dropped, not printed as n/a
    assert "| all |" in md


def test_report_without_label_has_no_label_line():
    ref = _mini_ref()
    recs = [_record(ref, "c1", 1, [])]
    md = ev.render_markdown(ref, recs, ev.build_summary(ref, recs),
                            {"timestamp": "now", "model": "m", "lang": "en", "runs": 1})
    assert "- Label:" not in md
    assert "- Contracts evaluated: c1, c2" in md  # falls back to every contract of the key


def test_main_passes_label_and_contracts_to_the_report(tmp_path, monkeypatch):
    import analysis

    ref_dir = tmp_path / "ref"
    ref_dir.mkdir()
    ref = _mini_ref()
    (ref_dir / "reference.json").write_text(json.dumps(ref), encoding="utf-8")
    monkeypatch.setattr(ev, "run_evaluation", lambda *a, **k: [_record(ref, "c1", 1, [])])
    out = tmp_path / "out"
    rc = ev.main(["--reference", str(ref_dir / "reference.json"), "--out", str(out),
                  "--contracts", "c1", "--label", "held-out", "--runs", "1"])
    assert rc == 0
    md = next(out.glob("recall-*.md")).read_text(encoding="utf-8")
    assert "- Label: held-out" in md and "- Contracts evaluated: c1" in md
    meta = json.loads(next(out.glob("recall-*.json")).read_text(encoding="utf-8"))["meta"]
    assert meta["contracts"] == ["c1"] and meta["label"] == "held-out"
