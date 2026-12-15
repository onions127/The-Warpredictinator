"""Baseline (no AI): L2 logistic regression per horizon on daily dyad rows, pooled across dyads."""
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .features import FEATURES

HORIZONS = (7, 30, 90)


class NoData(ValueError):
    """Not enough history for the request; the CLI prints the message instead of a traceback."""


MIN_POS = 3  # below this many positive training rows we fall back to the base rate
# Strong L2: with few war episodes, weaker settings gave 95% calls after strike runs that came true half the time.
# Walk-forward 2024+: C=0.03 beat 0.3/0.1/0.01 on 30/90-day skill and kept quiet-period skill near zero.
C = 0.03


def fit(train, h, features=FEATURES):
    y = train[f"y{h}"]
    if y.sum() < MIN_POS or y.sum() == len(y):
        return float(y.mean())  # too few events to fit: base rate
    m = make_pipeline(StandardScaler(), LogisticRegression(C=C, max_iter=1000))
    return m.fit(train[features].fillna(0), y.astype(int))


def predict(m, X, features=FEATURES):
    if isinstance(m, float):
        return np.full(len(X), m)
    return m.predict_proba(X[features].fillna(0))[:, 1]


def monotone(p7, p30, p90):
    """P(strike within 7) <= within 30 <= within 90."""
    p30 = max(p30, p7)
    return p7, p30, max(p90, p30)


def backtest(df, test_start="2024-01-01", horizons=HORIZONS, features=FEATURES, test_end=None):
    """Walk-forward: refit at each month start on rows whose label window closed before it."""
    df = df.sort_index()
    end = pd.Timestamp(test_end) if test_end else df.index.max()
    out = []
    months = pd.date_range(pd.Timestamp(test_start), end, freq="MS")
    for h in horizons:
        for m0 in months:
            m1 = m0 + pd.offsets.MonthBegin(1)
            test = df[(df.index >= m0) & (df.index < m1) & (df.index <= end)].dropna(subset=[f"y{h}"])
            if test.empty:
                continue
            train = df[df.index + pd.Timedelta(days=h) < m0].dropna(subset=[f"y{h}"])
            model = fit(train, h, features)
            out.append(pd.DataFrame({
                "h": h, "dyad": test["dyad"].values, "date": test.index, "p": predict(model, test, features),
                "base": float(train[f"y{h}"].mean()), "y": test[f"y{h}"].values, "active": test["active"].values,
                "next_strike": test["next_strike"].values if "next_strike" in test else pd.NaT,
            }))
    if not out:
        raise NoData(f"no days with a known outcome from {test_start}: pick an earlier --test-start")
    return pd.concat(out, ignore_index=True)


def cv_years(df, years, horizons=HORIZONS, features=FEATURES):
    """Leave-one-year-out (the feature screen, research/protocol.md). Each year is predicted by a model trained on
    all other years, minus the h days before the held-out year: their labels look into it."""
    df = df.sort_index()
    out = []
    for h in horizons:
        for yr in years:
            y0, y1 = pd.Timestamp(f"{yr}-01-01"), pd.Timestamp(f"{yr}-12-31")
            test = df[(df.index >= y0) & (df.index <= y1)].dropna(subset=[f"y{h}"])
            if test.empty:
                continue
            train = df[(df.index < y0 - pd.Timedelta(days=h)) | (df.index > y1)].dropna(subset=[f"y{h}"])
            model = fit(train, h, features)
            out.append(pd.DataFrame({
                "h": h, "dyad": test["dyad"].values, "date": test.index, "p": predict(model, test, features),
                "base": float(train[f"y{h}"].mean()), "y": test[f"y{h}"].values, "active": test["active"].values}))
    if not out:
        raise NoData(f"no rows with a known outcome in {years[0]}-{years[-1]}")
    return pd.concat(out, ignore_index=True)


def brier(p, y):
    return float(np.mean((np.asarray(p) - np.asarray(y)) ** 2))


def score(bt):
    """Brier, base-rate Brier and skill per horizon, split by regime at forecast time."""
    rows = []
    for h, g in bt.groupby("h"):
        for regime, gg in [("all", g), ("quiet", g[g.active == 0]), ("active", g[g.active == 1])]:
            if gg.empty:
                continue
            b, b0 = brier(gg.p, gg.y), brier(gg.base, gg.y)
            rows.append({"h": h, "regime": regime, "n": len(gg), "events": int(gg.y.sum()),
                         "brier": round(b, 4), "brier_base": round(b0, 4),
                         "skill": round(1 - b / b0, 3) if b0 > 0 else None})
    return pd.DataFrame(rows)


def calibration(bt, h, bins=10):
    g = bt[bt.h == h].copy()
    g["bin"] = pd.cut(g.p, np.linspace(0, 1, bins + 1), include_lowest=True)
    # neighbouring days share one future strike, so also count distinct strikes behind the positives
    g["episode"] = g.next_strike.where(g.y == 1)
    return g.groupby("bin", observed=True).agg(n=("y", "size"), mean_p=("p", "mean"), observed=("y", "mean"),
                                               episodes=("episode", "nunique")).round(3)


def window(p7, p30, p90, today):
    """Most likely window = the segment with the highest implied daily hazard."""
    segs = [(p7 / 7, 1, 7), ((p30 - p7) / 23, 8, 30), ((p90 - p30) / 60, 31, 90)]
    _, a, b = max(segs)
    return (today + pd.Timedelta(days=a)).date().isoformat(), (today + pd.Timedelta(days=b)).date().isoformat()


def forecast_now(df, today):
    """Fit on all rows with known labels, predict the row for `today` per dyad."""
    res = {}
    for h in HORIZONS:
        model = fit(df.dropna(subset=[f"y{h}"]), h)
        for dyad, g in df.groupby("dyad"):
            row = g[g.index == today]
            if not row.empty:
                res.setdefault(dyad, {})[h] = float(predict(model, row)[0])
    return {d: dict(zip(("p7", "p30", "p90"), monotone(v[7], v[30], v[90]))) for d, v in res.items()}
