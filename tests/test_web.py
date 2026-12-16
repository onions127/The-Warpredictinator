import json
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from osint import config, db, web

CFG = config.load(config.ROOT / "config" / "dyads.yaml")


@pytest.fixture
def dbfile(tmp_path):
    path = tmp_path / "t.db"
    con = db.connect(path)
    now = datetime.now(web.TZ)
    old = now - timedelta(days=10)
    for made, p7 in ((old, 0.6), (now, 0.2)):
        con.execute(
            "INSERT INTO forecasts(made_at,dyad,provider,model,p7,p30,p90,window_start,window_end,confidence,drivers,"
            "changes,baseline_p7,baseline_p30,baseline_p90,status) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (made.isoformat(timespec="seconds"), "IRN-ISR", "none", None, p7, 0.3, 0.5,
             (made.date() + timedelta(days=8)).isoformat(), (made.date() + timedelta(days=30)).isoformat(), "low",
             json.dumps([{"field": "gdelt_daily.z_q4", "direction": "up", "note": "Reports of military action rose."}]),
             json.dumps(["A direct strike"]), 0.1, 0.25, 0.45, "baseline-only"))
    con.execute("INSERT INTO strike_days(date,dyad,attacker,target,kind,description,citations) VALUES(?,?,?,?,?,?,?)",
                ((old.date() + timedelta(days=3)).isoformat(), "IRN-ISR", "ISR", "IRN", "air", "test strike", "x"))
    con.execute("INSERT INTO source_runs(source,started_at,finished_at,rows,ok,error) VALUES(?,?,?,?,?,?)",
                ("gdelt_live", db.now(), db.now(), 10, 1, None))
    con.commit()
    con.close()
    return path


def client(dbfile, public):
    return TestClient(web.create_app(public=public, db_path=dbfile, cfg=CFG))


def test_dyad_page_renders_forecast_and_scores_closed_window(dbfile):
    html = client(dbfile, False).get("/dyad/IRN-ISR").text
    assert "30 in 100" in html                      # hero sentence from p30
    assert "Reports of military action rose." in html
    assert '<span class="hit">Strike</span>' in html  # 10-day-old 7-day call, strike on day 3 -> resolved
    assert "Open until" in html                      # today's call is still open
    assert "Last direct strike 7 days ago" in html and "badge active" in html


def test_private_profile_has_admin(dbfile):
    r = client(dbfile, False).get("/admin")
    assert r.status_code == 200 and "Collectors" in r.text


def test_public_profile_rejects_admin_and_serves_read_only_views(dbfile):
    c = client(dbfile, True)
    assert c.get("/admin").status_code == 404
    assert c.get("/dyad/IRN-ISR").status_code == 200
    assert c.get("/methodology").status_code == 200
    assert 'href="/admin"' not in c.get("/dyad/IRN-USA").text


def test_opensky_only_on_the_private_profile(dbfile):
    for path in ("/dyad/IRN-ISR", "/methodology"):
        assert "OpenSky" not in client(dbfile, True).get(path).text
        assert "OpenSky" in client(dbfile, False).get(path).text


def test_unknown_dyad_is_404_and_headers_are_set(dbfile):
    r = client(dbfile, True).get("/dyad/XXX")
    assert r.status_code == 404
    assert "frame-ancestors 'none'" in r.headers["content-security-policy"]


def test_public_rate_limit(dbfile, monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_PER_MIN", "3")
    c = client(dbfile, True)
    codes = [c.get("/healthz").status_code for _ in range(4)]
    assert codes == [200, 200, 200, 429]


def test_empty_db_shows_no_forecast_state(tmp_path):
    path = tmp_path / "e.db"
    db.connect(path).close()
    html = client(path, False).get("/dyad/IRN-USA").text
    assert "No forecast yet" in html


def test_web_active_days_matches_features():
    from osint import features
    assert web.ACTIVE_DAYS == features.ACTIVE_DAYS


def test_public_env_switch_fails_closed(dbfile, monkeypatch):
    for value, admin in (("1", 404), ("true", 404), ("yes", 404), ("0", 200), ("", 200)):
        monkeypatch.setenv("OSINT_PUBLIC", value)
        app = TestClient(web.create_app(db_path=dbfile, cfg=CFG))
        assert app.get("/admin").status_code == admin, value


# Regression: ISSUE-001 — Windows' built-in PUBLIC=C:\Users\Public switched local runs to the public profile
# Found by /qa on 2026-12-14
# Report: .gstack/qa-reports/qa-report-osint-dashboard-2026-12-14.md
def test_windows_public_folder_variable_does_not_hide_admin(dbfile, monkeypatch):
    monkeypatch.delenv("OSINT_PUBLIC", raising=False)
    monkeypatch.setenv("PUBLIC", r"C:\Users\Public")
    app = TestClient(web.create_app(db_path=dbfile, cfg=CFG))
    assert app.get("/admin").status_code == 200



def test_score_window_edges():
    made = datetime(2026, 3, 1, 8, 0)
    row = {"made_at": made.isoformat(), "p7": 0.5, "baseline_p7": 0.2}
    d = lambda n: made.date() + timedelta(days=n)
    assert web.score([row], [d(0)], d(30))[0]["outcome"] == "none"      # the forecast day itself is not in the window
    assert web.score([row], [d(7)], d(30))[0]["outcome"] == "strike"    # the 7th day is
    assert web.score([row], [d(8)], d(30))[0]["outcome"] == "none"
    assert web.score([row], [], d(7))[0]["outcome"] == "open"           # still open on its last day
    assert web.score([row], [], d(8))[0]["brier"] == 0.25


def test_public_pages_are_cached_private_pages_are_live(dbfile):
    pub, priv = client(dbfile, True), client(dbfile, False)
    before_pub, before_priv = pub.get("/dyad/IRN-ISR").text, priv.get("/dyad/IRN-ISR").text
    con = db.connect(dbfile)
    con.execute("UPDATE forecasts SET p30 = 0.97")
    con.commit()
    con.close()
    assert pub.get("/dyad/IRN-ISR").text == before_pub          # 60 s cache: load stays off the DB
    assert "97 in 100" in priv.get("/dyad/IRN-ISR").text != before_priv


def test_monthly_research_section_shows_scores_events_and_escapes_text(dbfile):
    from datetime import date as d_
    from osint import research
    from tests.test_research import doc, raw
    today = datetime.now(web.TZ).date()
    month = today.isoformat()[:7]
    made = max(d_.fromisoformat(month + "-01"), today - timedelta(days=3)).isoformat()
    x = doc(month=month, made=made)
    x["summary"]["IRN-ISR"] = "Talks <script>alert(1)</script> stalled this month, threats rose."
    con = db.connect(dbfile)
    research.ingest(con, CFG, raw(x))
    con.close()
    html = client(dbfile, True).get("/dyad/IRN-ISR").text
    assert "This month" in html and "Iran&#39;s threats" in html and "(higher is calmer)" in html
    assert "<script>alert" not in html and "&lt;script&gt;" in html
    assert CFG["research"]["web"] + month in html
