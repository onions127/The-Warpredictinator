"""Strike-day labels from config/strike_days.csv (hand-curated, cited, reviewed in git)."""
import csv
from datetime import date, timedelta

import pandas as pd

from .config import ROOT

CSV = ROOT / "config" / "strike_days.csv"


def load(path=CSV):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def expand(rows):
    """One (date, dyad, attacker, target, kind, description, citations) per day of each range."""
    out = []
    for r in rows:
        d, end = date.fromisoformat(r["date_start"]), date.fromisoformat(r["date_end"])
        if end < d:
            raise ValueError(f"date_end before date_start: {r}")
        while d <= end:
            out.append((d.isoformat(), r["dyad"], r["attacker"], r["target"], r["kind"], r["description"], r["citations"]))
            d += timedelta(days=1)
    return out


def sync(con, rows):
    with con:
        con.execute("DELETE FROM strike_days")
        con.executemany("INSERT OR REPLACE INTO strike_days VALUES(?,?,?,?,?,?,?)", expand(rows))


def strike_dates(rows, dyad):
    return sorted({e[0] for e in expand(rows) if e[1] == dyad})


def targets(index, strikes, h):
    """y[t] = 1 if any strike day in (t, t+h]. NaN where the window passes the last known day."""
    s = pd.Series(0, index=index, dtype=float)
    s.loc[s.index.isin(pd.to_datetime(strikes))] = 1
    # future window max: reverse rolling over the next h days, excluding t itself
    fut = s[::-1].rolling(h, min_periods=h).max()[::-1].shift(-1)
    return fut


def recent_count(index, strikes, w):
    """Strike days in [t-w, t), i.e. known on the morning of t."""
    st = pd.to_datetime(sorted(strikes)).values
    hi = st.searchsorted(index.values, side="left")
    lo = st.searchsorted((index - pd.Timedelta(days=w)).values, side="left")
    return pd.Series(hi - lo, index=index, dtype=float)


def days_since(index, strikes, cap=3650):
    """Days since the last strike day strictly before t (as known on the morning of t)."""
    st = pd.to_datetime(sorted(strikes))
    out = []
    for t in index:
        prev = st[st < t]
        out.append(min((t - prev[-1]).days, cap) if len(prev) else cap)
    return pd.Series(out, index=index, dtype=float)
