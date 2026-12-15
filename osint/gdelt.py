"""GDELT events: filter to watched dyads on ingest, keep only daily aggregates.

GDELT 2.0 (15-min) and 1.0 (daily) export rows share these column positions.
Rows are dated by the file they arrive in (publication day), never by the event's
own SQLDATE, so a day's value never changes after the fact (no look-ahead).
"""
import io
import logging
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from . import db

log = logging.getLogger(__name__)

A1_COUNTRY, A2_COUNTRY, CODE, BASE, ROOT, QUAD, GOLDSTEIN, MENTIONS, TONE = 7, 17, 26, 27, 28, 29, 30, 31, 34
# CAMEO de-escalation: 087x = declare truce/ceasefire, ease blockade, demobilize, retreat;
# 0356 = express intent to de-escalate, 0256 = appeal for de-escalation.
DEESCALATE_BASE, DEESCALATE_CODES = "087", {"0356", "0256"}
V2 = "https://data.gdeltproject.org/gdeltv2/"
V1 = "https://data.gdeltproject.org/events/"


def dyad_pairs(cfg):
    """(actor1 cameo, actor2 cameo) -> (dyad id, direction)."""
    pairs = {}
    for dyad_id, d in cfg["dyads"].items():
        a, b = (cfg["countries"][d[s]]["cameo"] for s in ("a", "b"))
        pairs[(a, b)] = (dyad_id, "ab")
        pairs[(b, a)] = (dyad_id, "ba")
    return pairs


def aggregate(lines, pairs, day, prefix):
    """lines: tab-separated export rows. Returns {(day, dyad, name): value}."""
    out = {}

    def add(dyad, name, v):
        k = (day, dyad, name)
        out[k] = out.get(k, 0.0) + v

    for line in lines:
        c = line.rstrip("\n").split("\t")
        if len(c) <= TONE:
            continue
        hit = pairs.get((c[A1_COUNTRY], c[A2_COUNTRY]))
        if not hit:
            continue
        try:
            root, quad = int(c[ROOT]), int(c[QUAD])
            gold, mentions, tone = float(c[GOLDSTEIN] or 0), int(c[MENTIONS] or 0), float(c[TONE] or 0)
        except ValueError:
            continue
        dyad, d = hit
        p = f"{prefix}_{d}_"
        add(dyad, p + "n_all", 1)
        add(dyad, p + "gold_sum", gold)
        add(dyad, p + "tone_sum", tone)
        if quad == 3:
            add(dyad, p + "n_q3", 1)
        if quad == 4:
            add(dyad, p + "n_q4", 1)
            add(dyad, p + "mentions_q4", mentions)
        if root == 13:
            add(dyad, p + "n_r13", 1)
        if root == 15:
            add(dyad, p + "n_r15", 1)
        if root == 17:
            add(dyad, p + "n_r17", 1)
        if root >= 18:
            add(dyad, p + "n_r18_20", 1)
        if c[BASE] == DEESCALATE_BASE or c[CODE] in DEESCALATE_CODES:
            add(dyad, p + "n_deesc", 1)
    return out


US_FORCES_AREA = {"IZ", "SY", "JO"}  # FIPS: Iraq, Syria, Jordan


def hits_us_forces(c):
    """True for a CAMEO 18-20 event aimed at the US military with its action located in Iraq, Syria or Jordan.
    ActionGeo_CountryCode is column 51 in 1.0 rows (57-58 cols) and 53 in 2.0 rows (61; 2.0 adds ADM2 codes)."""
    if len(c) < 57 or c[A2_COUNTRY] != "USA" or c[22] != "MIL" or c[A1_COUNTRY] == "USA":
        return False
    try:
        root = int(c[ROOT])
    except ValueError:
        return False
    return root >= 18 and c[53 if len(c) >= 61 else 51] in US_FORCES_AREA


GKG_THEMES = {"ARMEDCONFLICT", "MILITARY", "WMD", "KILL"}  # plus any TAX_WEAPONS_MISSILE*
GKG_PAIRS = {"IRN-ISR": "IS", "IRN-USA": "US"}  # FIPS code of the dyad's other country


def gkg_military_hits(c):
    """Dyads a GKG 2.0 record counts toward (Iran and the other country among its V1 locations, with a military
    theme) and the record's tone. Fields: 7 V1Themes, 9 V1Locations (type#name#FIPS#...), 15 V2Tone."""
    if len(c) < 16:
        return [], 0.0
    locs = {l.split("#")[2] for l in c[9].split(";") if l.count("#") >= 2}
    if "IR" not in locs or not any(t in GKG_THEMES or t.startswith("TAX_WEAPONS_MISSILE") for t in c[7].split(";")):
        return [], 0.0
    try: tone = float(c[15].split(",")[0])
    except ValueError: tone = 0.0
    return [d for d, cc in GKG_PAIRS.items() if cc in locs], tone


def read_zip(content):
    with zipfile.ZipFile(io.BytesIO(content)) as z:
        with z.open(z.namelist()[0]) as f:
            yield from io.TextIOWrapper(f, encoding="utf-8", errors="replace")


def _fetch(client, url):
    r = client.get(url)
    if r.status_code == 404:
        return None
    return r.raise_for_status().content


def _store(con, url, content, day, prefix, pairs):
    return _put(con, url, aggregate(read_zip(content), pairs, day, prefix))


def _put(con, url, agg):
    with con:
        n = db.put_signals(con, [(*k, v) for k, v in agg.items()], add=True)
        con.execute("INSERT INTO gdelt_seen VALUES(?,?)", (url, db.now()))
    return n


def _seen(con, url):
    return con.execute("SELECT 1 FROM gdelt_seen WHERE file=?", (url,)).fetchone() is not None


def ingest(con, client, url, day, prefix, pairs):
    """Download one export zip and add its dyad aggregates. Returns rows written, or None if absent."""
    if _seen(con, url):
        return 0
    content = _fetch(client, url)
    return None if content is None else _store(con, url, content, day, prefix, pairs)


def live(con, cfg, client, hours=24):
    """Ingest every 15-min file from the last `hours` not yet seen (catches up after downtime)."""
    latest = client.get(V2 + "lastupdate.txt").text.split()[2]  # ...YYYYMMDDHHMMSS.export.CSV.zip
    t = datetime.strptime(latest.rsplit("/", 1)[1][:14], "%Y%m%d%H%M%S")
    pairs, rows = dyad_pairs(cfg), 0
    for i in range(hours * 4):
        ts = t - timedelta(minutes=15 * i)
        rows += ingest(con, client, f"{V2}{ts:%Y%m%d%H%M%S}.export.CSV.zip", ts.strftime("%Y-%m-%d"), "g2", pairs) or 0
    return rows


def daily(con, cfg, client, start, end, workers=4):
    """GDELT 1.0 daily files, start..end inclusive. Downloads run in parallel, writes stay in
    this thread. A failed file is logged and skipped; re-running fills the gap (seen files skip)."""
    pairs, rows = dyad_pairs(cfg), 0
    days = [start + timedelta(days=i) for i in range((end - start).days + 1)]
    todo = [(d, f"{V1}{d:%Y%m%d}.export.CSV.zip") for d in days]
    todo = [(d, u) for d, u in todo if not _seen(con, u)]

    def get(item):
        d, url = item
        try:
            content = _fetch(client, url)
            if content is not None:
                return item, aggregate(read_zip(content), pairs, d.isoformat(), "g1"), None
            if (datetime.now(timezone.utc).date() - d).days < 3:
                return item, {}, None  # not published yet: leave unseen so the next run gets the real file
            return item, from_v2(client, d, pairs), None
        except Exception as e:
            return item, None, e

    with ThreadPoolExecutor(workers) as ex:
        for i in range(0, len(todo), workers * 4):  # bounded batches: at most ~16 days in memory
            for (d, url), agg, err in ex.map(get, todo[i:i + workers * 4]):
                if err:
                    log.warning("skip %s: %s", url, err)
                elif agg is None:
                    log.warning("no GDELT data at all for %s", d)
                elif not agg:
                    log.info("GDELT daily file for %s not published yet", d)
                else:
                    rows += _put(con, url, agg)
            log.info("gdelt daily: %d/%d files", min(i + workers * 4, len(todo)), len(todo))
    return rows


def from_v2(client, d, pairs):
    """shortcut: GDELT 1.0 lacks some days (2025-06-14..07-01, the 12-day war); rebuild such a day from its 96
    GDELT 2.0 15-minute files, whose counts run somewhat higher. Upgrade: move features to 2.0 if gaps grow."""
    agg, t0, found = {}, datetime(d.year, d.month, d.day), 0
    for k in range(96):
        raw = _fetch(client, f"{V2}{t0 + timedelta(minutes=15 * k):%Y%m%d%H%M%S}.export.CSV.zip")
        found += raw is not None
        for key, v in (aggregate(read_zip(raw), pairs, d.isoformat(), "g1") if raw else {}).items():
            agg[key] = agg.get(key, 0.0) + v
    return agg if found >= 90 else None  # a partial day would read as a quiet one


def daily_recent(con, cfg, client, days=3):
    today = datetime.now(timezone.utc).date()
    return daily(con, cfg, client, today - timedelta(days=days), today - timedelta(days=1))
