"""Glue: labels -> features -> baseline -> digest -> LLM -> forecasts row; backtest report."""
import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd

from . import digest, features, labels, llm, model
from . import config

START = "2015-03-01"
TZ = ZoneInfo(os.environ.get("TZ", "Asia/Jerusalem"))


def today():
    return pd.Timestamp(datetime.now(TZ).date())


def frame(con, cfg, end, rows=None):
    rows = rows if rows is not None else labels.load()
    out = []
    for dyad in cfg["dyads"]:
        strikes = labels.strike_dates(rows, dyad)
        others = sorted({d for o in cfg["dyads"] if o != dyad for d in labels.strike_dates(rows, o)})
        f = features.with_targets(features.build(con, dyad, strikes, START, end, others=others,
                                                    iran_strikes=labels.iran_strike_dates(rows, dyad)), strikes)
        first = f["z_q4"].first_valid_index()
        if first is None:  # a newly added dyad with no history yet must not stop the others' forecasts
            continue
        # drop only the warm-up before z-scores exist; later NaNs (GDELT outages) stay as rows, read as neutral
        out.append(f[f.index >= first])
    if not out:
        raise model.NoData("no dyad has enough news history yet (the model needs about 90 days): copy the database "
                           "or run `python -m osint backfill`, see DEPLOY.md")
    return pd.concat(out)


DRIVER_TEXT = {"gdelt_daily.z_q4": ("z_q4", "Reports of military action between the two"),
               "gdelt_daily.z_r13": ("z_r13", "Threat statements between the two"),
               "gdelt_daily.z_r18": ("z_r18", "Reports of attacks between the two"),
               "wiki_z": ("z_wiki", "Wikipedia reading about the two")}


def baseline_drivers(row):
    zs = {k: (row[col], text) for k, (col, text) in DRIVER_TEXT.items()}
    top = sorted(((k, v, t) for k, (v, t) in zs.items() if pd.notna(v)), key=lambda kv: -abs(kv[1]))[:3]
    return [{"field": k, "direction": "up" if v > 0 else "down",
             "note": f"{t}: {abs(v):.1f} standard deviations {'above' if v > 0 else 'below'} the 90-day norm."}
            for k, v, t in top]


def run_forecast(con, cfg, order=None):
    t = today()
    rows = labels.load()
    labels.sync(con, rows)
    df = frame(con, cfg, t, rows)
    base = model.forecast_now(df, t)
    budget = cfg["llm"]["max_input_tokens"] - digest.tokens(llm.SYSTEM) - 20
    made = []
    for dyad, b in base.items():
        row = df[(df.index == t) & (df.dyad == dyad)].iloc[0]
        strike_rows = [r for r in labels.expand(rows) if r[1] == dyad and r[0] < t.date().isoformat()]
        dig = digest.trim(digest.build(con, cfg, dyad, row, b, t.date().isoformat(), strike_rows), budget)
        made_at = datetime.now(TZ).isoformat(timespec="seconds")
        out, provider, mdl, tin, tout, ms, status = llm.forecast(con, cfg, dig, order)
        if out and "monthly" in dig:
            shadow(con, cfg, dig, provider, made_at)
        if out:
            p, win, conf, drivers, changes = (out["p7"], out["p30"], out["p90"]), out["window"], out["confidence"], \
                out["drivers"], out["would_change"]
        else:
            p = (b["p7"], b["p30"], b["p90"])
            s, e = model.window(*p, t)
            win, conf, drivers = {"start": s, "end": e}, "low", baseline_drivers(row)
            changes = ["A direct strike, or an official threat of retaliation", "A sudden jump in reports of military action"]
        with con:
            con.execute(
                "INSERT INTO forecasts(made_at,dyad,provider,model,p7,p30,p90,window_start,window_end,confidence,"
                "drivers,changes,baseline_p7,baseline_p30,baseline_p90,digest,tokens_in,tokens_out,latency_ms,status) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (made_at, dyad, provider, mdl, *p, win["start"], win["end"],
                 conf, json.dumps(drivers), json.dumps(changes), b["p7"], b["p30"], b["p90"],
                 json.dumps(dig, ensure_ascii=False), tin, tout, ms, status))
        made.append((dyad, provider, p, status, digest.tokens(dig)))
    return made


def shadow(con, cfg, dig, provider, made_at):
    """Same provider, digest without the monthly research. Never shown; compared once there is enough history."""
    alt = {k: v for k, v in dig.items() if k != "monthly"}
    out, prov, mdl, *_, status = llm.forecast(con, cfg, alt, [provider])
    p = (out["p7"], out["p30"], out["p90"]) if out else (None, None, None)
    with con:
        con.execute("INSERT OR REPLACE INTO forecast_shadow VALUES(?,?,?,?,?,?,?,?,?)",
                    (made_at, dig["dyad"], "no_monthly", prov, mdl, *p, status))


# research/protocol.md: screen on 2019-23, confirm once on 2024+, and check the result without the 2026 war
# screen: leave-one-year-out over SCREEN_YEARS (changed 2026-12-15 from walk-forward 2019-2023, which held 2 onsets
# and trained on 1: see research/protocol.md). confirm windows stay walk-forward.
SCREEN_YEARS = list(range(2015, 2026))
WINDOWS = {"screen": None, "confirm": ("2024-01-01", None), "confirm_ex2026": ("2024-01-01", "2025-12-31")}
MIN_GAIN, MAX_LOSS = 0.01, 0.01


def experiment(con, cfg, add=(), drop=(), windows=("screen",)):
    """Skill with and without a feature change, per window and horizon. Returns (rows, verdict)."""
    df = frame(con, cfg, today())
    unknown = [c for c in [*add, *drop] if c not in df.columns]
    if unknown:
        raise model.NoData(f"unknown feature column {', '.join(unknown)}; build it in features.py first")
    base = list(features.FEATURES)
    cand = [f for f in base if f not in drop] + [a for a in add if a not in base]
    rows, years = [], None
    for w in windows:
        if w == "screen":
            bts = [model.cv_years(df, SCREEN_YEARS, features=fs) for fs in (base, cand)]
            years = by_year(*bts)
        else:
            start, end = WINDOWS[w]
            bts = [model.backtest(df, start, features=fs, test_end=end) for fs in (base, cand)]
        sk = [model.score(bt).query("regime == 'all'").set_index("h")["skill"] for bt in bts]
        for h in model.HORIZONS:
            rows.append({"window": w, "h": h, "base": sk[0][h], "new": sk[1][h], "delta": round(sk[1][h] - sk[0][h], 3)})
    ok = all(r["delta"] >= MIN_GAIN for r in rows if r["h"] == 30) and all(r["delta"] >= -MAX_LOSS for r in rows)
    return pd.DataFrame(rows), "keep" if ok else "drop", years


def by_year(base_bt, new_bt, h=30):
    """Brier change per held-out year at horizon h (negative = the candidate helped), with that year's events."""
    out = []
    for yr, b in base_bt[base_bt.h == h].groupby(base_bt.date.dt.year):
        n = new_bt[(new_bt.h == h) & (new_bt.date.dt.year == yr)]
        out.append({"year": yr, "event_days": int(b.y.sum()), "brier_base": round(model.brier(b.p, b.y), 4),
                    "brier_new": round(model.brier(n.p, n.y), 4)})
    return pd.DataFrame(out)


def backtest_report(con, cfg, test_start="2024-01-01"):
    df = frame(con, cfg, today())
    bt = model.backtest(df, test_start)
    sc = model.score(bt)
    out = config.db_path().parent / "reports"  # beside the DB: the only writable path in the container
    out.mkdir(parents=True, exist_ok=True)
    lines = [f"# Backtest (walk-forward, monthly refit, test from {test_start})", "",
             f"Rows: {len(df)} dyad-days, {df.index.min().date()} to {df.index.max().date()}.", "",
             "Skill = 1 - Brier / Brier(base rate of the training window). > 0 beats the base rate.", "",
             "```", sc.to_string(index=False), "```", ""]
    for h in model.HORIZONS:
        lines += [f"## Calibration, {h}-day", "", "```", model.calibration(bt, h).to_string(), "```", ""]
    (out / "backtest.md").write_text("\n".join(lines), encoding="utf-8")
    bt.to_csv(out / "backtest_rows.csv", index=False)
    return sc, bt


def forecast_due(con, cfg, now):
    """Twice a day at fixed times; every 6 h / 4 h when the latest risk is high (config thresholds)."""
    f = cfg["forecast"]
    last = con.execute("SELECT max(made_at) FROM forecasts").fetchone()[0]
    if not last:
        return True
    last = datetime.fromisoformat(last)
    p7 = con.execute("SELECT max(p7) FROM forecasts WHERE made_at >= ?",
                     ((last - pd.Timedelta(hours=1)).isoformat(),)).fetchone()[0] or 0
    recent = con.execute("SELECT max(date) FROM strike_days").fetchone()[0]
    hours_since_strike = (now - datetime.fromisoformat(recent).replace(tzinfo=now.tzinfo)).total_seconds() / 3600 \
        if recent else 1e9
    if p7 >= f["every_4h_if_p7"] or hours_since_strike <= f["every_4h_if_strike_within_h"]:
        return now - last >= pd.Timedelta(hours=4)
    if p7 >= f["every_6h_if_p7"]:
        return now - last >= pd.Timedelta(hours=6)
    for day in (now.date() - pd.Timedelta(days=1), now.date()):
        for hhmm in f["times"]:
            slot = datetime.combine(day, datetime.strptime(hhmm, "%H:%M").time(), now.tzinfo)
            if last < slot <= now:
                return True
    return False
