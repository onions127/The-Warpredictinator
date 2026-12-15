from datetime import date
import numpy as np
import pandas as pd
import pytest

from osint import db, features, labels, model


def test_targets_look_forward_only_and_censor_the_end():
    idx = pd.date_range("2026-01-01", periods=12)
    y = labels.targets(idx, ["2026-01-05"], 3)
    assert list(y[:6]) == [0, 1, 1, 1, 0, 0]  # 1 Jan: (2..4] no; 2-4 Jan: yes; the strike day itself: no
    assert y[-3:].isna().all()               # window runs past the data: unknown, not 0


def test_days_since_uses_only_earlier_strikes():
    idx = pd.date_range("2026-01-01", periods=4)
    ds = labels.days_since(idx, ["2026-01-02"], cap=99)
    assert list(ds) == [99, 99, 1, 2]


def test_expand_rejects_reversed_range():
    with pytest.raises(ValueError):
        labels.expand([{"date_start": "2026-01-02", "date_end": "2026-01-01", "dyad": "X", "attacker": "",
                        "target": "", "kind": "", "description": "", "citations": ""}])


def test_label_csv_is_valid():
    rows = labels.load()
    assert all(r["citations"].startswith("http") for r in rows)
    assert {r["kind"] for r in rows} <= {"direct", "proxy-major"}
    assert "2025-06-13" in labels.strike_dates(rows, "IRN-ISR")


def test_killings_csv_is_valid_and_read_per_other_state():
    rows = labels.load(labels.KILLINGS)
    assert all(r["citations"].startswith("http") and r["by"] for r in rows)
    assert all(r["date_known"] >= r["date_attack"] for r in rows)
    assert "2020-01-03" in labels.killings_known("IRN-USA") and "2020-01-03" not in labels.killings_known("IRN-ISR")
    assert labels.killings_known("X") == []


def test_killing_features_see_only_killings_known_before_t():
    idx = pd.date_range("2026-01-01", periods=20)
    k = labels.killed_within(idx, ["2026-01-05"], 14)
    assert k["2026-01-05"] == 0 and k["2026-01-06"] == 1 and k["2026-01-19"] == 1 and k["2026-01-20"] == 0
    d = labels.killed_decay(idx, ["2026-01-05"], 10)
    assert d["2026-01-05"] < 1e-100 and d["2026-01-06"] == pytest.approx(np.exp(-0.1))


def test_vow_opens_the_day_after_and_closes_after_irans_strike_or_90_days():
    idx = pd.date_range("2020-01-01", "2020-12-31")
    v = labels.vow_open(idx, "IRN-USA", ["2020-01-08"])          # Soleimani vow 3 Jan, Iranian strike 8 Jan
    assert v["2020-01-03"] == 0 and v["2020-01-04"] == 1 and v["2020-01-08"] == 1 and v["2020-01-09"] == 0
    w = labels.vow_open(idx, "IRN-ISR", [])                        # Fakhrizadeh vow 28 Nov 2020, no strike
    assert w["2020-11-29"] == 1 and w["2020-12-31"] == 1
    assert labels.vow_open(idx, "X", []).sum() == 0
    rows = labels.load(labels.VOWS)
    assert all(r["citations"].startswith("http") and r["against"] in {"ISR", "USA"} for r in rows)


def test_departures_csv_is_valid_and_seen_only_after_the_announcement_day():
    rows = labels.load(labels.DEPARTURES)
    assert all(r["citations"].startswith("http") and r["kind"] in {"ordered", "authorized"} for r in rows)
    f = features.build(db.connect(":memory:"), "IRN-USA", [], "2019-05-01", "2019-06-30")
    assert f.loc["2019-05-15", "departure14"] == 0 and f.loc["2019-05-16", "departure14"] == 1
    assert f.loc["2019-05-29", "departure14"] == 1 and f.loc["2019-05-30", "departure14"] == 0


def test_iaea_resolution_counts_from_the_day_after_the_vote_for_30_days():
    idx = pd.date_range("2025-06-01", "2025-07-31")
    r = labels.iaea_resolution(idx)
    assert r["2025-06-12"] == 0 and r["2025-06-13"] == 2 and r["2025-07-12"] == 2 and r["2025-07-13"] == 0
    assert all(x["citations"].startswith("http") for x in labels.load(labels.IAEA))


def test_iaea_board_week_flags_the_seven_days_up_to_a_regular_meeting_only():
    idx = pd.date_range("2025-06-01", "2025-06-30")
    b = labels.iaea_board_week(idx)
    assert b["2025-06-02"] == 0 and b["2025-06-03"] == 1 and b["2025-06-09"] == 1 and b["2025-06-10"] == 0
    assert b["2025-06-16"] == 0 and b["2025-06-23"] == 0  # special sessions, called at short notice
    rows = labels.load(labels.BOARD)
    assert all(x["citations"].startswith("http") and x["kind"] in ("regular", "special") for x in rows)
    regular = [x["date"] for x in rows if x["kind"] == "regular"]
    assert all(sum(d.startswith(str(y)) for d in regular) == 4 for y in range(2015, 2027))


def test_us_deadline_opens_the_day_after_it_is_public_and_closes_on_resolution():
    idx = pd.date_range("2025-03-01", "2025-07-31")
    a, d = labels.us_deadline(idx), labels.us_deadline(idx, due=14)
    assert a["2025-03-19"] == 0 and a["2025-03-20"] == 1 and a["2025-06-13"] == 1 and a["2025-06-14"] == 0
    assert d["2025-05-04"] == 0 and d["2025-05-05"] == 1 and d["2025-03-20"] == 0
    assert a["2025-06-19"] == 0 and a["2025-06-20"] == 1 and a["2025-06-22"] == 1 and a["2025-06-23"] == 0
    assert all(x["citations"].startswith("http") for x in labels.load(labels.DEADLINES))
    b = labels.us_deadline(pd.date_range("2026-02-15", "2026-04-15"))
    assert b["2026-02-19"] == 0 and b["2026-02-20"] == 1 and b["2026-03-21"] == 0 and b["2026-03-22"] == 1
    assert b["2026-04-07"] == 1 and b["2026-04-08"] == 0


def test_expiry_near_covers_14_days_each_side_until_resolved_and_only_its_dyads():
    idx = pd.date_range("2026-04-01", "2026-09-30")
    u, i = labels.expiry_near(idx, "IRN-USA"), labels.expiry_near(idx, "IRN-ISR")
    assert u["2026-04-07"] == 0 and u["2026-04-08"] == 1 and u["2026-04-21"] == 1 and u["2026-04-22"] == 0
    assert u["2026-08-01"] == 0 and u["2026-08-02"] == 1 and u["2026-08-30"] == 1 and u["2026-08-31"] == 0
    assert i["2026-04-08"] == 1 and i["2026-08-02"] == 0
    assert all(x["citations"].startswith("http") for x in labels.load(labels.EXPIRIES))


def test_talks_breakdown_counts_from_the_day_after_for_14_days():
    idx = pd.date_range("2025-05-25", "2025-06-30")
    b = labels.killed_within(idx, labels.breakdowns_known(), 14)
    assert b["2025-06-04"] == 0 and b["2025-06-05"] == 1 and b["2025-06-18"] == 1
    rows = labels.load(labels.BREAKDOWNS)
    assert all(x["citations"].startswith("http") and x["kind"] in ("cancelled", "withdrew", "rejected", "declared over") for x in rows)


def test_beirut_flag_starts_the_day_after_and_lasts_7_days():
    idx = pd.date_range("2025-11-15", "2025-12-10")
    b = labels.killed_within(idx, labels.beirut_strike_days(), 7)
    assert b["2025-11-23"] == 0 and b["2025-11-24"] == 1 and b["2025-11-30"] == 1 and b["2025-12-01"] == 0
    assert "2024-10-15" in labels.beirut_strike_days()
    assert all(x["citations"].startswith("http") for x in labels.load(labels.BEIRUT))


def test_rial_features_use_only_rates_up_to_t_minus_1():
    con = db.connect(":memory:")
    days = pd.date_range("2024-01-01", "2025-12-31")
    db.put_signals(con, [(d.date().isoformat(), "ALL", "usd_irr", 100.0) for d in days])
    db.put_signals(con, [("2025-06-10", "ALL", "usd_irr", 200.0)])  # one-day jump on 10 Jun
    f = features.build(con, "IRN-ISR", [], "2025-06-01", "2025-06-20")
    assert f.loc["2025-06-10", "rial_chg30"] == 0 and f.loc["2025-06-11", "rial_chg30"] > 0.6
    assert f.loc["2025-06-10", "rial_z7"] == 0 or np.isnan(f.loc["2025-06-10", "rial_z7"])


def test_gpr_uses_only_the_last_monday_update_before_t():
    con = db.connect(":memory:")
    rng = np.random.default_rng(0)
    days = pd.date_range("2024-06-01", "2025-07-31")
    db.put_signals(con, [(d.date().isoformat(), "ALL", "gpr_threat", 100 + rng.normal()) for d in days])
    db.put_signals(con, [("2025-06-10", "ALL", "gpr_threat", 1000.0)])  # spike on Tue 10 Jun; posted Mon 16 Jun
    f = features.build(con, "IRN-ISR", [], "2025-06-01", "2025-06-30")
    assert f.loc["2025-06-16", "gpr_z7"] < 3 and f.loc["2025-06-17", "gpr_z7"] > 3
    assert f.loc["2025-06-17", "gpr_z7"] == f.loc["2025-06-23", "gpr_z7"]  # constant until the next update


def test_ovx_percentile_uses_closes_up_to_t_minus_1():
    con = db.connect(":memory:")
    days = pd.bdate_range("2024-01-01", "2025-06-30")
    db.put_signals(con, [(d.date().isoformat(), "ALL", "ovx", 30.0 + i % 7) for i, d in enumerate(days)])
    db.put_signals(con, [("2025-06-10", "ALL", "ovx", 99.0)])  # record close on Tue 10 Jun
    f = features.build(con, "IRN-ISR", [], "2025-06-01", "2025-06-20")
    assert f.loc["2025-06-10", "ovx_pct250"] < 1 and f.loc["2025-06-11", "ovx_pct250"] == 1
    assert f.loc["2025-06-08", "ovx_pct250"] == f.loc["2025-06-07", "ovx_pct250"]  # weekend carries Friday


def test_shekel_stress_uses_rates_up_to_t_minus_1():
    con = db.connect(":memory:")
    days = pd.bdate_range("2024-01-01", "2025-06-30")
    rows = []
    for i, d in enumerate(days):
        jump = 1.05 if d >= pd.Timestamp("2025-06-10") else 1.0  # shekel drops 5% on Tue 10 Jun
        rows += [(d.date().isoformat(), "ALL", "usdils", 3.6 * jump * (1 + 0.002 * (i % 3))),
                 (d.date().isoformat(), "ALL", "eurils", 3.9 * jump * (1 + 0.002 * (i % 2)))]
    db.put_signals(con, rows)
    f = features.build(con, "IRN-ISR", [], "2025-06-01", "2025-06-20")
    assert abs(f.loc["2025-06-10", "ils_z"]) < 3 and f.loc["2025-06-11", "ils_z"] > 3


def test_imminence_warning_flags_t_plus_1_to_t_plus_3_for_its_dyad_only():
    idx = pd.date_range("2024-08-01", "2024-08-20")
    w = labels.killed_within(idx, labels.warnings_known("IRN-ISR"), 3)
    assert w["2024-08-05"] == 0 and w["2024-08-06"] == 1 and w["2024-08-08"] == 1 and w["2024-08-09"] == 0
    assert "2024-08-05" not in labels.warnings_known("IRN-USA")
    assert all(x["citations"].startswith("http") for x in labels.load(labels.WARNINGS))


def test_leader_meeting_flags_the_21_days_after():
    idx = pd.date_range("2025-04-01", "2025-05-05")
    m = labels.killed_within(idx, labels.meetings_known(), 21)
    assert m["2025-04-07"] == 0 and m["2025-04-08"] == 1 and m["2025-04-28"] == 1 and m["2025-04-29"] == 0
    assert all(x["citations"].startswith("http") for x in labels.load(labels.MEETINGS))


def test_carrier_count_uses_presence_on_t_minus_1():
    c = labels.carriers_present(pd.date_range("2024-08-18", "2024-09-15"))
    assert c["2024-08-21"] == 1 and c["2024-08-22"] == 2  # Lincoln arrives Aug 21, counted from Aug 22
    assert c["2024-09-13"] == 2 and c["2024-09-14"] == 1  # Roosevelt leaves Sep 12
    assert all("http" in x["citations"] for x in labels.load(labels.CARRIERS))


def test_surge_days_count_from_the_day_after_the_announcement():
    d = labels.days_since(pd.date_range("2024-08-01", "2024-08-05"), labels.surges_known())
    assert d["2024-08-02"] > 30 and d["2024-08-03"] == 1 and d["2024-08-05"] == 3
    assert all(x["citations"].startswith("http") for x in labels.load(labels.SURGES))


def test_nucsite_days_count_from_the_day_after_the_report():
    d = labels.days_since(pd.date_range("2022-11-21", "2022-11-25"), labels.nucsite_known())
    assert d["2022-11-22"] > 100 and d["2022-11-23"] == 1 and d["2022-11-25"] == 3
    assert all(x["citations"].startswith("http") for x in labels.load(labels.NUCSITE))


def test_election_window_spans_45_days_before_to_14_after():
    f = labels.election_window(pd.date_range("2024-09-20", "2024-11-20"))
    assert f["2024-09-20"] == 0 and f["2024-09-21"] == 1 and f["2024-11-19"] == 1 and f["2024-11-20"] == 0


def test_nuclear_deadline_counts_down_only_after_it_is_public():
    d = labels.nuclear_deadline_left(pd.date_range("2025-08-27", "2025-09-29"))
    assert d["2025-08-28"] == 51 and d["2025-08-29"] == 29 and d["2025-09-27"] == 0 and d["2025-09-28"] == 20
    assert labels.nuclear_deadline_left(pd.DatetimeIndex(["2015-07-20", "2015-07-21"])).tolist() == [120, 89]
    assert all(x["citations"].startswith("http") for x in labels.load(labels.NUCDL))


def test_tier2_event_files_count_only_after_the_day_known():
    i = pd.date_range("2024-04-12", "2024-04-16")
    assert labels.killed_within(i, labels.dates_known(labels.HOMEFRONT), 2).tolist() == [0, 0, 1, 1, 0]
    d = labels.days_since(pd.date_range("2022-06-09", "2022-06-11"), labels.dates_known(labels.IAEA_ACCESS))
    assert d["2022-06-09"] > 100 and d["2022-06-10"] == 1
    rel = labels.dates_known(labels.DSCA, lambda r: r["relevant"] == "1")
    assert labels.recent_count(pd.DatetimeIndex(["2020-03-03", "2020-03-04", "2020-06-01", "2020-06-02"]), rel, 90).tolist() == [0, 1, 1, 0]
    for path in (labels.HOMEFRONT, labels.IAEA_ACCESS, labels.DSCA):
        assert all(x["citations"].startswith("http") for x in labels.load(path))


def test_airdef_flags_the_21_days_after_an_announcement():
    f = labels.killed_within(pd.date_range("2024-10-13", "2024-11-04"), labels.airdef_known(), 21)
    assert f["2024-10-13"] == 0 and f["2024-10-14"] == 1 and f["2024-11-03"] == 1 and f["2024-11-04"] == 0
    assert all(x["citations"].startswith("http") for x in labels.load(labels.AIRDEF))


def test_heu_carries_the_latest_report_from_the_day_after_publication():
    kg, chg = labels.heu_known(pd.date_range("2021-05-30", "2025-06-02"))
    assert kg["2021-05-31"] == 0 and kg["2021-06-01"] == 2.4
    assert kg["2025-05-31"] == 274.8 and kg["2025-06-01"] == 408.6 and round(chg["2025-06-01"], 1) == 133.8
    assert all(x["citations"].startswith("http") for x in labels.load(labels.HEU))


def test_zscore_flags_a_spike_and_handles_flat_history():
    x = pd.Series([1.0] * 120 + [10.0] * 7)
    z = features._z(x)
    assert z.iloc[-1] == 10 or np.isnan(z.iloc[-1])  # flat baseline: std 0 -> NaN, never inf
    noisy = pd.Series(np.random.default_rng(0).poisson(5, 200).astype(float))
    noisy.iloc[-7:] += 20
    assert features._z(noisy).iloc[-1] > 3


def _synthetic(dyad="IND-PAK"):
    # q4 rises in the 7 days before each strike; otherwise noise
    con = db.connect(":memory:")
    idx = pd.date_range("2016-01-01", "2026-06-30")
    rng = np.random.default_rng(1)
    strikes = [d.date().isoformat() for d in idx[200::180]]
    q4 = rng.poisson(3, len(idx)).astype(float)
    for s in pd.to_datetime(strikes):
        q4[(idx > s - pd.Timedelta(days=8)) & (idx < s)] += 25
    rows = [(d.date().isoformat(), dyad, "g1_ab_n_q4", v) for d, v in zip(idx, q4)]
    rows += [(d.date().isoformat(), dyad, "g1_ab_n_all", 50.0) for d in idx]
    db.put_signals(con, rows)
    f = features.build(con, dyad, strikes, idx[0], idx[-1])
    return features.with_targets(f, strikes), strikes


def test_backtest_beats_base_rate_on_a_learnable_signal():
    f, _ = _synthetic()
    bt = model.backtest(f.dropna(subset=["z_q4"]), test_start="2022-01-01", horizons=(7,))
    s = model.score(bt).set_index("regime")
    assert s.loc["all", "skill"] > 0.1


def test_forecast_is_monotone_and_window_is_valid():
    f, _ = _synthetic()
    today = f.index[-1]
    out = model.forecast_now(f.dropna(subset=["z_q4"]), today)["IND-PAK"]
    assert 0 <= out["p7"] <= out["p30"] <= out["p90"] <= 1
    a, b = model.window(out["p7"], out["p30"], out["p90"], today)
    assert a <= b


def test_too_few_events_falls_back_to_base_rate():
    train = pd.DataFrame({k: [0.0] * 10 for k in features.FEATURES} | {"y7": [0] * 9 + [1]})
    assert model.fit(train, 7) == pytest.approx(0.1)


def test_recent_count_uses_only_earlier_strikes_in_window():
    idx = pd.date_range("2024-01-01", "2024-03-01")
    st = [date(2024, 1, 5), date(2024, 1, 10), date(2024, 2, 20)]
    c = labels.recent_count(idx, st, 30)
    assert c[pd.Timestamp("2024-01-05")] == 0      # the strike day itself is not yet known that morning
    assert c[pd.Timestamp("2024-01-11")] == 2
    assert c[pd.Timestamp("2024-02-05")] == 1      # 5 Jan has left the 30-day window, 10 Jan has not
    assert c[pd.Timestamp("2024-02-21")] == 1


def test_deesc_since_strike_counts_from_strike_day_through_yesterday():
    idx = pd.date_range("2024-01-01", periods=10)
    deesc = pd.Series([5, 0, 0, 1, 2, 0, 3, 0, 0, 0], index=idx, dtype=float)
    ds = labels.days_since(idx, [date(2024, 1, 3)])              # strike on 3 Jan
    out = features.deesc_since_strike(deesc.cumsum(), ds)
    assert out[pd.Timestamp("2024-01-03")] == 0                  # strike not known yet: ds is the cap -> 0
    assert out[pd.Timestamp("2024-01-06")] == 3                  # 3,4,5 Jan = 0 + 1 + 2
    assert out[pd.Timestamp("2024-01-10")] == 6                  # the 5 before the strike never count


def test_gdelt_outage_days_are_unknown_not_zero(tmp_path):
    con = db.connect(tmp_path / "t.db")
    for d in ("20250101", "20250102", "20250105"):           # 3 and 4 Jan: no daily file exists
        con.execute("INSERT INTO gdelt_seen VALUES(?, '')", (f"https://data.gdeltproject.org/events/{d}.export.CSV.zip",))
    idx = pd.date_range("2024-12-30", "2025-01-07")
    out = features.gdelt_outages(con, idx)
    # gaps and the not-yet-published tail are unknown; days before the first file are not outages
    assert list(out.strftime("%m-%d")) == ["01-03", "01-04", "01-06", "01-07"]


def _steady(con, dyad, days, skip=()):
    rng = np.random.default_rng(2)
    rows, seen = [], []
    for d, v in zip(days, rng.poisson(20, len(days)).astype(float)):
        if d in skip:
            continue
        rows += [(d.date().isoformat(), dyad, "g1_ab_n_q4", v), (d.date().isoformat(), dyad, "g1_ab_n_all", 100.0)]
        seen.append((f"https://data.gdeltproject.org/events/{d:%Y%m%d}.export.CSV.zip", ""))
    db.put_signals(con, rows)
    con.executemany("INSERT INTO gdelt_seen VALUES(?,?)", seen)


def test_unpublished_yesterday_does_not_read_as_zero_news():
    days = pd.date_range("2026-01-01", "2026-06-30")
    full, late = db.connect(":memory:"), db.connect(":memory:")
    _steady(full, "X", days)
    _steady(late, "X", days, skip={days[-1]})                # yesterday's file not published yet
    z = lambda c: features.build(c, "X", [], days[0], days[-1] + pd.Timedelta(days=1))["z_q4"].iloc[-1]
    assert abs(z(late) - z(full)) < 1.0                       # zero-filling drops it by several SD


def test_row_t_sees_data_only_through_t_minus_1():
    days = pd.date_range("2026-01-01", "2026-06-30")
    base, spiked = db.connect(":memory:"), db.connect(":memory:")
    _steady(base, "X", days)
    _steady(spiked, "X", days)
    d = days[150]
    db.put_signals(spiked, [(d.date().isoformat(), "X", "g1_ab_n_q4", 500.0)], add=True)
    fb, fs = (features.build(c, "X", [], days[0], days[-1]) for c in (base, spiked))
    assert fs.loc[d, "z_q4"] == fb.loc[d, "z_q4"]             # the spike on day d is invisible on row d
    assert fs.loc[d + pd.Timedelta(days=1), "z_q4"] > fb.loc[d + pd.Timedelta(days=1), "z_q4"] + 1


def test_brent_change_uses_only_prices_published_by_then():
    days = pd.date_range("2026-01-01", "2026-03-31")
    con = db.connect(":memory:")
    _steady(con, "X", days)
    jump = pd.Timestamp("2026-02-10")
    db.put_signals(con, [(d.date().isoformat(), "ALL", "brent", 100.0 if d < jump else 130.0) for d in days])
    f = features.build(con, "X", [], days[0], days[-1])
    week = f.loc[jump:jump + pd.Timedelta(days=7), "brent_chg5"]
    assert (week == 0).all()                                  # EIA posts prices ~a week late
    assert f.loc[jump + pd.Timedelta(days=12), "brent_chg5"] > 0.2


def test_walk_forward_trains_only_on_closed_label_windows(monkeypatch):
    f, _ = _synthetic()
    seen, real_fit, real_predict = [], model.fit, model.predict
    last = {}
    monkeypatch.setattr(model, "fit", lambda train, h, fs: (last.update(train_max=train.index.max(), h=h), real_fit(train, h, fs))[1])
    monkeypatch.setattr(model, "predict", lambda m, X, fs: (seen.append((last["train_max"], last["h"], X.index.min())),
                                                             real_predict(m, X, fs))[1])
    model.backtest(f.dropna(subset=["z_q4"]), test_start="2025-01-01", horizons=(7, 30))
    assert seen and all(tmax + pd.Timedelta(days=h) < tmin for tmax, h, tmin in seen)


def test_baseline_fallback_writes_a_full_row_and_skips_dyads_without_data(monkeypatch):
    import json
    from osint import config, pipeline
    days = pd.date_range("2025-01-01", "2026-06-30")
    strikes = [d.date().isoformat() for d in days[120::90]]
    con = db.connect(":memory:")
    _steady(con, "IRN-ISR", days)                             # IRN-USA in the config has no data at all
    rows = [{"date_start": s, "date_end": s, "dyad": "IRN-ISR", "attacker": "ISR", "target": "IRN", "kind": "air",
             "description": "test", "citations": "x"} for s in strikes]
    monkeypatch.setattr(pipeline.labels, "load", lambda: rows)
    monkeypatch.setattr(pipeline, "today", lambda: pd.Timestamp("2026-06-30"))
    monkeypatch.setattr(pipeline, "START", "2025-01-01")
    made = pipeline.run_forecast(con, config.load(config.ROOT / "config" / "test_dyads.yaml"), order=["none"])
    assert [m[0] for m in made] == ["IRN-ISR"]
    r = con.execute("SELECT * FROM forecasts").fetchone()
    assert r["provider"] == "baseline" and r["p7"] == r["baseline_p7"] <= r["p30"] <= r["p90"]
    assert r["window_start"] > "2026-06-30" and json.loads(r["drivers"]) and json.loads(r["changes"])


# Regression: ISSUE-002/003/004 — CLI tracebacks on a fresh DB, a typo'd source, a test window with no outcomes
# Found by /qa on 2026-12-14
# Report: .gstack/qa-reports/qa-report-osint-dashboard-2026-12-14.md
def test_cli_explains_instead_of_crashing(tmp_path, monkeypatch, capsys):
    from osint.__main__ import main
    monkeypatch.setenv("OSINT_DB", str(tmp_path / "fresh.db"))
    for argv in (["features"], ["forecast", "--provider", "none"], ["collect", "--only", "nosuchsource"]):
        assert main(argv) != 0, argv
        err = capsys.readouterr().err
        assert "Traceback" not in err and ("history" in err or "nosuchsource" in err), (argv, err)


def test_backtest_after_the_last_known_outcome_says_so():
    f, _ = _synthetic()
    f["dyad"] = "IND-PAK"
    with pytest.raises(model.NoData, match="2030-01-01"):
        model.backtest(f, "2030-01-01")


def test_cv_years_never_trains_on_the_held_out_year_or_the_purge_before_it(monkeypatch):
    idx = pd.date_range("2015-01-01", "2018-12-31")
    df = pd.DataFrame({f: 0.0 for f in features.FEATURES}, index=idx)
    df["dyad"], df["active"] = "X", 0.0
    for h in model.HORIZONS:
        df[f"y{h}"] = 0.0
    seen = []
    monkeypatch.setattr(model, "fit", lambda train, h, fs: seen.append((h, train.index)) or 0.0)
    model.cv_years(df, [2016, 2017])
    for (h, tr), yr in zip(seen, [2016, 2017] * 3):
        y0 = pd.Timestamp(f"{yr}-01-01")
        inside = (tr >= y0 - pd.Timedelta(days=h)) & (tr <= pd.Timestamp(f"{yr}-12-31"))
        assert not inside.any() and (tr > pd.Timestamp(f"{yr}-12-31")).any() and (tr < y0).any()
