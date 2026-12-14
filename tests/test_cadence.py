from datetime import datetime
from zoneinfo import ZoneInfo

from osint import config, db, pipeline

CFG = config.load(config.ROOT / "config" / "dyads.yaml")
TZ = ZoneInfo("Asia/Jerusalem")


def _con(last=None, p7=0.0, strike=None):
    con = db.connect(":memory:")
    if last:
        con.execute("INSERT INTO forecasts(made_at, dyad, p7) VALUES(?,?,?)", (last, "IRN-ISR", p7))
    if strike:
        con.execute("INSERT INTO strike_days(date, dyad, attacker) VALUES(?,?,?)", (strike, "IRN-ISR", "IRN"))
    return con


def at(s):
    return datetime.fromisoformat(s).replace(tzinfo=TZ)


def test_first_run_is_due():
    assert pipeline.forecast_due(_con(), CFG, at("2026-12-14T10:00"))


def test_low_risk_waits_for_fixed_slots():
    con = _con("2026-12-14T08:01:00+02:00", 0.05, "2026-01-01")
    assert not pipeline.forecast_due(con, CFG, at("2026-12-14T19:59"))
    assert pipeline.forecast_due(con, CFG, at("2026-12-14T20:00"))


def test_high_risk_every_6h_then_4h():
    con = _con("2026-12-14T08:00:00+02:00", 0.3, "2026-01-01")
    assert not pipeline.forecast_due(con, CFG, at("2026-12-14T13:59"))
    assert pipeline.forecast_due(con, CFG, at("2026-12-14T14:00"))
    con = _con("2026-12-14T08:00:00+02:00", 0.6, "2026-01-01")
    assert pipeline.forecast_due(con, CFG, at("2026-12-14T12:00"))


def test_recent_strike_forces_4h():
    con = _con("2026-12-14T08:00:00+02:00", 0.05, "2026-12-13")
    assert pipeline.forecast_due(con, CFG, at("2026-12-14T12:00"))
