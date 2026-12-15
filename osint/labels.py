"""Strike-day labels from config/strike_days.csv (hand-curated, cited, reviewed in git)."""
import csv
from datetime import date, timedelta

import pandas as pd

from .config import ROOT

CSV = ROOT / "config" / "strike_days.csv"
KILLINGS = ROOT / "config" / "senior_killings.csv"
VOWS = ROOT / "config" / "retaliation_vows.csv"
DEPARTURES = ROOT / "config" / "us_departures.csv"
IAEA = ROOT / "config" / "iaea_resolutions.csv"
BOARD = ROOT / "config" / "iaea_board_meetings.csv"
DEADLINES = ROOT / "config" / "us_deadlines.csv"
EXPIRIES = ROOT / "config" / "agreement_expiries.csv"
BREAKDOWNS = ROOT / "config" / "talks_breakdowns.csv"
BEIRUT = ROOT / "config" / "beirut_strikes.csv"
WARNINGS = ROOT / "config" / "imminence_warnings.csv"
MEETINGS = ROOT / "config" / "leader_meetings.csv"
CARRIERS = ROOT / "config" / "carrier_presence.csv"
SURGES = ROOT / "config" / "surge_events.csv"
AIRDEF = ROOT / "config" / "air_defense_events.csv"
HEU = ROOT / "config" / "iaea_heu.csv"
NUCSITE = ROOT / "config" / "nuclear_site_alerts.csv"
NUCDL = ROOT / "config" / "nuclear_deadlines.csv"
HOMEFRONT = ROOT / "config" / "homefront_guidance.csv"
IAEA_ACCESS = ROOT / "config" / "iaea_access_restrictions.csv"
DSCA = ROOT / "config" / "dsca_israel.csv"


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


def killings_known(dyad, path=KILLINGS):
    """Dates on which a senior-figure killing by the dyad's other state became public (date_known)."""
    other = dyad.split("-")[1] if "-" in dyad else None
    with open(path, encoding="utf-8", newline="") as f:  # own reader: tests stub load() for strike labels
        rows = list(csv.DictReader(f))
    return sorted({r["date_known"] for r in rows if other and other in r["by"].split("+")})


def killed_within(index, known, w=14):
    """1 if a killing became public in [t-w, t-1]: known on the morning of t."""
    return (recent_count(index, known, w) > 0).astype(float)


def killed_decay(index, known, tau=10, cap=3650):
    """exp(-days/tau) since the last killing made public before t."""
    import numpy as np
    return np.exp(-days_since(index, known, cap) / tau)


def iran_strike_dates(rows, dyad):
    """Days Iran struck the dyad's other state (attacker IRN), from the strike labels."""
    return sorted({e[0] for e in expand(rows) if e[1] == dyad and e[2] == "IRN"})


def vow_open(index, dyad, iran_strikes, max_days=90, path=VOWS):
    """1 on t if an Iranian vow against the dyad's other state was made before t, Iran has not struck that
    state from the vow day through t-1, and the vow is at most max_days old."""
    other = dyad.split("-")[1] if "-" in dyad else None
    with open(path, encoding="utf-8", newline="") as f:
        vows = sorted(pd.Timestamp(r["vow_date"]) for r in csv.DictReader(f) if r["against"] == other)
    hits = pd.to_datetime(sorted(iran_strikes))
    out = pd.Series(0.0, index=index)
    for v in vows:
        after = hits[hits >= v]
        end = min(v + pd.Timedelta(days=max_days), after[0] if len(after) else pd.Timestamp.max)
        out[(index > v) & (index <= end)] = 1.0   # the strike day itself is still open (it is in t-1's future)
    return out


def departures_known(path=DEPARTURES):
    """Dates a US ordered or authorized departure from a listed regional post was announced (all dyads)."""
    with open(path, encoding="utf-8", newline="") as f:
        return sorted({r["date_known"] for r in csv.DictReader(f)})


def iaea_resolution(index, w=30, path=IAEA):
    """Highest ordinal (1 censure, 2 non-compliance, 3 UNSC referral) of Board resolutions in [t-w, t-1], else 0."""
    with open(path, encoding="utf-8", newline="") as f:
        res = [(pd.Timestamp(r["date"]), int(r["ordinal"])) for r in csv.DictReader(f)]
    out = pd.Series(0.0, index=index)
    for d, o in res:
        m = (index > d) & (index <= d + pd.Timedelta(days=w))
        out[m] = out[m].clip(lower=o)
    return out


def iaea_board_week(index, ahead=6, path=BOARD):
    """1 if a regular IAEA Board meeting starts in [t, t+ahead]. Regular dates are published a year ahead, so this
    looks forward without leaking; special sessions are called at short notice and are left out."""
    with open(path, encoding="utf-8", newline="") as f:
        starts = [pd.Timestamp(r["date"]) for r in csv.DictReader(f) if r["kind"] == "regular"]
    out = pd.Series(0.0, index=index)
    for d in starts:
        out[(index >= d - pd.Timedelta(days=ahead)) & (index <= d)] = 1.0
    return out


def us_deadline(index, due=None, path=DEADLINES):
    """1 while a public US deadline to Iran is open: from the day after it became public until it was resolved
    (deal, walk-out, strike) or 30 days past expiry. With due=k, only when expiry is k days away or past."""
    with open(path, encoding="utf-8", newline="") as f:
        rows = [(pd.Timestamp(r["date_known"]), pd.Timestamp(r["expiry"]), pd.Timestamp(r["resolved"]))
                for r in csv.DictReader(f)]
    out = pd.Series(0.0, index=index)
    for known, exp, res in rows:
        m = (index > known) & (index <= min(res, exp + pd.Timedelta(days=30)))
        if due is not None:
            m &= index >= exp - pd.Timedelta(days=due)
        out[m] = 1.0
    return out


def expiry_near(index, dyad, w=14, path=EXPIRIES):
    """1 when a fixed-term agreement covering the dyad expires within w days or expired up to w days ago,
    counted only after its expiry date was public and until it was extended, replaced or resolved."""
    out = pd.Series(0.0, index=index)
    with open(path, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if dyad not in r["dyads"].split():
                continue
            known, exp = pd.Timestamp(r["date_known"]), pd.Timestamp(r["expiry"])
            end = exp + pd.Timedelta(days=w)
            if r["resolved"]:
                end = min(end, pd.Timestamp(r["resolved"]))
            out[(index > known) & (index >= exp - pd.Timedelta(days=w)) & (index <= end)] = 1.0
    return out


def breakdowns_known(path=BREAKDOWNS):
    """Days a talks breakdown became public: round cancelled, party withdrew, proposal rejected, deal declared over."""
    with open(path, encoding="utf-8", newline="") as f:
        return sorted({r["date_known"] for r in csv.DictReader(f)})


def beirut_strike_days(path=BEIRUT):
    """Every day Israel struck Beirut (ranges expanded); reported the same day."""
    out = set()
    with open(path, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            out.update(d.date().isoformat() for d in pd.date_range(r["date_start"], r["date_end"]))
    return sorted(out)


def warnings_known(dyad, path=WARNINGS):
    """Days a US or Israeli official was reported saying a strike within the dyad is imminent or days away."""
    with open(path, encoding="utf-8", newline="") as f:
        return sorted({r["date_known"] for r in csv.DictReader(f) if r["dyad"] == dyad})


def meetings_known(path=MEETINGS):
    """Days the US president and Israeli PM met in person with Iran publicly on the agenda (reported the same day)."""
    with open(path, encoding="utf-8", newline="") as f:
        return sorted({r["date_known"] for r in csv.DictReader(f)})


def carriers_present(index, path=CARRIERS):
    """US carriers in CENTCOM waters or the Eastern Mediterranean on t-1 (counts by day, end date inclusive)."""
    n = pd.Series(0.0, index=pd.DatetimeIndex(index))
    with open(path, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            days = pd.date_range(r["date_start"], r["date_end"]) + pd.Timedelta(days=1)  # known on t-1 -> usable at t
            n.loc[n.index.isin(days)] += 1
    return n


def surges_known(path=SURGES):
    """Days a carrier or bomber deployment to CENTCOM or Diego Garcia framed as about Iran was announced."""
    with open(path, encoding="utf-8", newline="") as f:
        return sorted({r["date_known"] for r in csv.DictReader(f)})


def airdef_known(path=AIRDEF):
    """Days a new US THAAD or Patriot deployment to Israel, Jordan or the Gulf was announced."""
    with open(path, encoding="utf-8", newline="") as f:
        return sorted({r["date_known"] for r in csv.DictReader(f)})


def nucsite_known(path=NUCSITE):
    """Days a public report of new enrichment activity or construction at Fordow, Natanz, Isfahan or a new site appeared."""
    with open(path, encoding="utf-8", newline="") as f:
        return sorted({r["date_known"] for r in csv.DictReader(f)})


US_ELECTIONS = ["2014-11-04", "2016-11-08", "2018-11-06", "2020-11-03", "2022-11-08", "2024-11-05", "2026-11-03"]


def election_window(index, before=45, after=14, dates=US_ELECTIONS):
    """1 from `before` days before to `after` days after a US federal general election (fixed calendar, known in advance)."""
    idx = pd.DatetimeIndex(index); out = pd.Series(0.0, index=idx)
    for e in pd.to_datetime(dates):
        out[(idx >= e - pd.Timedelta(days=before)) & (idx <= e + pd.Timedelta(days=after))] = 1.0
    return out


def dates_known(path, keep=lambda r: True):
    """date_known of every row of a hand-coded event file that passes keep."""
    with open(path, encoding="utf-8", newline="") as f:
        return sorted({r["date_known"] for r in csv.DictReader(f) if keep(r)})


def nuclear_deadline_left(index, cap=120, path=NUCDL):
    """Days until the next legal nuclear deadline public by t-1 and not yet passed (deadline day itself = 0), capped."""
    with open(path, encoding="utf-8", newline="") as f:
        rows = [(pd.Timestamp(r["date_known"]), pd.Timestamp(r["deadline"])) for r in csv.DictReader(f)]
    out = []
    for t in pd.DatetimeIndex(index):
        left = [(d - t).days for k, d in rows if k < t and d >= t]
        out.append(min(min(left), cap) if left else cap)
    return pd.Series(out, index=index, dtype=float)


def heu_known(index, path=HEU):
    """kg of 60% uranium in the latest IAEA report published by t-1 (0 before the first), and the change from the report before it."""
    kg = pd.Series(0.0, index=pd.DatetimeIndex(index)); chg = kg.copy(); prev = 0.0
    with open(path, encoding="utf-8", newline="") as f:
        for r in sorted(csv.DictReader(f), key=lambda r: r["date_known"]):
            on = kg.index > pd.Timestamp(r["date_known"])
            kg[on] = float(r["kg_60"]); chg[on] = float(r["kg_60"]) - prev; prev = float(r["kg_60"])
    return kg, chg
