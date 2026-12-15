import json
from pathlib import Path

import pytest

from osint import config, db, gdelt, sources

FX = Path(__file__).parent / "fixtures"
CFG = config.load(config.ROOT / "config" / "dyads.yaml")


def fx(name, mode="r"):
    return (FX / name).read_bytes() if mode == "rb" else (FX / name).read_text(encoding="utf-8")


def _row(base, a1, a2, root, quad, gold, mentions, tone):
    c = base.split("\t")
    c[7], c[17], c[28], c[29], c[30], c[31], c[34] = a1, a2, root, quad, gold, mentions, tone
    return "\t".join(c)


def test_gdelt_filter_counts_both_directions_and_drops_others():
    lines = fx("gdelt_export.csv").splitlines()
    base = lines[0]
    lines += [_row(base, "IRN", "ISR", "19", "4", "-10", "5", "-8"),
              _row(base, "ISR", "IRN", "13", "3", "-4", "2", "-3"),
              _row(base, "USA", "IRN", "15", "2", "-7", "1", "-2"),
              _row(base, "IRN", "USA", "17", "4", "-7", "1", "-2"),
              _row(base, "IRN", "IRN", "19", "4", "-10", "5", "-8"),   # domestic: dropped
              "too\tshort"]                                             # malformed: skipped
    agg = gdelt.aggregate(lines, gdelt.dyad_pairs(CFG), "2026-12-14", "g2")
    get = lambda dyad, name: agg.get(("2026-12-14", dyad, name), 0)
    assert get("IRN-ISR", "g2_ab_n_q4") == 1 and get("IRN-ISR", "g2_ab_n_r18_20") == 1
    assert get("IRN-ISR", "g2_ab_mentions_q4") == 5 and get("IRN-ISR", "g2_ab_gold_sum") == -10
    assert get("IRN-ISR", "g2_ba_n_r13") == 1 and get("IRN-ISR", "g2_ba_n_q3") == 1
    assert get("IRN-ISR", "g2_ab_n_deesc") == 0
    assert get("IRN-USA", "g2_ba_n_r15") == 1 and get("IRN-ISR", "g2_ab_n_r15") == 0
    assert get("IRN-USA", "g2_ab_n_r17") == 1 and get("IRN-USA", "g2_ba_n_r17") == 0
    # the real fixture has ISR<->USA rows only, which belong to no watched dyad
    assert sum(v for (d, dy, n), v in agg.items() if n.endswith("n_all")) == 4


def test_gdelt_counts_de_escalation_codes():
    base = fx("gdelt_export.csv").splitlines()[0]
    rows = []
    for code, base_code in (("0871", "087"), ("0874", "087"), ("0356", "035"), ("0256", "025"), ("0350", "035")):
        c = _row(base, "IRN", "ISR", base_code[:2], "1", "3", "1", "1").split("\t")
        c[26], c[27] = code, base_code
        rows.append("\t".join(c))
    agg = gdelt.aggregate(rows, gdelt.dyad_pairs(CFG), "2026-12-14", "g1")
    assert agg[("2026-12-14", "IRN-ISR", "g1_ab_n_deesc")] == 4  # 0350 (intent to negotiate) is not counted


def test_gdelt_ingest_is_idempotent(tmp_path):
    import io, zipfile

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("x.CSV", _row(fx("gdelt_export.csv").splitlines()[0], "USA", "IRN", "18", "4", "-9", "3", "-5") + "\n")

    class Resp:
        status_code, content = 200, buf.getvalue()
        def raise_for_status(self): return self

    class Client:
        def get(self, url): return Resp()

    con = db.connect(tmp_path / "t.db")
    pairs = gdelt.dyad_pairs(CFG)
    assert gdelt.ingest(con, Client(), "u1", "2026-12-14", "g2", pairs) > 0
    assert gdelt.ingest(con, Client(), "u1", "2026-12-14", "g2", pairs) == 0  # seen: not added twice
    gdelt.ingest(con, Client(), "u2", "2026-12-14", "g2", pairs)               # new file: adds
    v = con.execute("SELECT value FROM signals WHERE dyad='IRN-USA' AND name='g2_ba_n_r18_20'").fetchone()[0]
    assert v == 2


def test_advisories_take_max_level_per_code():
    rows = sources.parse_advisories(json.loads(fx("advisories.json")), {"IR", "IS", "KU"}, "2026-12-14")
    d = {n: v for _, _, n, v in rows}
    assert d["adv_IR"] == 4 and d["adv_KU"] == 3
    assert d["adv_IS"] >= 3  # Israel + West Bank (+ Gaza) share IS: max wins
    assert d["adv_age_IR"] >= 0


def test_opensky_counts_airborne_in_bboxes():
    data = json.loads(fx("opensky_isr.json"))
    rows = {n: v for _, _, n, v in sources.parse_opensky(data, CFG)}
    airborne = sum(1 for s in data["states"] if not s[8] and s[5] is not None)
    assert rows["air_region"] == airborne
    assert 0 < rows["air_ISR"] <= airborne and rows["air_IRN"] == 0
    empty = {n: v for _, _, n, v in sources.parse_opensky({"time": data["time"], "states": None}, CFG)}
    assert empty["air_region"] == 0


def test_eia_xls_parses_daily_brent():
    rows = sources.parse_eia_xls(fx("eia.xls", "rb"))
    assert rows[0][0] < "1990-01-01" and rows[-1][0] > "2026-01-01"
    assert all(0 < v < 300 for _, _, _, v in rows)


def test_wiki_rows():
    rows = sources.parse_wiki(json.loads(fx("wiki.json")), "IRN-ISR", "Iran–Israel_relations")
    assert rows[0] == ("2026-12-01", "IRN-ISR", "wiki:Iran–Israel_relations", 99)


def test_polymarket_inverts_and_skips_closed():
    m = json.loads(fx("polymarket_markets.json"))
    (row,) = sources.parse_polymarket(m, True, "2026-12-14", "IRN-ISR", "s")
    assert row[3] == pytest.approx(1 - float(json.loads(m[0]["outcomePrices"])[0]))
    assert sources.parse_polymarket([{**m[0], "closed": True}], True, "d", "x", "s") == []
    assert sources.parse_polymarket([], True, "d", "x", "s") == []


def test_rss_matches_dyads_case_rules():
    matchers = sources.dyad_matchers(CFG)
    xml = b"""<rss><channel>
      <item><title>Iran fires missiles at Israel</title><link>u1</link><pubDate>Mon, 14 Dec 2026 10:00:00 GMT</pubDate></item>
      <item><title>US strikes IRGC sites</title><link>u2</link><pubDate>Mon, 14 Dec 2026 11:00:00 GMT</pubDate></item>
      <item><title>Iran tells us nothing</title><link>u3</link><pubDate>Mon, 14 Dec 2026 12:00:00 GMT</pubDate></item>
      <item><title>no date</title><link>u4</link></item>
    </channel></rss>"""
    got = {u: dy for u, ts, s, t, dy in sources.parse_rss(xml, "t", matchers)}
    assert got == {"u1": "IRN-ISR", "u2": "IRN-USA", "u3": ""}  # lowercase "us" is not the US
    assert len(sources.parse_rss(fx("rss_bbc.xml", "rb"), "bbc", matchers)) > 5


def test_failing_source_is_recorded_not_raised(tmp_path):
    from osint.__main__ import run_source

    con = db.connect(tmp_path / "t.db")
    rows, ok, err = run_source(con, "boom", lambda: 1 / 0)
    assert (rows, ok) == (0, 0) and "ZeroDivisionError" in err
    assert con.execute("SELECT ok FROM source_runs WHERE source='boom'").fetchone()[0] == 0


def test_gdelt_daily_fills_missing_day_from_15_minute_files(tmp_path):
    import io, zipfile
    from datetime import date

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("x.CSV", _row(fx("gdelt_export.csv").splitlines()[0], "IRN", "ISR", "19", "4", "-10", "1", "-5") + "\n")

    class Resp:
        def __init__(self, code): self.status_code, self.content = code, buf.getvalue()
        def raise_for_status(self): return self

    class Client:  # daily file missing; the 15-minute files exist (all but `missing` of them)
        def __init__(self, missing=0): self.missing = missing
        def get(self, url):
            ts = url.rsplit("/", 1)[1]
            if "/events/" in url or int(ts[8:10]) * 60 + int(ts[10:12]) < self.missing * 15:  # first `missing` files
                return Resp(404)
            return Resp(200)

    con = db.connect(tmp_path / "t.db")
    gdelt.daily(con, CFG, Client(), date(2025, 6, 20), date(2025, 6, 20), workers=1)
    v = con.execute("SELECT value FROM signals WHERE ts='2025-06-20' AND name='g1_ab_n_q4'").fetchone()[0]
    assert v == 96
    assert con.execute("SELECT count(*) FROM gdelt_seen").fetchone()[0] == 1  # the daily URL, so reruns skip it

    gdelt.daily(con, CFG, Client(missing=10), date(2025, 6, 21), date(2025, 6, 21), workers=1)
    assert con.execute("SELECT count(*) FROM gdelt_seen").fetchone()[0] == 1  # a partial day is not stored


def test_gdelt_daily_waits_for_a_recent_daily_file(tmp_path):
    import io, zipfile
    from datetime import datetime, timedelta, timezone

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("x.CSV", _row(fx("gdelt_export.csv").splitlines()[0], "IRN", "ISR", "19", "4", "-10", "1", "-5") + "\n")

    class Resp:
        def __init__(self, code): self.status_code, self.content = code, buf.getvalue()
        def raise_for_status(self): return self

    class Client:  # yesterday's daily file is not out yet; every 15-minute file is
        def get(self, url): return Resp(404 if "/events/" in url else 200)

    con = db.connect(tmp_path / "t.db")
    yday = datetime.now(timezone.utc).date() - timedelta(days=1)
    gdelt.daily(con, CFG, Client(), yday, yday, workers=1)
    assert con.execute("SELECT count(*) FROM gdelt_seen").fetchone()[0] == 0  # retried on the next run
    assert con.execute("SELECT count(*) FROM signals").fetchone()[0] == 0


def test_hits_us_forces_needs_us_military_target_violence_and_place():
    def row(a1="IRQ", a2="USA", t2="MIL", root="19", geo="IZ", v2=False):
        c = [""] * (61 if v2 else 58)
        c[7], c[17], c[22], c[28] = a1, a2, t2, root
        c[53 if v2 else 51] = geo
        c[52 if v2 else 52] = "XX"  # a neighbouring column must not be read
        return c
    assert gdelt.hits_us_forces(row()) and gdelt.hits_us_forces(row(geo="SY", v2=True))
    assert not gdelt.hits_us_forces(row(t2="GOV")) and not gdelt.hits_us_forces(row(root="17"))
    assert not gdelt.hits_us_forces(row(geo="AF")) and not gdelt.hits_us_forces(row(a1="USA"))


def test_gkg_military_hits_need_iran_the_other_country_and_a_military_theme():
    def row(themes, locs, tone="-5.2,1,6"):
        c = [""] * 27; c[7], c[9], c[15] = themes, locs, tone; return c
    ir, us, il = "1#Iran#IR#IR#32#53#IR", "1#United States#US#US#39#-98#US", "1#Israel#IS#IS#31#35#IS"
    assert gdelt.gkg_military_hits(row("ARMEDCONFLICT;TAX_ETHNICITY", f"{ir};{us}")) == (["IRN-USA"], -5.2)
    assert gdelt.gkg_military_hits(row("TAX_WEAPONS_MISSILE_BALLISTIC", f"{ir};{il};{us}"))[0] == ["IRN-ISR", "IRN-USA"]
    assert gdelt.gkg_military_hits(row("ECON_TRADE", f"{ir};{us}"))[0] == []
    assert gdelt.gkg_military_hits(row("KILL", f"{il};{us}"))[0] == []
