"""Event study: do OVX and the Brent-WTI spread move before direct strikes?

As-of rule: a feature for day t uses market data up to t-1 (last close before t).
Results are written up in shortlist.md ("Second pass").

Data (put in one folder, pass it as the first argument):
  ovx.csv    https://cdn.cboe.com/api/global/us_indices/daily_prices/OVX_History.csv
  brent.xls  https://www.eia.gov/dnav/pet/hist_xls/RBRTEd.xls
  wti.xls    https://www.eia.gov/dnav/pet/hist_xls/RWTCd.xls

Run: uv run python research/00-indicators/market_event_study.py <data-dir> config/strike_days.csv
"""
import sys
import numpy as np
import pandas as pd

d = sys.argv[1]
labels = pd.read_csv(sys.argv[2], parse_dates=["date_start", "date_end"])
labels = labels[labels.kind == "direct"]

ovx = pd.read_csv(f"{d}/ovx.csv", parse_dates=["DATE"]).set_index("DATE")["OVX"]
def eia(f):
    x = pd.read_excel(f"{d}/{f}", sheet_name="Data 1", skiprows=2)
    x.columns = ["date", "v"]
    return x.set_index(pd.to_datetime(x["date"]))["v"].astype(float)
spread = (eia("brent.xls") - eia("wti.xls")).dropna()

def feats(s, name):
    f = pd.DataFrame(index=s.index)
    f[f"{name}_pct250"] = s.rolling(250).rank(pct=True)
    f[f"{name}_chg10"] = s - s.shift(10)
    return f
F = feats(ovx, "ovx").join(feats(spread, "bw"), how="outer").ffill()
days = pd.date_range("2015-06-01", "2026-12-14", freq="D")
F = F.reindex(days.union(F.index)).ffill().shift(1, freq="D").reindex(days)  # known at t-1

# strike-day set and onsets (no direct strike in the previous 30 days)
strike = pd.Series(False, index=days)
for _, r in labels.iterrows():
    strike[(strike.index >= r.date_start) & (strike.index <= r.date_end)] = True
starts = sorted(set(labels.date_start))
onsets = [t for t in starts if not strike[(strike.index >= t - pd.Timedelta(days=30)) & (strike.index < t)].any()]

def ahead(h):  # strike in (t, t+h]  -> label for day t
    a = strike[::-1].rolling(h, min_periods=1).max()[::-1].shift(-1).fillna(0).astype(bool)
    return a

def auc(x, y):
    m = x.notna()
    x, y = x[m], y[m]
    r = x.rank()
    n1, n0 = y.sum(), (~y).sum()
    return (r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)

cols = list(F.columns)
print("Onsets (no direct strike in prior 30 d):", [t.date().isoformat() for t in onsets])
print("\nFeature at onset t (known at t-1) and at t-7; pct = percentile among all days 2015-06..2026-12")
rows = []
for t in onsets:
    row = {"onset": t.date()}
    for c in cols:
        for lag in (0, 7):
            v = F.loc[t - pd.Timedelta(days=lag), c]
            row[f"{c}@-{lag}"] = round((F[c] < v).mean() * 100) if pd.notna(v) else None
    rows.append(row)
print(pd.DataFrame(rows).to_string(index=False))

print("\nAUC for 'any direct strike day in next h days', days not themselves strike days")
for era, lo, hi in [("2015-2023", "2015-06-01", "2023-12-31"), ("2024-2025", "2024-01-01", "2025-12-31"),
                    ("2026", "2026-01-01", "2026-12-14"), ("all", "2015-06-01", "2026-12-14")]:
    for h in (7, 30):
        y = ahead(h)
        m = (~strike) & (days >= lo) & (days <= hi)
        res = {c: round(auc(F.loc[m, c], y[m]), 2) for c in cols}
        print(f"{era:10s} h={h:2d} pos={int(y[m].sum()):4d}  ", res)

print("\nTop-5% OVX 10-day-change alarm days with no direct strike in next 30 d, by year:")
y30 = ahead(30)
alarm = F["ovx_chg10"] > F["ovx_chg10"].quantile(0.95)
fa = alarm & ~y30 & ~strike
print(fa.groupby(fa.index.year).sum().to_dict())
print("hits:", (alarm & y30 & ~strike).groupby(days.year).sum().to_dict())
