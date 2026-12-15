"""Small collectors. Each: fetch -> parse (pure function, tested on fixtures) -> upsert."""
import csv
import io
import json
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

import xlrd

from . import db

ALL = "ALL"  # dyad key for signals that belong to no single dyad


def _today():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


# --- US State Dept travel advisories -------------------------------------------------

def parse_advisories(data, codes, today):
    levels, updated = {}, {}
    for item in data:
        m = re.search(r"Level (\d)", item["Title"])
        for c in item.get("Category") or []:
            if c in codes and m:
                levels[c] = max(levels.get(c, 0), int(m.group(1)))
                updated[c] = max(updated.get(c, ""), item["Updated"][:10])
    rows = [(today, ALL, f"adv_{c}", v) for c, v in levels.items()]
    t = datetime.fromisoformat(today)
    rows += [(today, ALL, f"adv_age_{c}", (t - datetime.fromisoformat(u)).days) for c, u in updated.items()]
    return rows


def advisories(con, cfg, client):
    data = client.get("https://cadataapi.state.gov/api/TravelAdvisories").raise_for_status().json()
    return db.put_signals(con, parse_advisories(data, set(cfg["advisory_watch"]), _today()))


# --- OpenSky airborne counts ---------------------------------------------------------

def parse_opensky(data, cfg):
    hour = datetime.fromtimestamp(data["time"], timezone.utc).strftime("%Y-%m-%dT%H:00")
    states = [s for s in data.get("states") or [] if s[5] is not None and s[6] is not None and not s[8]]
    rows = [(hour, ALL, "air_region", len(states))]
    for iso, c in cfg["countries"].items():
        if c.get("bbox"):
            la0, lo0, la1, lo1 = c["bbox"]
            rows.append((hour, ALL, f"air_{iso}", sum(la0 <= s[6] <= la1 and lo0 <= s[5] <= lo1 for s in states)))
    prefixes = tuple(cfg["opensky"]["mil_prefixes"])
    rows.append((hour, ALL, "air_mil", sum((s[1] or "").strip().startswith(prefixes) for s in states)))
    return rows


def opensky(con, cfg, client):
    la0, lo0, la1, lo1 = cfg["opensky"]["region"]
    r = client.get("https://opensky-network.org/api/states/all",
                   params={"lamin": la0, "lomin": lo0, "lamax": la1, "lomax": lo1})
    return db.put_signals(con, parse_opensky(r.raise_for_status().json(), cfg))


# --- Brent spot price (EIA, public domain) -------------------------------------------

def parse_eia_xls(content):
    sheet = xlrd.open_workbook(file_contents=content).sheet_by_name("Data 1")
    rows = []
    for i in range(3, sheet.nrows):  # 3 header rows
        d, v = sheet.cell_value(i, 0), sheet.cell_value(i, 1)
        if isinstance(d, float) and isinstance(v, float):
            rows.append((xlrd.xldate_as_datetime(d, 0).strftime("%Y-%m-%d"), ALL, "brent", v))
    return rows


def eia(con, cfg, client):
    r = client.get("https://www.eia.gov/dnav/pet/hist_xls/RBRTEd.xls").raise_for_status()
    return db.put_signals(con, [r for r in parse_eia_xls(r.content) if r[0] >= "2015-01-01"])


# --- Caldara-Iacoviello daily geopolitical risk (matteoiacoviello.com/gpr.htm, updated weekly on Mondays) -----

GPR = "https://www.matteoiacoviello.com/gpr_files/data_gpr_daily_recent.xls"


def parse_gpr(content):
    """Daily threats sub-index -> (date, 'ALL', 'gpr_threat', value)."""
    sheet = xlrd.open_workbook(file_contents=content).sheet_by_index(0)
    head = sheet.row_values(0)
    day, thr = head.index("DAY"), head.index("GPRD_THREAT")
    rows = []
    for i in range(1, sheet.nrows):
        d, v = sheet.cell_value(i, day), sheet.cell_value(i, thr)
        if isinstance(v, float) and d:
            d = str(int(d))
            rows.append((f"{d[:4]}-{d[4:6]}-{d[6:]}", ALL, "gpr_threat", v))
    return rows


def gpr(con, cfg, client):
    r = client.get(GPR).raise_for_status()
    return db.put_signals(con, [r for r in parse_gpr(r.content) if r[0] >= "2014-01-01"])


# --- CBOE crude oil volatility index (OVX), daily close -----------------------------------

OVX = "https://cdn.cboe.com/api/global/us_indices/daily_prices/OVX_History.csv"


def parse_ovx(text):
    """DATE (MM/DD/YYYY),OVX -> (date, 'ALL', 'ovx', close)."""
    rows = []
    for line in text.splitlines()[1:]:
        d, _, v = line.partition(",")
        try:
            m, dd, y = d.split("/")
            rows.append((f"{y}-{m}-{dd}", ALL, "ovx", float(v)))
        except ValueError:
            continue
    return rows


def ovx(con, cfg, client):
    r = client.get(OVX).raise_for_status()
    return db.put_signals(con, [r for r in parse_ovx(r.text) if r[0] >= "2014-01-01"])


# --- Free-market rial (bonbast via github.com/SamadiPour/rial-exchange-rates-archive, MIT) -----

BOI = "https://edge.boi.gov.il/FusionEdgeServer/sdmx/v2/data/dataflow/BOI.STATISTICS/EXR/1.0/{code}?format=csv&startperiod=2014-01-01"


def parse_boi(text, name):
    """Bank of Israel representative rate CSV -> (date, 'ALL', name, rate)."""
    out = []
    for r in csv.DictReader(io.StringIO(text)):
        if r.get("OBS_VALUE"):
            out.append((r["TIME_PERIOD"], "ALL", name, float(r["OBS_VALUE"])))
    return out


def boi_ils(con, cfg, client):
    """USD/ILS and EUR/ILS representative rates (published each business day afternoon)."""
    rows = []
    for code, name in [("RER_USD_ILS", "usdils"), ("RER_EUR_ILS", "eurils")]:
        rows += parse_boi(client.get(BOI.format(code=code)).raise_for_status().text, name)
    db.put_signals(con, rows, add=False)
    return len(rows)


RIAL = "https://raw.githubusercontent.com/SamadiPour/rial-exchange-rates-archive/main/gregorian/{y}/full"


def parse_rial(data):
    """{date: {usd: {sell, buy}}} -> (date, 'ALL', 'usd_irr', sell in toman)."""
    return [(d[:10].replace("/", "-"), "ALL", "usd_irr", float(v["usd"]["sell"]))
            for d, v in data.items() if v.get("usd", {}).get("sell")]


def rial(con, cfg, client, years=None):
    years = years or [datetime.now(timezone.utc).year]
    return sum(db.put_signals(con, parse_rial(client.get(RIAL.format(y=y)).raise_for_status().json())) for y in years)


# --- Wikipedia pageviews (CC0) -------------------------------------------------------

def parse_wiki(data, dyad, article):
    return [(f"{i['timestamp'][:4]}-{i['timestamp'][4:6]}-{i['timestamp'][6:8]}", dyad, f"wiki:{article}", i["views"])
            for i in data.get("items", [])]


def wiki(con, cfg, client, start=None, end=None):
    end = end or datetime.now(timezone.utc) - timedelta(days=1)
    start = start or end - timedelta(days=30)
    n = 0
    for dyad, d in cfg["dyads"].items():
        for art in d["wiki"]:
            url = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/"
                   f"{art}/daily/{start:%Y%m%d}/{end:%Y%m%d}")
            r = client.get(url)
            if r.status_code == 404:  # no views in range
                continue
            n += db.put_signals(con, parse_wiki(r.raise_for_status().json(), dyad, art))
    return n


# --- Polymarket (benchmark only, never a model input) --------------------------------

def parse_polymarket(markets, invert, today, dyad, slug):
    if not markets or markets[0].get("closed"):
        return []
    yes = float(json.loads(markets[0]["outcomePrices"])[0])
    return [(today, dyad, f"pm:{slug}", 1 - yes if invert else yes)]


def polymarket(con, cfg, client):
    n = 0
    for dyad, d in cfg["dyads"].items():
        for m in d["polymarket"]:
            r = client.get("https://gamma-api.polymarket.com/markets", params={"slug": m["slug"]})
            n += db.put_signals(con, parse_polymarket(r.raise_for_status().json(), m.get("invert"), _today(), dyad, m["slug"]))
    return n


# --- RSS headline velocity (title + URL only) ----------------------------------------

def dyad_matchers(cfg):
    rx = {iso: re.compile("|".join(c["terms"]), re.I) for iso, c in cfg["countries"].items()}
    return {dyad: (rx[d["a"]], rx[d["b"]]) for dyad, d in cfg["dyads"].items()}


def parse_rss(xml_bytes, source, matchers):
    out = []
    for item in ET.fromstring(xml_bytes).iter("item"):
        title, link, pub = (item.findtext("title") or "").strip(), item.findtext("link"), item.findtext("pubDate")
        if not (title and link and pub):
            continue
        dyads = [d for d, (a, b) in matchers.items() if a.search(title) and b.search(title)]
        try:
            ts = parsedate_to_datetime(pub)
        except (TypeError, ValueError):
            continue  # one malformed date must not drop the whole feed
        ts = (ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M")
        out.append((link.strip(), ts, source, title, ",".join(dyads)))
    return out


def rss(con, cfg, client):
    matchers, n = dyad_matchers(cfg), 0
    for source, url in cfg["rss"].items():
        r = client.get(url)
        if r.status_code >= 400:
            raise RuntimeError(f"{source}: HTTP {r.status_code}")
        rows = parse_rss(r.content, source, matchers)
        with con:
            n += con.executemany("INSERT OR IGNORE INTO headlines VALUES(?,?,?,?,?)", rows).rowcount
            con.execute("DELETE FROM headlines WHERE ts < date('now', '-30 day')")  # only the last days are read
    # headline counts per dyad per day, recomputed from the table (idempotent)
    counts = con.execute(
        "SELECT substr(ts,1,10) d, dyads FROM headlines WHERE ts >= date('now','-3 day')").fetchall()
    agg = {}
    for d, dy in counts:
        for x in filter(None, dy.split(",")):
            agg[(d, x)] = agg.get((d, x), 0) + 1
        agg[(d, ALL)] = agg.get((d, ALL), 0) + 1
    db.put_signals(con, [(d, x, "headlines", v) for (d, x), v in agg.items()])
    return n


SOURCES = {"advisories": advisories, "opensky": opensky, "eia": eia, "wiki": wiki,
           "polymarket": polymarket, "rss": rss}
