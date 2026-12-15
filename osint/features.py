"""Daily per-dyad feature table. Every row t uses only data published by end of t-1."""
import numpy as np
import pandas as pd

from . import labels

# log_s30/log_s365/o30 = recent strike history (own dyad, other dyads). Added after the first backtest predicted
# far too low in 2024-26; they fix 30/90-day calibration and keep the three horizons consistent with each other.
FEATURES = ["z_q4", "z_r13", "z_r18", "z_all", "gold7", "tone7", "z_wiki", "brent_chg5",
            "log_days_since", "active", "log_s30", "log_s365", "o30", "homefront2"]
# homefront2 (Tier 2 #15) kept 2026-12-15: screen 30d +0.016, confirm +0.010 / ex-2026 +0.012. Hand-coded:
# config/homefront_guidance.csv must get a row the day Home Front Command tightens guidance, or it reads 0 live.
# log_deesc7 / log_deesc_since (GDELT ceasefire/truce/retreat events) are built but NOT model inputs: in the walk-forward
# test (2026-12-14) they added +0.02 skill at 30 days, cost -0.07 at 90 days, and did not fix post-war over-calling.
# They go to the LLM digest instead, where a ceasefire can be read in context.
ACTIVE_DAYS = 30
BRENT_LAG_DAYS = 7


def _signals(con, dyad, prefix):
    df = pd.read_sql_query(
        "SELECT ts, name, value FROM signals WHERE dyad=? AND (name LIKE ? OR name LIKE 'wiki:%')",
        con, params=(dyad, prefix + "%"))
    if df.empty:
        return pd.DataFrame()
    df["ts"] = pd.to_datetime(df["ts"].str[:10])
    return df.pivot_table(index="ts", columns="name", values="value", aggfunc="sum")


def _z(x, short=7, long=90):
    """z-score of the trailing `short`-day sum against the previous `long` days of such sums.
    Up to 2 unknown days in a week are filled with the week's mean (yesterday's file is often not out yet)."""
    s = x.rolling(short, min_periods=short - 2).mean() * short
    base = s.shift(short).rolling(long, min_periods=long // 2)
    return ((s - base.mean()) / base.std().replace(0, np.nan)).clip(-10, 10)


def gdelt_outages(con, idx):
    """Days with no GDELT daily file after the first one: gaps (GDELT's 2025-06-15..07-01 outage) and the
    not-yet-published tail. Their counts are unknown, not zero."""
    seen = pd.to_datetime([r[0].rsplit("/", 1)[1][:8] for r in con.execute(
        "SELECT file FROM gdelt_seen WHERE file LIKE '%/events/%'")], format="%Y%m%d")
    if seen.empty:
        return idx[:0]
    inside = idx[idx >= seen.min()]
    return inside.difference(seen)


def build(con, dyad, strikes, start, end, prefix="g1", others=(), iran_strikes=()):
    """others: strike days of the other watched dyads (spill-over)."""
    idx = pd.date_range(start, end, freq="D")
    raw = _signals(con, dyad, prefix)
    sig = raw.reindex(idx).fillna(0)
    wiki_cols = [c for c in sig.columns if c.startswith("wiki:")]
    if wiki_cols:  # pageviews are never 0: days after the last fetched one are unknown
        sig.loc[idx > raw[wiki_cols].dropna(how="all").index.max(), wiki_cols] = np.nan
    if prefix == "g1":  # unknown days -> NaN, so z-scores there are NaN and those rows drop out of training
        sig.loc[gdelt_outages(con, idx), [c for c in sig.columns if c.startswith(prefix)]] = np.nan
    col = lambda name: sig.get(f"{prefix}_ab_{name}", 0) + sig.get(f"{prefix}_ba_{name}", 0)
    n_all = pd.Series(col("n_all"), index=idx).astype(float)
    wiki = sig[wiki_cols].sum(axis=1, min_count=1) if wiki_cols else pd.Series(0.0, index=idx)

    brent = pd.read_sql_query("SELECT ts, value FROM signals WHERE dyad='ALL' AND name='brent'", con)
    brent = (brent.assign(ts=pd.to_datetime(brent["ts"])).set_index("ts")["value"].sort_index()
             if not brent.empty else pd.Series(dtype=float))
    # 5-trading-day change, usable 7 days after the price date: EIA posts daily prices about a week late
    chg = brent.pct_change(5, fill_method=None)
    chg.index = pd.DatetimeIndex(chg.index) + pd.Timedelta(days=BRENT_LAG_DAYS)
    brent_chg = chg.reindex(idx.union(chg.index)).ffill().reindex(idx)

    # free-market rial (toman per USD), known by end of its day: use t-1 and earlier (candidates, not model inputs)
    usd = pd.read_sql_query("SELECT ts, value FROM signals WHERE dyad='ALL' AND name='usd_irr'", con)
    usd = (np.log(usd.assign(ts=pd.to_datetime(usd["ts"])).set_index("ts")["value"].sort_index())
           if not usd.empty else pd.Series(dtype=float))
    lp = usd.reindex(pd.date_range(min(usd.index.min(), idx[0]) if len(usd) else idx[0], idx[-1])).ffill().shift(1) \
        if len(usd) else pd.Series(np.nan, index=idx)
    rial7, rial30 = lp - lp.shift(7), lp - lp.shift(30)
    rial_z7 = ((rial7 - rial7.shift(7).rolling(365, min_periods=180).mean())
               / rial7.shift(7).rolling(365, min_periods=180).std().replace(0, np.nan)).clip(-10, 10)

    # daily GPR threats (candidate, not a model input). Posted weekly on Mondays through the Sunday before, so row t
    # uses days up to the last Sunday on or before t-2 (the last Monday update on or before t-1).
    g = pd.read_sql_query("SELECT ts, value FROM signals WHERE dyad='ALL' AND name='gpr_threat'", con)
    if len(g):
        g = g.assign(ts=pd.to_datetime(g["ts"])).set_index("ts")["value"].sort_index()
        g = g.reindex(pd.date_range(min(g.index.min(), idx[0]), idx[-1]))
        m7 = g.rolling(7, min_periods=5).mean()
        base = m7.shift(7).rolling(90, min_periods=45)
        gz = ((m7 - base.mean()) / base.std().replace(0, np.nan)).clip(-10, 10)
        s2 = idx - pd.Timedelta(days=2)
        cut = s2 - pd.to_timedelta((s2.day_of_week + 1) % 7, unit="D")  # last Sunday <= t-2
        gpr_z7 = pd.Series(gz.reindex(cut).to_numpy(), index=idx)
    else:
        gpr_z7 = pd.Series(np.nan, index=idx)

    # OVX close (US market close, known by end of its day): percentile of the t-1 close within the last 250 closes
    o = pd.read_sql_query("SELECT ts, value FROM signals WHERE dyad='ALL' AND name='ovx'", con)
    if len(o):
        o = o.assign(ts=pd.to_datetime(o["ts"])).set_index("ts")["value"].sort_index()
        pct = o.rolling(250, min_periods=200).rank(pct=True)
        pct.index = pct.index + pd.Timedelta(days=1)  # usable from the next day
        ovx_pct = pct.reindex(idx.union(pct.index)).ffill().reindex(idx)
    else:
        ovx_pct = pd.Series(np.nan, index=idx)
    fx = pd.read_sql_query("SELECT ts, name, value FROM signals WHERE dyad='ALL' AND name IN ('usdils','eurils')", con)
    if len(fx):
        fx = fx.assign(ts=pd.to_datetime(fx["ts"])).pivot(index="ts", columns="name", values="value").sort_index().dropna()
        basket = 0.5 * (np.log(fx["usdils"]) + np.log(fx["eurils"]))  # shekel price of a USD-EUR basket
        c5 = basket.diff(5)  # 5 business days
        base = c5.shift(5).rolling(250, min_periods=200)
        z = ((c5 - base.mean()) / base.std()).clip(-10, 10)
        z.index = z.index + pd.Timedelta(days=1)  # published in the afternoon; usable from the next day
        ils_z = z.reindex(idx.union(z.index)).ffill().reindex(idx)
    else:
        ils_z = pd.Series(np.nan, index=idx)

    f = pd.DataFrame(index=idx)
    f["z_q4"] = _z(pd.Series(col("n_q4"), index=idx))
    f["z_r13"] = _z(pd.Series(col("n_r13"), index=idx))
    f["z_r15"] = _z(pd.Series(col("n_r15"), index=idx))  # candidate: CAMEO 15 force posture, not a model input
    f["z_r17"] = _z(pd.Series(col("n_r17"), index=idx))  # candidate: CAMEO 17 coerce, not a model input
    def r7(name): return pd.Series(sig.get(f"{prefix}_{name}", 0), index=idx).rolling(7, min_periods=1).sum()
    share7 = (r7("gkgmil_n") / r7("gkg_total").replace(0, np.nan)).clip(upper=1)
    f["z_gkgmil"] = ((share7 - share7.shift(7).rolling(90, min_periods=45).mean()) / share7.shift(7).rolling(90, min_periods=45).std()).clip(-10, 10)  # candidate: GKG military share Iran+other
    f["gkgmil_tone"] = r7("gkgmil_tonesum") / r7("gkgmil_n").replace(0, np.nan)  # candidate: mean tone of those records, 7 days
    f["z_usmil"] = _z(pd.Series(sig.get(f"{prefix}_usmil_r18_20", 0), index=idx))  # candidate: CAMEO 18-20 against US forces in IZ/SY/JO
    f["z_isrlbn"] = _z(pd.Series(sig.get(f"{prefix}_isrlbn_n_r18_20", 0), index=idx))  # candidate: ISR->LBN CAMEO 18-20 (IRN-ISR only)
    f["z_r18"] = _z(pd.Series(col("n_r18_20"), index=idx))
    f["z_all"] = _z(n_all)
    n7 = n_all.rolling(7, min_periods=1).sum().replace(0, np.nan)
    f["gold7"] = (pd.Series(col("gold_sum"), index=idx).rolling(7, min_periods=1).sum() / n7).fillna(0)
    f["tone7"] = (pd.Series(col("tone_sum"), index=idx).rolling(7, min_periods=1).sum() / n7).fillna(0)
    f["z_wiki"] = _z(np.log1p(wiki))
    f["brent_chg5"] = brent_chg.fillna(0).clip(-0.5, 0.5)
    deesc = pd.Series(col("n_deesc"), index=idx).astype(float)
    f["log_deesc7"] = np.log1p(deesc.rolling(7, min_periods=1).sum())
    cum = deesc.fillna(0).cumsum()  # outage days add nothing (a ceasefire inside an outage is invisible)
    f = f.shift(1)  # as-of: row t sees data through t-1 only
    ds = labels.days_since(idx, strikes)
    f["log_days_since"] = np.log1p(ds)
    f["active"] = (ds < ACTIVE_DAYS).astype(float)
    f["log_s30"] = np.log1p(labels.recent_count(idx, strikes, 30))
    f["log_s365"] = np.log1p(labels.recent_count(idx, strikes, 365))
    f["o30"] = labels.recent_count(idx, others, 30)
    f["log_deesc_since"] = np.log1p(deesc_since_strike(cum, ds))
    kill = labels.killings_known(dyad)  # candidates, not model inputs (research/experiments.md)
    f["killed14"] = labels.killed_within(idx, kill, 14)
    f["killed_decay10"] = labels.killed_decay(idx, kill, 10)
    f["vow_open"] = labels.vow_open(idx, dyad, iran_strikes)  # candidate, not a model input
    f["departure14"] = labels.killed_within(idx, labels.departures_known(), 14)  # candidate: departure in t-14..t-1
    f["iaea_res30"] = labels.iaea_resolution(idx)  # candidate: latest IAEA Board resolution ordinal in t-30..t-1
    f["iaea_board_week"] = labels.iaea_board_week(idx)  # candidate: regular Board meeting starts in t..t+6 (schedule known ahead)
    f["deadline_active"] = labels.us_deadline(idx)  # candidate: public US deadline to Iran open
    f["deadline_due14"] = labels.us_deadline(idx, due=14)  # candidate: ...and expiry within 14 days or past
    f["expiry_near"] = labels.expiry_near(idx, dyad)  # candidate: agreement expiry within +-14 days
    f["talks_break14"] = labels.killed_within(idx, labels.breakdowns_known(), 14)  # candidate: talks breakdown in t-14..t-1
    f["beirut7"] = labels.killed_within(idx, labels.beirut_strike_days(), 7) * (dyad == "IRN-ISR")  # candidate: Israel struck Beirut in t-7..t-1 (IRN-ISR only)
    f["rial_chg30"] = rial30.reindex(idx)  # candidate: log change of free-market USD/IRR over the 30 days to t-1
    f["rial_z7"] = rial_z7.reindex(idx)  # candidate: 7-day change z-scored against the prior year
    f["imminent3"] = labels.killed_within(idx, labels.warnings_known(dyad), 3)  # candidate: imminence warning in t-3..t-1
    f["meet21"] = labels.killed_within(idx, labels.meetings_known(), 21)  # candidate: US-Israel leader meeting in t-21..t-1
    f["carriers_n"] = labels.carriers_present(idx)  # candidate: US carriers in CENTCOM / Eastern Med on t-1
    f["surge_logdays"] = np.log1p(labels.days_since(idx, labels.surges_known()))  # candidate: log days since a carrier/bomber surge
    f["airdef21"] = labels.killed_within(idx, labels.airdef_known(), 21)  # candidate: THAAD/Patriot deployment announced in [t-21, t-1]
    f["nucsite_logdays"] = np.log1p(labels.days_since(idx, labels.nucsite_known()))  # candidate: log days since a Fordow/Natanz/Isfahan activity report
    f["nucdl_left"] = labels.nuclear_deadline_left(idx)  # candidate: days to the next legal nuclear deadline, capped at 120
    f["homefront2"] = labels.killed_within(idx, labels.dates_known(labels.HOMEFRONT), 2) * (dyad == "IRN-ISR")  # candidate: Home Front tightening or reserve call-up in t-2..t-1 (IRN-ISR only)
    f["iaeaacc_logdays"] = np.log1p(labels.days_since(idx, labels.dates_known(labels.IAEA_ACCESS)))  # candidate: log days since Iran cut IAEA access
    f["dsca90"] = labels.recent_count(idx, labels.dates_known(labels.DSCA, lambda r: r["relevant"] == "1"), 90) * (dyad == "IRN-ISR")  # candidate: relevant DSCA sales to Israel in t-90..t-1 (IRN-ISR only)
    f["us_election"] = labels.election_window(idx)  # candidate: 45 days before to 14 days after a US federal election
    heu_kg, heu_chg = labels.heu_known(idx)
    f["heu_log"] = np.log1p(heu_kg)  # candidate: log(1 + kg of 60% uranium), latest IAEA report by t-1
    f["heu_chg"] = heu_chg  # candidate: kg change from the previous IAEA report
    f["ils_z"] = ils_z  # candidate: z of the 5-day shekel move against a USD-EUR basket, to t-1
    f["ovx_pct250"] = ovx_pct  # candidate: 250-close percentile of OVX on t-1
    f["gpr_z7"] = gpr_z7  # candidate: 7-day mean of daily GPR threats, z vs 90 days, as of the last Monday update
    f["dyad"] = dyad
    return f


def deesc_since_strike(cum, ds, max_days=365):
    """De-escalation events from the last strike day through t-1; 0 when the last strike is over a year back."""
    idx = cum.index
    through_t1 = cum.shift(1).fillna(0).values
    last = idx - pd.to_timedelta(ds.values, unit="D")              # last strike day before t
    before_last = cum.reindex(last - pd.Timedelta(days=1)).fillna(0).values
    out = pd.Series(through_t1 - before_last, index=idx).clip(lower=0)
    return out.where(ds.values <= max_days, 0.0)


def with_targets(f, strikes, horizons=(7, 30, 90)):
    for h in horizons:
        f[f"y{h}"] = labels.targets(f.index, strikes, h)
    st = pd.Series(pd.to_datetime(sorted(strikes)), dtype="datetime64[ns]")
    nxt = st.searchsorted(f.index, side="right")  # first strike strictly after t
    f["next_strike"] = [st[i] if i < len(st) else pd.NaT for i in nxt]
    return f
