"""Render the dashboard template with SAMPLE data for design review: uv run python design/render_prototype.py"""
import math
from datetime import date, timedelta
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from osint.charts import series_svg

ROOT = Path(__file__).resolve().parent.parent
env = Environment(loader=FileSystemLoader(ROOT / "osint" / "templates"), autoescape=True)
today = date(2026, 12, 14)
start = today - timedelta(days=365)
pts = [(start + timedelta(days=i), min(0.95, 0.18 + 0.12 * math.sin(i / 23) + (0.4 if 75 < i < 140 or 200 < i < 230 else 0)
        + 0.015 * math.sin(i / 5))) for i in range(0, 366, 2)]
strikes = [date(2026, 2, 28) + timedelta(days=i) for i in range(39)] + [date(2026, 6, 7), date(2026, 6, 8)]
pct = lambda p: f"{round(p * 100)}%"
rows = [{"h": h, "p": p, "b": b, "pct": pct(p), "bpct": pct(b)} for h, p, b in [(7, 0.06, 0.04), (30, 0.21, 0.17), (90, 0.44, 0.39)]]
ctx = dict(
    sample=True, inline_css=(ROOT / "osint" / "static" / "style.css").read_text(encoding="utf-8"),
    nav=[{"id": "IRN-ISR", "label": "Iran–Israel"}, {"id": "IRN-USA", "label": "Iran–US"}], current="IRN-ISR",
    dyad={"label": "Iran–Israel", "a": "Iran", "b": "Israel"},
    regime={"active": False, "days_since": 189, "last": "8 Jun 2026, Israeli strikes on Iranian military sites"},
    f={"rows": rows, "window": "23 Dec to 13 Jan", "confidence": "low", "made": "14 Dec 2026, 08:00",
       "by": "Gemini, checked against the statistics", "ai": True,
       "drivers": [
           {"field": "gdelt_daily.z_q4", "direction": "up", "note": "Material-conflict events between the two states are 2.4 standard deviations above their 90-day norm."},
           {"field": "gdelt_live.n_r13.ratio", "direction": "up", "note": "Threat statements in the last 24 hours run at 1.8× the daily average."},
           {"field": "days_since_strike", "direction": "down", "note": "Six months without a direct strike; quiet spells tend to persist."}],
       "changes": ["Israeli cabinet approval of strikes, or a US statement backing them",
                   "A drop in airborne traffic over Iran (airspace closing)",
                   "A direct strike on either side resets the regime to active"]},
    series=series_svg(pts, strikes, start, today),
    score={"short": "slightly better than guessing", "text": "42 forecasts scored. Brier 0.071 vs 0.083 for the base rate (skill +0.14). Sample figures."},
    log=[{"made": "14 Dec 08:00", "pct": "6%", "outcome": "open", "closes": "21 Dec", "brier": None},
         {"made": "13 Dec 20:00", "pct": "7%", "outcome": "open", "closes": "20 Dec", "brier": None},
         {"made": "6 Dec 08:00", "pct": "5%", "outcome": "none", "brier": "0.003"},
         {"made": "2 Jun 08:00", "pct": "31%", "outcome": "strike", "brier": "0.476"},
         {"made": "1 Jun 20:00", "pct": "18%", "outcome": "strike", "brier": "0.672"}],
    freshness=[{"name": "GDELT events (15 min)", "age": "11 min", "ok": True},
               {"name": "Travel advisories", "age": "5 h", "ok": True},
               {"name": "OpenSky air traffic", "age": "48 min", "ok": True},
               {"name": "Brent (EIA)", "age": "6 days", "ok": False, "status": "Lags at source"},
               {"name": "Wikipedia pageviews", "age": "1 day", "ok": True},
               {"name": "News headlines", "age": "42 min", "ok": True}],
)
out = ROOT / "design" / "prototype.html"
out.write_text(env.get_template("dyad.html").render(**ctx), encoding="utf-8")
# active-regime state, to check high numbers
ctx.update(current="IRN-USA", dyad={"label": "Iran–US", "a": "Iran", "b": "the US"},
           regime={"active": True, "days_since": 0, "last": None})
ctx["f"] = dict(ctx["f"], window="15 to 21 Dec", confidence="medium",
                rows=[{"h": h, "p": p, "b": b, "pct": pct(p), "bpct": pct(b)} for h, p, b in [(7, 0.58, 0.51), (30, 0.81, 0.77), (90, 0.92, 0.9)]])
(ROOT / "design" / "prototype-usa.html").write_text(env.get_template("dyad.html").render(**ctx), encoding="utf-8")
print(out)
