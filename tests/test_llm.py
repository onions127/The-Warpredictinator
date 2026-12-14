import json

import pytest

from osint import config, db, digest, llm

CFG = config.load(config.ROOT / "config" / "dyads.yaml")
DIG = {"dyad": "IRN-ISR", "as_of": "2026-12-14", "regime": "quiet", "baseline": {"p7": 0.05, "p30": 0.2, "p90": 0.4},
       "gdelt_daily": {"z_q4": 2.5, "z_r13": 1.0}, "wiki_z": 0.3}
GOOD = {"dyad": "IRN-ISR", "p7": 0.1, "p30": 0.25, "p90": 0.45, "window": {"start": "2026-12-20", "end": "2027-01-10"},
        "confidence": "low", "drivers": [{"field": "gdelt_daily.z_q4", "direction": "up", "note": "spike"}],
        "would_change": ["strike"]}


def test_valid_output_passes():
    assert llm.validate(dict(GOOD), DIG)["p30"] == 0.25


@pytest.mark.parametrize("patch,why", [
    ({"p7": 0.5}, "not non-decreasing"),
    ({"p90": 1.5}, "schema"),
    ({"window": {"start": "2026-12-01", "end": "2026-12-05"}}, "window"),
    ({"window": {"start": "soon", "end": "later"}}, "ISO"),
    ({"drivers": [{"field": "made.up", "direction": "up", "note": "x"}]}, "unknown fields"),
    ({"confidence": "certain"}, "schema"),
    ({"dyad": "IRN-USA"}, "wrong dyad"),
])
def test_invalid_outputs_are_rejected(patch, why):
    with pytest.raises(ValueError, match=why):
        llm.validate({**GOOD, **patch}, DIG)


def _con():
    return db.connect(":memory:")


def test_fallback_chain_logs_every_call(monkeypatch):
    calls = []
    monkeypatch.setitem(llm.PROVIDERS, "gemini", lambda cfg, u: calls.append("g") or ("not json", "gm", 900, 5))
    monkeypatch.setitem(llm.PROVIDERS, "ollama", lambda cfg, u: calls.append("o") or (json.dumps(GOOD), "om", 880, 120))
    con = _con()
    out, provider, model, tin, tout, ms, status = llm.forecast(con, CFG, DIG)
    assert calls == ["g", "o"] and provider == "ollama" and out["p7"] == 0.1 and (tin, tout) == (880, 120)
    logged = con.execute("SELECT provider, ok, tokens_in, tokens_out FROM llm_calls ORDER BY id").fetchall()
    assert [tuple(r) for r in logged] == [("gemini", 0, 900, 5), ("ollama", 1, 880, 120)]


def test_all_providers_fail_returns_baseline(monkeypatch):
    def boom(cfg, u):
        raise RuntimeError("down")
    monkeypatch.setitem(llm.PROVIDERS, "gemini", boom)
    monkeypatch.setitem(llm.PROVIDERS, "ollama", boom)
    out, provider, *_, status = llm.forecast(_con(), CFG, DIG)
    assert out is None and provider == "baseline" and "down" in status


def test_baseline_only_makes_no_calls(monkeypatch):
    monkeypatch.setitem(llm.PROVIDERS, "gemini", lambda *a: pytest.fail("called"))
    out, provider, *_, status = llm.forecast(_con(), CFG, DIG, order=["none"])
    assert out is None and status == "baseline-only"


def test_missing_key_is_a_clean_error(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        llm._gemini(CFG, "{}")


def test_trim_drops_low_priority_first_and_respects_cap():
    big = {**DIG, "air": {"x": "y" * 4000}, "advisories": {"IR": {"level": 4}}}
    t = digest.trim(big, 400)
    assert "air" not in t and "gdelt_daily" in t and t["trimmed"][0] == "air"
    assert digest.tokens(t) <= 400
    with pytest.raises(ValueError):
        digest.trim(big, 5)


def test_system_prompt_plus_digest_fits_default_cap():
    assert digest.tokens(llm.SYSTEM) < CFG["llm"]["max_input_tokens"] // 2
