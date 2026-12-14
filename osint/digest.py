"""Compact JSON of pre-computed aggregates: the only thing the LLM sees."""
import json
import math

import pandas as pd

from . import research
from .sources import ALL

# lowest priority first: trimmed in this order when over the token cap
TRIM_ORDER = ["air", "advisories", "headlines", "monthly", "brent", "wiki_z", "recent_strikes", "gdelt_live", "gdelt_daily"]


def tokens(obj):
    """Conservative estimate (~3.5 chars/token for JSON); the provider's real count is logged."""
    s = obj if isinstance(obj, str) else json.dumps(obj, separators=(",", ":"), ensure_ascii=False)
    return math.ceil(len(s) / 3.5)


def _r(x, n=2):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(float(x), n)


def _latest(con, dyad, name):
    r = con.execute("SELECT ts, value FROM signals WHERE dyad=? AND name=? ORDER BY ts DESC LIMIT 1",
                    (dyad, name)).fetchone()
    return (r[0], r[1]) if r else (None, None)


def _live_ratio(con, dyad, name, today):
    """GDELT 2.0 count over the last ~24h vs the 28-day daily mean."""
    rows = dict(con.execute(
        "SELECT ts, sum(value) FROM signals WHERE dyad=? AND name IN (?, ?) AND ts >= date(?, '-29 day') GROUP BY ts",
        (dyad, f"g2_ab_{name}", f"g2_ba_{name}", today)).fetchall())
    hist = [v for ts, v in rows.items() if ts < today]
    last = rows.get(today, 0) + rows.get((pd.Timestamp(today) - pd.Timedelta(days=1)).date().isoformat(), 0) / 2
    mean = sum(hist) / len(hist) if hist else None
    return {"last24h": _r(last, 0), "mean_day": _r(mean, 1), "ratio": _r(last / mean) if mean else None}


def build(con, cfg, dyad, feat_row, baseline, today, strike_rows):
    d = cfg["dyads"][dyad]
    a, b = d["a"], d["b"]
    out = {
        "dyad": dyad, "as_of": today,
        "question": f"P(direct {a}-{b} state-on-state strike day within 7/30/90 days)",
        "regime": "active" if feat_row["active"] else "quiet",
        "days_since_strike": int(round(math.expm1(feat_row["log_days_since"]))),
        "baseline": {k: _r(v, 3) for k, v in baseline.items()},
        "gdelt_daily": {k: _r(feat_row[k]) for k in ("z_q4", "z_r13", "z_r18", "z_all", "gold7", "tone7")},
        "gdelt_live": {k: _live_ratio(con, dyad, k, today) for k in ("n_q4", "n_r13", "n_r18_20")},
        "wiki_z": _r(feat_row["z_wiki"]),
        "ceasefire_events": {k: None if pd.isna(feat_row[c]) else int(round(math.expm1(feat_row[c])))
                             for k, c in (("last_7d", "log_deesc7"), ("since_last_strike", "log_deesc_since"))},
        "recent_strikes": [f"{r[0]} {r[2]}->{r[3]}: {r[5][:70]}" for r in strike_rows[-3:]],
    }
    ts, brent = _latest(con, ALL, "brent")
    if ts:
        out["brent"] = {"usd": _r(brent), "chg5": _r(feat_row["brent_chg5"], 3),
                        "age_days": (pd.Timestamp(today) - pd.Timestamp(ts)).days}
    h = dict(con.execute("SELECT ts, value FROM signals WHERE dyad=? AND name='headlines' AND ts >= date(?, '-7 day')",
                         (dyad, today)).fetchall())
    if h:
        out["headlines"] = {"today": int(h.get(today, 0)), "mean_7d": _r(sum(h.values()) / 7, 1)}
    adv = {}
    own = [cfg["countries"][c]["advisory"] for c in (a, b)]
    for code in own + [c for c in cfg["advisory_watch"] if c not in own]:
        if code:
            _, lvl = _latest(con, ALL, f"adv_{code}")
            _, age = _latest(con, ALL, f"adv_age_{code}")
            if lvl is not None:
                adv[code] = {"level": int(lvl), "changed_days_ago": int(age) if age is not None else None}
    if adv:
        out["advisories"] = adv
    air = {}
    for c in (a, b):
        if cfg["countries"][c].get("bbox"):
            ts, n = _latest(con, ALL, f"air_{c}")
            if ts:
                air[c] = {"airborne": int(n), "at": ts}
    _, mil = _latest(con, ALL, "air_mil")
    if mil is not None:
        air["us_mil_callsigns_region"] = int(mil)
    if air:
        out["air"] = air
    monthly = research.digest_section(con, dyad, today)
    if monthly:
        out["monthly"] = monthly
    return out


def trim(dig, budget):
    """Drop lowest-priority fields until the digest fits `budget` tokens."""
    dig, dropped = dict(dig), []
    for k in TRIM_ORDER:
        if tokens(dig) <= budget:
            break
        if k in dig:
            dig.pop(k)
            dropped.append(k)
    if tokens(dig) > budget:
        raise ValueError(f"digest still {tokens(dig)} tokens after trimming")
    if dropped:
        dig["trimmed"] = dropped
    return dig


def fields(dig, prefix=""):
    """Every dotted key path in the digest (what a driver may reference)."""
    out = set()
    for k, v in dig.items():
        p = f"{prefix}{k}"
        out.add(p)
        if isinstance(v, dict):
            out |= fields(v, p + ".")
    return out
