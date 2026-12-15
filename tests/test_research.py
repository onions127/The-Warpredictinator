import json
from datetime import date, timedelta

import httpx
import pytest

from osint import config, db, research

CFG = config.load(config.ROOT / "config" / "dyads.yaml")
INDS = research.indicators(CFG)
URL = "https://example.org/a"


def doc(month="2027-01", made="2027-01-01", by="claude", score=2, cfg=CFG):
    dyads, inds = list(cfg["dyads"]), research.indicators(cfg)
    ev = (date.fromisoformat(made) - timedelta(days=12)).isoformat()
    return {"month": month, "produced_by": by, "produced_at": made,
            "summary": {d: "A quiet month with talks stalled and no new threats." for d in dyads},
            "scores": [{"indicator": i, "dyad": d, "score": score, "change": None, "confidence": "medium",
                        "evidence": [{"claim": "Officials said something specific.", "url": URL, "date": ev}]}
                       for i, v in inds.items() for d in v["dyads"]],
            "events": [{"date": (date.fromisoformat(made) + timedelta(days=19)).isoformat(), "dyads": ["IRN-USA"], "title": "IAEA Board meets", "url": URL}],
            "statements": [{"date": ev, "who": "A minister", "dyad": "IRN-ISR", "quote": "We will respond.",
                            "url": URL}],
            "forecast": {d: {"p30": 0.1, "p90": 0.3} for d in dyads}}


def raw(d):
    return json.dumps(d).encode()


def test_valid_doc_ingests_once_and_rerun_changes_nothing():
    con = db.connect(":memory:")
    assert research.ingest(con, CFG, raw(doc())) == ("2027-01", "claude", "added")
    assert research.ingest(con, CFG, raw(doc())) == ("2027-01", "claude", "unchanged")
    n = con.execute("SELECT count(*) FROM research_scores").fetchone()[0]
    assert research.ingest(con, CFG, raw(doc(score=3))) == ("2027-01", "claude", "updated")
    assert con.execute("SELECT count(*), min(score) FROM research_scores").fetchone()[:] == (n, 3)


def _broken(fn):
    d = doc()
    fn(d)
    return d


@pytest.mark.parametrize("breaks,why", [
    (lambda d: d["scores"][0]["evidence"][0].pop("url"), "schema"),
    (lambda d: d["scores"][0]["evidence"][0].update(url="javascript:alert(1)"), "schema"),
    (lambda d: d["scores"][0].update(indicator="vibes"), "unknown indicator"),
    (lambda d: d["scores"].pop(), "missing scores"),
    (lambda d: d["scores"].append(dict(d["scores"][0])), "scored twice"),
    (lambda d: d["scores"][0].update(score=7), "outside"),
    (lambda d: d["scores"][0]["evidence"][0].update(date="2026-06-01"), "within the 92 days"),
    (lambda d: d["scores"][0]["evidence"][0].update(date="2027-02-01"), "within the 92 days"),
    (lambda d: d.update(produced_at="2027-03-01"), "produced_at"),
    (lambda d: d["events"][0].update(date="2027-05-01"), "not within 60 days"),
    (lambda d: d["forecast"].pop("IRN-USA"), "forecast: missing"),
    (lambda d: d["forecast"]["IRN-ISR"].update(p30=0.5), "p30 is above p90"),
    (lambda d: d["scores"].append({**d["scores"][0], "dyad": "XXX-YYY"}), "does not apply"),
])
def test_broken_docs_are_rejected_with_a_reason(breaks, why):
    with pytest.raises(research.Invalid, match=why):
        research.ingest(db.connect(":memory:"), CFG, raw(_broken(breaks)))


def test_nan_and_non_json_are_rejected():
    with pytest.raises(research.Invalid, match="NaN"):
        research.ingest(None, CFG, raw(doc()).replace(b'"p30": 0.1', b'"p30": NaN'), check=True)
    with pytest.raises(research.Invalid, match="not valid JSON"):
        research.ingest(None, CFG, b"# a markdown report", check=True)


def test_prompt_is_deterministic_and_complete():
    a, b = research.build_prompt(CFG, "2027-01"), research.build_prompt(CFG, "2027-01")
    assert a == b and "{{" not in a
    assert all(f"`{i}`" in a for i in INDS) and '"produced_by"' in a


def test_view_and_digest_average_sources_and_compute_change():
    con = db.connect(":memory:")
    research.ingest(con, CFG, raw(doc(month="2026-12", made="2026-12-01", score=1)))
    research.ingest(con, CFG, raw(doc(score=2)))
    research.ingest(con, CFG, raw(doc(by="gemini", score=3)))
    v = research.view(con, "IRN-USA", "2027-01-05")
    assert v["sources"] == ["claude", "gemini"] and v["scores"]["iran_leader_rhetoric"] == {"score": 2.5, "change": 1.5}
    d = research.digest_section(con, "IRN-USA", "2027-01-05")
    assert d["scores"]["nuclear_program"] == [2.5, 1.5] and d["next_30d"] == ["2027-01-20 IAEA Board meets"]
    assert research.digest_section(con, "IRN-ISR", "2027-01-05")["next_30d"] == []
    assert research.view(con, "IRN-USA", "2027-04-15") is None  # stale research is not shown


def test_fetch_loads_listed_files_and_refuses_odd_paths():
    files = {"latest.json": json.dumps({"files": ["2027-01/indicators.claude.json"]}),
             "2027-01/indicators.claude.json": json.dumps(doc())}
    base = "https://raw.example/research/"

    def handler(req):
        return httpx.Response(200, text=files[str(req.url)[len(base):]])

    cfg = {**CFG, "research": {"raw": base}}
    con = db.connect(":memory:")
    with httpx.Client(transport=httpx.MockTransport(handler)) as c:
        assert research.fetch(con, cfg, c) == 1
        assert research.fetch(con, cfg, c) == 0
        files["latest.json"] = json.dumps({"files": ["../../etc/passwd"]})
        with pytest.raises(research.Invalid, match="unexpected path"):
            research.fetch(con, cfg, c)
    assert research.fetch(con, {**CFG, "research": None}, None) == 0


def test_write_latest_lists_the_last_two_months(tmp_path):
    for m in ("2026-11", "2026-12", "2027-01"):
        (tmp_path / m).mkdir()
        (tmp_path / m / "indicators.claude.json").write_text("{}")
    (tmp_path / "00-indicators").mkdir()
    assert research.write_latest(tmp_path) == ["2026-12/indicators.claude.json", "2027-01/indicators.claude.json"]


def test_ai_sees_monthly_research_and_a_hidden_call_runs_without_it(monkeypatch):
    import pandas as pd
    from osint import llm, pipeline
    from tests.test_model import _steady
    cfg = config.load(config.ROOT / "config" / "test_dyads.yaml")
    days = pd.date_range("2025-01-01", "2026-06-30")
    con = db.connect(":memory:")
    _steady(con, "IRN-ISR", days)
    rows = [{"date_start": d.date().isoformat(), "date_end": d.date().isoformat(), "dyad": "IRN-ISR", "attacker": "ISR",
             "target": "IRN", "kind": "air", "description": "test", "citations": "x"} for d in days[120::90]]
    monkeypatch.setattr(pipeline.labels, "load", lambda: rows)
    monkeypatch.setattr(pipeline, "today", lambda: pd.Timestamp("2026-06-30"))
    monkeypatch.setattr(pipeline, "START", "2025-01-01")
    research.ingest(con, cfg, raw(doc(month="2026-06", made="2026-06-20", cfg=cfg)))
    seen = []

    def fake(cfg_, user):
        d = json.loads(user)
        seen.append("monthly" in d)
        out = {"dyad": d["dyad"], "p7": 0.1, "p30": 0.2, "p90": 0.3, "window": {"start": "2026-07-05", "end": "2026-07-20"},
               "confidence": "low", "drivers": [{"field": "regime", "direction": "up", "note": "x"}], "would_change": ["x"]}
        return json.dumps(out), "fake", 10, 10

    monkeypatch.setitem(llm.PROVIDERS, "gemini", fake)
    pipeline.run_forecast(con, cfg, order=["gemini"])
    assert seen == [True, False]  # main call with research, hidden call without
    f = con.execute("SELECT made_at, provider, digest FROM forecasts").fetchone()
    s = con.execute("SELECT * FROM forecast_shadow").fetchone()
    assert f["provider"] == "gemini" and "monthly" in json.loads(f["digest"])
    assert (s["made_at"], s["variant"], s["p30"], s["status"]) == (f["made_at"], "no_monthly", 0.2, "ok")
