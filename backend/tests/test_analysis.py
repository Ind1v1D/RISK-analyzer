import json
from types import SimpleNamespace

import pytest
from google.genai import errors as genai_errors

import analysis
from analysis import AnalysisError, _is_fallback_worthy, _is_quota, _is_transient, _parse, _postprocess
from prompts import MAX_FLAGS, AnalysisResult, ClauseFlag, ContractSummary, build_system_prompt


def flag(text, level="Medium", why="because"):
    return ClauseFlag(clause_text=text, risk_level=level, explanation=why)


def api_error(code, status="X"):
    return genai_errors.APIError(
        code, {"error": {"code": code, "status": status, "message": "boom 500 429"}}
    )


SUMMARY = {"contract_type": "T", "parties": ["A"], "overview": "o", "key_terms": ["k"]}


# ---- _postprocess -------------------------------------------------------------

def test_duplicates_keep_most_severe_flag():
    out = _postprocess([flag("Pay later", "Low"), flag("pay  LATER", "High")])
    assert len(out) == 1 and out[0].risk_level == "High"


def test_empty_excerpts_are_dropped():
    assert _postprocess([flag("   ")]) == []


def test_order_is_severity_then_position_in_contract():
    text = "alpha clause. beta clause. gamma clause. delta clause."
    flags = [
        flag("delta clause.", "Low"), flag("gamma clause.", "High"),
        flag("alpha clause.", "Low"), flag("beta clause.", "High"),
    ]
    out = _postprocess(flags, text)
    assert [f.clause_text for f in out] == [
        "beta clause.", "gamma clause.", "alpha clause.", "delta clause."
    ]


def test_result_does_not_depend_on_model_listing_order():
    text = "one. two. three."
    a = [flag("one.", "High"), flag("two.", "High"), flag("three.", "Medium")]
    assert _postprocess(a, text) == _postprocess(list(reversed(a)), text)


def test_cap_keeps_most_serious_flags():
    flags = [flag(f"low {i}", "Low") for i in range(MAX_FLAGS)] + [flag("the big one", "High")]
    out = _postprocess(flags)
    assert len(out) == MAX_FLAGS
    assert out[0].clause_text == "the big one"


def test_prompt_and_cap_use_same_limit():
    assert f"at most {MAX_FLAGS} flags" in build_system_prompt("en")
    assert MAX_FLAGS == 12


# ---- _parse -------------------------------------------------------------------

def test_missing_summary_defaults_to_empty_summary():
    result = _parse(SimpleNamespace(parsed=None, text=json.dumps({"flags": []})))
    assert result.summary == ContractSummary()


def test_parse_uses_sdk_parsed_object():
    parsed = AnalysisResult(summary=ContractSummary(**SUMMARY), flags=[])
    assert _parse(SimpleNamespace(parsed=parsed, text=None)) is parsed


def test_parse_reads_raw_json_text():
    raw = json.dumps(
        {"summary": SUMMARY, "flags": [{"clause_text": "x", "risk_level": "Low", "explanation": "y"}]}
    )
    result = _parse(SimpleNamespace(parsed=None, text=raw))
    assert result.flags[0].clause_text == "x"


def test_parse_empty_response_raises_analysis_error():
    with pytest.raises(AnalysisError):
        _parse(SimpleNamespace(parsed=None, text=""))


@pytest.mark.parametrize(
    "raw", ["not json", json.dumps({"flags": "nope"}), json.dumps({"summary": SUMMARY})]
)
def test_parse_invalid_output_raises_analysis_error(raw):
    with pytest.raises(AnalysisError):
        _parse(SimpleNamespace(parsed=None, text=raw))


# ---- status-code classification ----------------------------------------------

@pytest.mark.parametrize("code", [429, 500, 503])
def test_retryable_codes_are_transient(code):
    assert _is_transient(api_error(code))


@pytest.mark.parametrize("code", [400, 401, 403, 404])
def test_client_errors_are_not_transient(code):
    assert not _is_transient(api_error(code))


def test_digits_in_error_text_do_not_cause_false_match():
    # message contains "500" and "429" but the structured status is 400
    assert not _is_transient(api_error(400))


def test_quota_detected_from_429_code():
    assert _is_quota(api_error(429, "RESOURCE_EXHAUSTED"))
    assert not _is_quota(api_error(503, "UNAVAILABLE"))


def test_404_is_fallback_worthy_but_not_retried():
    err = api_error(404, "NOT_FOUND")
    assert _is_fallback_worthy(err) and not _is_transient(err)


def test_auth_error_is_not_fallback_worthy():
    assert not _is_fallback_worthy(api_error(403, "PERMISSION_DENIED"))


def test_network_timeout_without_status_is_transient():
    assert _is_transient(TimeoutError("read timed out"))
    assert _is_transient(RuntimeError("connection reset by peer"))


def test_random_exception_with_digits_is_not_transient():
    assert not _is_transient(ValueError("bad value 500 items"))


# ---- fallback model selection --------------------------------------------------

def _client(*names):
    entries = [SimpleNamespace(name=f"models/{n}", supported_actions=["generateContent"]) for n in names]
    return SimpleNamespace(models=SimpleNamespace(list=lambda **kw: entries))


def test_fallback_skips_preview_and_experimental_models():
    c = _client(
        "gemini-3.6-flash-lite-preview", "gemini-3.6-flash-exp", "gemini-3.6-flash-tts",
        "gemini-3.6-flash-image", "gemini-3.6-flash-live", "gemini-3.5-flash",
    )
    assert analysis._discover_fallback_models(c)[0] == "gemini-3.5-flash"


def test_fallback_prefers_lite_and_is_deterministic():
    names = ["gemini-3.6-flash-lite-b", "gemini-3.6-flash-lite-a", "gemini-3.6-flash-x"]
    assert analysis._discover_fallback_models(_client(*names))[0] == "gemini-3.6-flash-lite-a"
    assert analysis._discover_fallback_models(_client(*reversed(names)))[0] == "gemini-3.6-flash-lite-a"


def test_fallback_none_when_only_unstable_models():
    assert analysis._discover_fallback_models(_client("gemini-x-preview")) == []


# ---- analyze_contract error mapping ---------------------------------------------

class FakeModels:
    def __init__(self, error, listing=()):
        self.error = error
        self.calls = 0
        self.models_called = []
        self.listing = list(listing)

    def generate_content(self, **kw):
        self.calls += 1
        self.models_called.append(kw["model"])
        raise self.error

    def list(self, **kw):
        return self.listing


def _patch_client(monkeypatch, exc, listing=()):
    models = FakeModels(exc, listing)
    monkeypatch.setattr(
        analysis.genai, "Client", lambda api_key, **kw: SimpleNamespace(models=models, kw=kw)
    )
    return models


def test_persistent_429_becomes_quota_error_with_retry_after(monkeypatch):
    models = _patch_client(monkeypatch, api_error(429, "RESOURCE_EXHAUSTED"))
    with pytest.raises(AnalysisError) as err:
        analysis.analyze_contract("text", "en")
    assert err.value.status == 429 and err.value.retry_after
    # no backoff retries on quota: the primary once, then one fallback try
    assert models.models_called == [analysis.MODEL, "gemini-3.1-flash-lite"]


def test_persistent_503_becomes_generic_502(monkeypatch):
    _patch_client(monkeypatch, api_error(503, "UNAVAILABLE"))
    with pytest.raises(AnalysisError) as err:
        analysis.analyze_contract("text", "en")
    assert err.value.status == 502


def test_raw_gemini_error_text_is_never_shown_to_user(monkeypatch):
    _patch_client(monkeypatch, api_error(400, "INVALID_ARGUMENT"))
    with pytest.raises(AnalysisError) as err:
        analysis.analyze_contract("text", "en")
    assert "boom" not in str(err.value)
    assert "APIError" not in str(err.value)


def test_permanent_error_is_not_retried(monkeypatch):
    models = _patch_client(monkeypatch, api_error(400, "INVALID_ARGUMENT"))
    with pytest.raises(AnalysisError):
        analysis.analyze_contract("text", "en")
    assert models.calls == 1


def test_error_details_are_logged_server_side(monkeypatch, caplog):
    _patch_client(monkeypatch, api_error(400, "INVALID_ARGUMENT"))
    with caplog.at_level("ERROR", logger="clausecheck.analysis"):
        with pytest.raises(AnalysisError):
            analysis.analyze_contract("text", "en")
    assert "boom" in caplog.text


def test_missing_api_key_gives_error(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY")
    with pytest.raises(AnalysisError) as err:
        analysis.analyze_contract("text", "ru")
    assert "GEMINI_API_KEY" not in str(err.value)


def _lite_listing():
    return [SimpleNamespace(name="models/gemini-3.6-flash-lite", supported_actions=["generateContent"])]


def test_quota_tries_fallback_model_exactly_once_without_backoff(monkeypatch):
    sleeps = []
    monkeypatch.setattr(analysis.time, "sleep", sleeps.append)
    models = _patch_client(monkeypatch, api_error(429, "RESOURCE_EXHAUSTED"), _lite_listing())
    with pytest.raises(AnalysisError) as err:
        analysis.analyze_contract("text", "en")
    assert err.value.status == 429
    assert models.models_called == [analysis.MODEL, "gemini-3.1-flash-lite"]
    assert sleeps == []


def test_503_is_retried_with_backoff_on_same_model(monkeypatch):
    sleeps = []
    monkeypatch.setattr(analysis.time, "sleep", sleeps.append)
    models = _patch_client(monkeypatch, api_error(503, "UNAVAILABLE"))
    with pytest.raises(AnalysisError):
        analysis.analyze_contract("text", "en")
    assert models.models_called.count(analysis.MODEL) == analysis.MAX_ATTEMPTS
    assert sleeps[:3] == [2, 4, 8]  # primary backoff; fallbacks get one retry each (2 s)


def test_client_is_created_with_http_timeout_in_milliseconds(monkeypatch):
    seen = {}

    def factory(api_key, **kw):
        seen.update(kw)
        return SimpleNamespace(models=FakeModels(api_error(400)))

    monkeypatch.setattr(analysis.genai, "Client", factory)
    with pytest.raises(AnalysisError):
        analysis.analyze_contract("text", "en")
    assert seen["http_options"].timeout == int(analysis.GEMINI_TIMEOUT_SECONDS * 1000)


def _ticking_clock(monkeypatch, step=0.001):
    """Make time.monotonic advance on every read, like a fine-grained Linux clock."""
    now = [1000.0]

    def monotonic():
        now[0] += step
        return now[0]

    monkeypatch.setattr(analysis.time, "monotonic", monotonic)


def test_retries_stop_when_deadline_has_no_room(monkeypatch):
    _ticking_clock(monkeypatch)  # failed only on Linux before CLOCK_SLACK_SECONDS
    monkeypatch.setattr(analysis, "ANALYSIS_DEADLINE_SECONDS", 11)
    sleeps = []
    monkeypatch.setattr(analysis.time, "sleep", sleeps.append)
    models = _patch_client(monkeypatch, api_error(503, "UNAVAILABLE"))
    with pytest.raises(AnalysisError) as err:
        analysis.analyze_contract("text", "en")
    assert err.value.status == 502
    assert models.models_called.count(analysis.MODEL) == 1 and sleeps == []


def test_slot_of_exactly_min_attempt_seconds_is_used(monkeypatch):
    _ticking_clock(monkeypatch)
    calls = []

    def call(model, timeout):
        calls.append(timeout)
        return "ok"

    deadline = analysis.time.monotonic() + analysis.MIN_ATTEMPT_SECONDS
    response, exc = analysis._call_with_retries(call, analysis.MODEL, deadline, 1)
    assert response == "ok" and exc is None and len(calls) == 1


def test_total_budget_stays_below_frontend_timeout():
    assert analysis.ANALYSIS_DEADLINE_SECONDS + 30 < 150


def test_call_timeout_never_exceeds_remaining_budget():
    seen = []

    class M:
        def generate_content(self, **kw):
            seen.append(kw["config"].http_options.timeout)
            raise api_error(400)

    analysis._generate(SimpleNamespace(models=M()), "m", "t", "en", analysis.time.monotonic() + 20)
    assert seen and seen[0] <= 20_000


def test_missing_api_key_message_is_generic_and_hint_is_logged(monkeypatch, caplog):
    monkeypatch.delenv("GEMINI_API_KEY")
    with caplog.at_level("ERROR", logger="clausecheck.analysis"):
        with pytest.raises(AnalysisError) as err:
            analysis.analyze_contract("text", "en")
    assert ".env" not in str(err.value)
    assert "GEMINI_API_KEY" in caplog.text


# ---- model call determinism (from CR-01 branch, IMP-2) ---------------------------

def test_model_call_uses_zero_temperature_and_fixed_seed():
    captured = {}

    class CapturingModels:
        def generate_content(self, **kwargs):
            captured.update(kwargs)
            return SimpleNamespace(text='{"flags": []}', parsed=None)

    client = SimpleNamespace(models=CapturingModels())
    response, error = analysis._generate(client, "test-model", "Sample contract")

    assert error is None
    assert response is not None
    assert captured["config"].temperature == analysis.TEMPERATURE == 0.0
    assert captured["config"].seed == analysis.SEED
    assert isinstance(captured["config"].seed, int)


# ---- S4-06: model choice, time budget and fallback chain ----------------------------

OK = SimpleNamespace(text=json.dumps({"summary": SUMMARY, "flags": []}), parsed=None)


class FakeClock:
    """Replaces time.monotonic/sleep so slow calls cost no real time."""

    def __init__(self, monkeypatch):
        self.now = 1000.0
        monkeypatch.setattr(analysis.time, "monotonic", lambda: self.now)
        monkeypatch.setattr(analysis.time, "sleep", self.sleep)

    def sleep(self, seconds):
        self.now += seconds


class ScriptedModels:
    """generate_content outcome per model: an exception to raise, 'hang', or a response."""

    def __init__(self, script, clock=None, listing=()):
        self.script, self.clock, self.listing = script, clock, list(listing)
        self.models_called = []

    def generate_content(self, **kw):
        model = kw["model"]
        self.models_called.append(model)
        outcome = self.script.get(model, OK)
        if isinstance(outcome, str) and outcome == "hang":
            self.clock.now += kw["config"].http_options.timeout / 1000  # runs into the call timeout
            raise TimeoutError("504 DEADLINE_EXCEEDED: timed out")
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    def list(self, **kw):
        return self.listing


def _scripted(monkeypatch, script, clock=None, listing=()):
    models = ScriptedModels(script, clock, listing)
    monkeypatch.setattr(
        analysis.genai, "Client", lambda api_key, **kw: SimpleNamespace(models=models, kw=kw)
    )
    return models


def test_default_model_and_timeout():
    assert analysis.MODEL == "gemini-3.5-flash-lite"
    assert analysis.GEMINI_TIMEOUT_SECONDS == 40
    assert analysis.PRIMARY_BUDGET_SHARE == 0.6


def test_hanging_primary_still_leaves_time_for_the_fallback(monkeypatch):
    clock = FakeClock(monkeypatch)
    models = _scripted(monkeypatch, {analysis.MODEL: "hang"}, clock)
    summary, flags = analysis.analyze_contract("text", "en")
    assert summary.contract_type == "T"
    assert models.models_called[-1] == "gemini-3.1-flash-lite"
    # primary used at most 60% of the 110 s budget
    assert clock.now - 1000.0 <= analysis.ANALYSIS_DEADLINE_SECONDS * 0.6 + 1


def test_first_fallback_404_moves_on_and_is_remembered(monkeypatch):
    models = _scripted(monkeypatch, {
        analysis.MODEL: api_error(503, "UNAVAILABLE"),
        "gemini-3.1-flash-lite": api_error(404, "NOT_FOUND"),
    })
    analysis.analyze_contract("text", "en")
    first = list(models.models_called)
    assert first.count("gemini-3.1-flash-lite") == 1  # 404: no retries
    assert first[-1] == "gemini-3-flash-preview"
    assert analysis._is_dead("gemini-3.1-flash-lite")

    models.models_called.clear()
    analysis.analyze_contract("text", "en")
    assert "gemini-3.1-flash-lite" not in models.models_called
    assert models.models_called[-1] == "gemini-3-flash-preview"


def test_primary_404_is_remembered_and_skipped_next_time(monkeypatch):
    models = _scripted(monkeypatch, {analysis.MODEL: api_error(404, "NOT_FOUND")})
    analysis.analyze_contract("text", "en")
    assert models.models_called == [analysis.MODEL, "gemini-3.1-flash-lite"]
    models.models_called.clear()
    analysis.analyze_contract("text", "en")
    assert models.models_called == ["gemini-3.1-flash-lite"]


def test_403_on_fallback_goes_to_next_without_retry(monkeypatch):
    models = _scripted(monkeypatch, {
        analysis.MODEL: api_error(503, "UNAVAILABLE"),
        "gemini-3.1-flash-lite": api_error(403, "PERMISSION_DENIED"),
    })
    analysis.analyze_contract("text", "en")
    assert models.models_called.count("gemini-3.1-flash-lite") == 1
    assert models.models_called[-1] == "gemini-3-flash-preview"
    assert not analysis._is_dead("gemini-3.1-flash-lite")  # only 404 is remembered


def test_transient_fallback_gets_one_retry(monkeypatch):
    models = _scripted(monkeypatch, {
        analysis.MODEL: api_error(404, "NOT_FOUND"),
        "gemini-3.1-flash-lite": api_error(503, "UNAVAILABLE"),
        "gemini-3-flash-preview": api_error(503, "UNAVAILABLE"),
    })
    with pytest.raises(AnalysisError):
        analysis.analyze_contract("text", "en")
    assert models.models_called.count("gemini-3.1-flash-lite") == 2
    assert models.models_called.count("gemini-3-flash-preview") == 2


def test_all_fail_logs_real_primary_error_not_nonetype(monkeypatch, caplog):
    clock = FakeClock(monkeypatch)
    _scripted(monkeypatch, {
        analysis.MODEL: "hang",
        "gemini-3.1-flash-lite": api_error(404, "NOT_FOUND"),
        "gemini-3-flash-preview": api_error(404, "NOT_FOUND"),
    }, clock)
    with caplog.at_level("WARNING", logger="clausecheck.analysis"):
        with pytest.raises(AnalysisError) as err:
            analysis.analyze_contract("secret contract text", "en")
    assert err.value.status == 502
    assert isinstance(err.value.__cause__, TimeoutError)
    assert "TimeoutError" in caplog.text and "NoneType" not in caplog.text
    assert f"model={analysis.MODEL} attempt=1" in caplog.text
    assert "code=404 status=" in caplog.text and "elapsed=" in caplog.text
    assert "secret contract text" not in caplog.text and "test-key" not in caplog.text


def test_deadline_exhausted_is_logged_not_swallowed(monkeypatch, caplog):
    clock = FakeClock(monkeypatch)
    _scripted(monkeypatch, {analysis.MODEL: "hang"}, clock)
    monkeypatch.setattr(analysis, "ANALYSIS_DEADLINE_SECONDS", 12)
    with caplog.at_level("WARNING", logger="clausecheck.analysis"):
        with pytest.raises(AnalysisError):
            analysis.analyze_contract("text", "en")
    assert "deadline reached before gemini-3.1-flash-lite could be tried" in caplog.text
    assert "NoneType" not in caplog.text


def test_fallback_env_order_is_respected_and_preview_allowed(monkeypatch):
    monkeypatch.setenv("GEMINI_FALLBACK_MODELS", " gemini-x-preview , gemini-b,gemini-x-preview")
    models = _scripted(monkeypatch, {
        analysis.MODEL: api_error(503, "UNAVAILABLE"),
        "gemini-x-preview": api_error(404, "NOT_FOUND"),
        "gemini-b": api_error(404, "NOT_FOUND"),
    })
    with pytest.raises(AnalysisError):
        analysis.analyze_contract("text", "en")
    assert models.models_called[-2:] == ["gemini-x-preview", "gemini-b"]


def test_discovered_models_follow_configured_ones_without_duplicates_or_primary(monkeypatch):
    monkeypatch.setenv("GEMINI_FALLBACK_MODELS", f"{analysis.MODEL},gemini-3.1-flash-lite")
    listing = [
        SimpleNamespace(name=f"models/{n}", supported_actions=["generateContent"])
        for n in (analysis.MODEL, "gemini-3.1-flash-lite", "gemini-3.1-flash-lite-b", "gemini-3-x-preview")
    ]
    chain = list(analysis._fallback_candidates(SimpleNamespace(models=SimpleNamespace(list=lambda **kw: listing))))
    assert chain == ["gemini-3.1-flash-lite", "gemini-3.1-flash-lite-b"]


def test_quota_stops_after_one_fallback_try(monkeypatch):
    models = _scripted(monkeypatch, {
        analysis.MODEL: api_error(429, "RESOURCE_EXHAUSTED"),
        "gemini-3.1-flash-lite": api_error(429, "RESOURCE_EXHAUSTED"),
    })
    with pytest.raises(AnalysisError) as err:
        analysis.analyze_contract("text", "en")
    assert err.value.status == 429
    assert models.models_called == [analysis.MODEL, "gemini-3.1-flash-lite"]


def test_quota_is_kept_when_later_fallbacks_only_404(monkeypatch):
    models = _scripted(monkeypatch, {
        analysis.MODEL: api_error(429, "RESOURCE_EXHAUSTED"),
        "gemini-3.1-flash-lite": api_error(404, "NOT_FOUND"),
        "gemini-3-flash-preview": api_error(404, "NOT_FOUND"),
    })
    with pytest.raises(AnalysisError) as err:
        analysis.analyze_contract("text", "en")
    assert err.value.status == 429 and models.models_called[-1] == "gemini-3-flash-preview"


# ---- S4-06 review fixes: bounded discovery, dead-model TTL, explicit reasons ---------

def _entry(name):
    return SimpleNamespace(name=f"models/{name}", supported_actions=["generateContent"])


def test_configured_fallbacks_are_tried_before_list_is_called(monkeypatch):
    models = _scripted(monkeypatch, {analysis.MODEL: api_error(503, "UNAVAILABLE")})
    listed = []
    models.list = lambda **kw: listed.append(kw) or []
    analysis.analyze_contract("text", "en")  # first configured fallback succeeds
    assert models.models_called[-1] == "gemini-3.1-flash-lite"
    assert listed == []  # discovery never ran


def test_discovery_runs_after_configured_models_with_bounded_timeout(monkeypatch):
    models = _scripted(monkeypatch, {
        analysis.MODEL: api_error(503, "UNAVAILABLE"),
        "gemini-3.1-flash-lite": api_error(404, "NOT_FOUND"),
        "gemini-3-flash-preview": api_error(404, "NOT_FOUND"),
    })
    seen = []

    def lister(**kw):
        seen.append(kw["config"].http_options.timeout)
        return [_entry("gemini-2.5-flash"), _entry("gemini-3.2-flash-lite")]

    models.list = lister
    analysis.analyze_contract("text", "en")
    assert models.models_called[-1] == "gemini-3.2-flash-lite"  # newest version first
    assert seen and seen[0] <= 5000


def test_slow_discovery_stays_within_the_deadline(monkeypatch):
    clock = FakeClock(monkeypatch)
    models = _scripted(monkeypatch, {analysis.MODEL: api_error(503, "UNAVAILABLE"),
                                     "gemini-3.1-flash-lite": api_error(404, "NOT_FOUND"),
                                     "gemini-3-flash-preview": api_error(404, "NOT_FOUND")}, clock)

    def slow_list(**kw):
        clock.now += kw["config"].http_options.timeout / 1000  # takes as long as allowed
        return []

    models.list = slow_list
    with pytest.raises(AnalysisError):
        analysis.analyze_contract("text", "en", deadline=clock.now + 25)
    assert clock.now - 1000.0 <= 25


def test_discovery_is_skipped_when_too_little_time_is_left(monkeypatch):
    clock = FakeClock(monkeypatch)
    called = []
    client = SimpleNamespace(models=SimpleNamespace(list=lambda **kw: called.append(1) or []))
    assert analysis._discover_fallback_models(client, clock.now + 14) == []
    assert called == []


def test_discovered_list_is_cached(monkeypatch):
    clock = FakeClock(monkeypatch)
    called = []
    client = SimpleNamespace(models=SimpleNamespace(
        list=lambda **kw: called.append(1) or [_entry("gemini-3.2-flash-lite")]))
    assert analysis._discover_fallback_models(client) == ["gemini-3.2-flash-lite"]
    assert analysis._discover_fallback_models(client) == ["gemini-3.2-flash-lite"]
    assert len(called) == 1
    clock.now += analysis.DISCOVERY_TTL_SECONDS + 1
    analysis._discover_fallback_models(client)
    assert len(called) == 2


def test_dead_model_entries_expire(monkeypatch):
    clock = FakeClock(monkeypatch)
    analysis._mark_dead("gemini-x")
    assert analysis._is_dead("gemini-x")
    clock.now += analysis.DEAD_MODEL_TTL_SECONDS + 1
    assert not analysis._is_dead("gemini-x")
    assert "gemini-x" not in analysis._DEAD_MODELS


def test_primary_is_still_tried_when_every_candidate_is_dead(monkeypatch, caplog):
    for name in (analysis.MODEL, "gemini-3.1-flash-lite", "gemini-3-flash-preview"):
        analysis._mark_dead(name)
    models = _scripted(monkeypatch, {})  # primary works
    with caplog.at_level("WARNING", logger="clausecheck.analysis"):
        analysis.analyze_contract("text", "en")
    assert models.models_called == [analysis.MODEL]
    assert "NoneType" not in caplog.text


def test_all_404_twice_never_leaves_requests_without_a_call(monkeypatch, caplog):
    models = _scripted(monkeypatch, {
        analysis.MODEL: api_error(404, "NOT_FOUND"),
        "gemini-3.1-flash-lite": api_error(404, "NOT_FOUND"),
        "gemini-3-flash-preview": api_error(404, "NOT_FOUND"),
    })
    for _ in range(2):
        with caplog.at_level("WARNING", logger="clausecheck.analysis"):
            with pytest.raises(AnalysisError) as err:
                analysis.analyze_contract("text", "en")
        assert err.value.status == 502
    assert models.models_called.count(analysis.MODEL) == 2  # primary retried on the 2nd request
    assert "NoneType" not in caplog.text


def test_no_attempt_logs_explicit_reason(monkeypatch, caplog):
    clock = FakeClock(monkeypatch)
    models = _scripted(monkeypatch, {}, clock)
    with caplog.at_level("WARNING", logger="clausecheck.analysis"):
        with pytest.raises(AnalysisError) as err:
            analysis.analyze_contract("text", "en", deadline=clock.now + 3)
    assert err.value.status == 502 and models.models_called == []
    assert "no model attempted: deadline reached" in caplog.text
    assert "NoneType" not in caplog.text


def test_default_fallback_list_leads_with_3_5_flash_lite(monkeypatch):
    assert analysis.DEFAULT_FALLBACK_MODELS.split(",") == [
        "gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3-flash-preview",
    ]
    monkeypatch.setattr(analysis, "MODEL", "gemini-3.6-flash")
    models = _scripted(monkeypatch, {"gemini-3.6-flash": api_error(504, "DEADLINE_EXCEEDED")})
    analysis.analyze_contract("text", "en")
    assert models.models_called[-1] == "gemini-3.5-flash-lite"
    assert "gemini-3.1-flash-lite" not in models.models_called
    # when it is the primary, the dedup drops it from the chain
    monkeypatch.setattr(analysis, "MODEL", "gemini-3.5-flash-lite")
    assert list(analysis._configured_fallbacks()) == ["gemini-3.1-flash-lite", "gemini-3-flash-preview"]


# ---- TD-19: a rejected API key is a configuration error, not an AI failure -------


def key_error(code=401, status="UNAUTHENTICATED", reason="ACCESS_TOKEN_TYPE_UNSUPPORTED"):
    return genai_errors.APIError(code, {"error": {
        "code": code, "status": status, "message": "API key not valid. Please pass a valid API key.",
        "details": [{"@type": "type.googleapis.com/google.rpc.ErrorInfo", "reason": reason}],
    }})


def model_error(reason="MODEL_NOT_ALLOWED"):
    return genai_errors.APIError(403, {"error": {
        "code": 403, "status": "PERMISSION_DENIED", "message": "Model is not available",
        "details": [{"reason": reason}],
    }})


@pytest.mark.parametrize("exc", [
    key_error(),
    key_error(403, "PERMISSION_DENIED", "API_KEY_INVALID"),
    key_error(403, "PERMISSION_DENIED", "API_KEY_SERVICE_BLOCKED"),
])
def test_rejected_key_stops_at_once_with_503(monkeypatch, caplog, exc):
    models = _scripted(monkeypatch, {analysis.MODEL: exc}, listing=[])
    sleeps = []
    monkeypatch.setattr(analysis.time, "sleep", sleeps.append)
    with caplog.at_level("ERROR", logger="clausecheck.analysis"):
        with pytest.raises(AnalysisError) as err:
            analysis.analyze_contract("text", "en")
    assert err.value.status == 503
    assert str(err.value) == analysis.msg("invalid_api_key", "en")
    assert models.models_called == [analysis.MODEL]  # one call, no retries, no fallbacks
    assert sleeps == []
    errors = [r.getMessage() for r in caplog.records if r.levelname == "ERROR"]
    assert errors == [f"Gemini API key rejected ({exc.code} {exc.status}): check GEMINI_API_KEY"]
    assert "test-key" not in caplog.text


def test_key_error_on_a_fallback_stops_the_chain(monkeypatch):
    models = _scripted(monkeypatch, {
        analysis.MODEL: api_error(503, "UNAVAILABLE"),
        "gemini-3.1-flash-lite": key_error(403, "PERMISSION_DENIED", "API_KEY_INVALID"),
    })
    with pytest.raises(AnalysisError) as err:
        analysis.analyze_contract("text", "en")
    assert err.value.status == 503 and err.value.reason == "invalid_api_key"
    assert "gemini-3-flash-preview" not in models.models_called


def test_model_specific_403_on_fallback_still_skips_to_next_model(monkeypatch):
    # PR #6 behaviour kept: a 403 that is about the candidate model, not the key.
    models = _scripted(monkeypatch, {
        analysis.MODEL: api_error(503, "UNAVAILABLE"),
        "gemini-3.1-flash-lite": model_error(),
    })
    analysis.analyze_contract("text", "en")
    assert models.models_called[-1] == "gemini-3-flash-preview"


def bad_key_400():
    return key_error(400, "INVALID_ARGUMENT", "API_KEY_INVALID")


def test_400_api_key_invalid_is_a_rejected_key(monkeypatch):
    models = _scripted(monkeypatch, {analysis.MODEL: bad_key_400()}, listing=[])
    monkeypatch.setattr(analysis.time, "sleep", lambda s: None)
    with pytest.raises(AnalysisError) as err:
        analysis.analyze_contract("text", "en")
    assert err.value.status == 503 and err.value.reason == "invalid_api_key"
    assert models.models_called == [analysis.MODEL]


def test_plain_400_invalid_argument_is_not_a_key_error():
    plain = genai_errors.APIError(400, {"error": {
        "code": 400, "status": "INVALID_ARGUMENT", "message": "Request contains an invalid argument.",
    }})
    assert not analysis._is_key_error(plain)
    assert analysis._is_key_error(bad_key_400())
    assert not analysis._is_key_error(api_error(503, "UNAVAILABLE"))
    assert not analysis._is_key_error(api_error(429, "RESOURCE_EXHAUSTED"))


def test_key_error_classification():
    assert analysis._is_key_error(key_error())
    assert analysis._is_key_error(key_error(403, "PERMISSION_DENIED", "API_KEY_INVALID"))
    assert not analysis._is_key_error(model_error())
    assert not analysis._is_key_error(api_error(403, "PERMISSION_DENIED"))
    assert not analysis._is_key_error(api_error(404, "NOT_FOUND"))
    assert not analysis._is_key_error(ValueError("401"))


def test_missing_key_keeps_its_own_message(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY")
    with pytest.raises(AnalysisError) as err:
        analysis.analyze_contract("text", "en")
    assert str(err.value) == analysis.msg("missing_api_key", "en")
    assert err.value.reason == "missing_api_key"
