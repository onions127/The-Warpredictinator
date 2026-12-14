"""Monthly deep research: build the prompt, validate and load the output, fetch it from the repo, and
summarise it for the AI digest and the dashboard. It is context only: it is not a model input until an
indicator passes research/protocol.md. Pure Python (no pandas): the web tier imports it."""
import hashlib
import json
import re
from datetime import date, timedelta

import jsonschema
import yaml

from . import db
from .config import ROOT

RESEARCH = ROOT / "research"
SCHEMA = json.loads((ROOT / "config" / "research_schema.json").read_text(encoding="utf-8"))
PROMPT = ROOT / "config" / "research_prompt.md"
INDICATORS = ROOT / "config" / "indicators.yaml"
MAX_BYTES = 1_000_000
EVIDENCE_DAYS = 92  # evidence must come from the 3 months before the run
EVENT_DAYS = 60     # scheduled events: the 60 days after it
STALE_DAYS = 62     # older research is not shown or sent to the AI
MONTH_DIR = re.compile(r"[0-9]{4}-[0-9]{2}")


class Invalid(ValueError):
    """A research file breaks the contract; the CLI prints the message instead of a traceback."""


def indicators(cfg, path=INDICATORS):
    inds = yaml.safe_load(path.read_text(encoding="utf-8"))["indicators"]
    for v in inds.values():
        v["dyads"] = list(cfg["dyads"]) if v["dyads"] == "all" else [d for d in v["dyads"] if d in cfg["dyads"]]
        v["scale"] = v.get("scale") or [min(v["rubric"]), max(v["rubric"])]
    return inds


def month_bounds(month):
    y, m = map(int, month.split("-"))
    return date(y, m, 1), date(y + m // 12, m % 12 + 1, 1) - timedelta(days=1)


def _date(s, what):
    try:
        return date.fromisoformat(s)
    except ValueError:
        raise Invalid(f"{what}: {s!r} is not a date") from None


def _recent(s, made, what):
    d = _date(s, what)
    if not made - timedelta(days=EVIDENCE_DAYS) <= d <= made:
        raise Invalid(f"{what}: dated {d}, must be within the {EVIDENCE_DAYS} days up to {made}")


def validate(doc, cfg, inds):
    try:
        jsonschema.validate(doc, SCHEMA)
    except jsonschema.ValidationError as e:
        where = "/".join(map(str, e.absolute_path)) or "top level"
        raise Invalid(f"schema at {where}: {e.message[:200]}") from None
    dyads = set(cfg["dyads"])
    start, end = month_bounds(doc["month"])
    made = _date(doc["produced_at"], "produced_at")
    if not start - timedelta(days=7) <= made <= end:
        raise Invalid(f"produced_at {made} is not in {doc['month']} or the week before it")
    for key in ("summary", "forecast"):
        missing, extra = dyads - set(doc[key]), set(doc[key]) - dyads
        if missing or extra:
            raise Invalid(f"{key}: missing {sorted(missing)}, unknown {sorted(extra)}")
    for d, f in doc["forecast"].items():
        if f["p30"] > f["p90"]:
            raise Invalid(f"forecast {d}: p30 is above p90")
    want, seen = {(i, d) for i, v in inds.items() for d in v["dyads"]}, set()
    for s in doc["scores"]:
        key = (s["indicator"], s["dyad"])
        if s["indicator"] not in inds:
            raise Invalid(f"unknown indicator {s['indicator']!r}")
        if key not in want:
            raise Invalid(f"{key[0]} does not apply to {key[1]!r}")
        if key in seen:
            raise Invalid(f"{key[0]} / {key[1]} scored twice")
        seen.add(key)
        lo, hi = inds[key[0]]["scale"]
        if not lo <= s["score"] <= hi:
            raise Invalid(f"{key[0]} / {key[1]}: score {s['score']} outside {lo}-{hi}")
        for ev in s["evidence"]:
            _recent(ev["date"], made, f"evidence for {key[0]} / {key[1]}")
    if want - seen:
        raise Invalid(f"missing scores: {', '.join(f'{i} / {d}' for i, d in sorted(want - seen)[:6])}")
    for st in doc["statements"]:
        if st["dyad"] not in dyads:
            raise Invalid(f"statement for unknown pair {st['dyad']!r}")
        _recent(st["date"], made, f"statement by {st['who']}")
    for ev in doc["events"]:
        if set(ev["dyads"]) - dyads:
            raise Invalid(f"event {ev['title'][:40]!r}: unknown pair in {ev['dyads']}")
        d = _date(ev["date"], "event")
        if not made <= d <= made + timedelta(days=EVENT_DAYS):
            raise Invalid(f"event {ev['title'][:40]!r} on {d} is not within {EVENT_DAYS} days after {made}")
    return doc


def _no_nan(c):
    raise Invalid(f"{c} is not allowed in research JSON")


def ingest(con, cfg, raw, check=False):
    """Validate one indicators.<source>.json (bytes) and store it. Returns (month, source, status).
    Re-running with the same file changes nothing; a changed file replaces that month and source."""
    if len(raw) > MAX_BYTES:
        raise Invalid("file is over 1 MB")
    try:
        doc = json.loads(raw, parse_constant=_no_nan)
    except ValueError as e:
        raise Invalid(f"not valid JSON: {e}") from None
    validate(doc, cfg, indicators(cfg))
    month, src, sha = doc["month"], doc["produced_by"], hashlib.sha256(raw).hexdigest()
    if check:
        return month, src, "valid"
    old = con.execute("SELECT sha FROM research_reports WHERE month=? AND source=?", (month, src)).fetchone()
    if old and old[0] == sha:
        return month, src, "unchanged"
    with con:
        con.execute("DELETE FROM research_scores WHERE month=? AND source=?", (month, src))
        con.execute("INSERT OR REPLACE INTO research_reports VALUES(?,?,?,?,?,?)",
                    (month, src, doc["produced_at"], sha, db.now(), json.dumps(doc, ensure_ascii=False)))
        con.executemany("INSERT INTO research_scores VALUES(?,?,?,?,?,?,?)",
                        [(month, src, s["indicator"], s["dyad"], s["score"], s["change"], s["confidence"])
                         for s in doc["scores"]])
    return month, src, "updated" if old else "added"


def files(path):
    return sorted(path.glob("indicators*.json")) if path.is_dir() else [path]


def write_latest(root=RESEARCH):
    """research/latest.json lists the last two months' files: what the worker fetches."""
    months = sorted(p for p in root.iterdir() if p.is_dir() and MONTH_DIR.fullmatch(p.name) and any(p.glob("indicators*.json")))
    paths = [f"{m.name}/{f.name}" for m in months[-2:] for f in sorted(m.glob("indicators*.json"))]
    (root / "latest.json").write_text(json.dumps({"files": paths}, indent=2) + "\n", encoding="utf-8")
    return paths


def _get(client, url):
    r = client.get(url)
    r.raise_for_status()
    if len(r.content) > MAX_BYTES:
        raise Invalid(f"{url} is over 1 MB")
    return r.content


def fetch(con, cfg, client):
    """Worker job: load new or changed research from the public repo (read-only HTTPS, no token)."""
    base = (cfg.get("research") or {}).get("raw")
    if not base:
        return 0
    n = 0
    for rel in json.loads(_get(client, base + "latest.json"))["files"]:
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}/indicators[A-Za-z0-9._-]*\.json", rel):
            raise Invalid(f"unexpected path in latest.json: {rel!r}")
        n += ingest(con, cfg, _get(client, base + rel))[2] in ("added", "updated")
    return n


# --- prompt -------------------------------------------------------------------------------------------------

def _pair(cfg, d):
    c = cfg["countries"]
    return f"{c[cfg['dyads'][d]['a']]['name']} and {c[cfg['dyads'][d]['b']]['name']}"


def _indicators_text(cfg, inds):
    out = []
    for i, v in inds.items():
        if not v["dyads"]:
            continue
        sign = "raises" if v["sign"] > 0 else "lowers"
        out.append(f"### `{i}`: {v['name']}\nApplies to: {', '.join(v['dyads'])}. {v['definition']} "
                   f"A higher score {sign} the chance of a strike.\n" +
                   "\n".join(f"- {k}: {t}" for k, t in sorted(v["rubric"].items())))
    return "\n\n".join(out)


def _previous_text(month, root=RESEARCH):
    prior = sorted(p for p in root.iterdir() if p.is_dir() and MONTH_DIR.fullmatch(p.name) and p.name < month
                   and any(p.glob("indicators*.json"))) if root.exists() else []
    if not prior:
        return "No earlier month: set every `change` to null."
    scores = {}
    for f in sorted(prior[-1].glob("indicators*.json")):
        doc = json.loads(f.read_text(encoding="utf-8"))
        for s in doc["scores"]:
            scores.setdefault((s["indicator"], s["dyad"]), []).append(f"{doc['produced_by']} {s['score']:g}")
    lines = [f"- `{i}` / {d}: {', '.join(v)}" for (i, d), v in sorted(scores.items())]
    return f"Scores from {prior[-1].name} (one per researcher; compute `change` against their mean):\n" + "\n".join(lines)


def _baseline_text(con, cfg):
    if con is None:
        return "Not available in this environment."
    out = []
    for d in cfg["dyads"]:
        r = con.execute("SELECT made_at, p7, p30, p90, provider FROM forecasts WHERE dyad=? ORDER BY made_at DESC LIMIT 1",
                        (d,)).fetchone()
        if r:
            out.append(f"- {d}, made {r['made_at'][:16]}: 7 days {r['p7']:.0%}, 30 days {r['p30']:.0%}, "
                       f"90 days {r['p90']:.0%} ({'statistics only' if r['provider'] == 'baseline' else r['provider']})")
    return "\n".join(out) or "No forecasts yet."


def _strikes_text(cfg):
    from . import labels  # pandas, CLI only
    rows = sorted(labels.load(), key=lambda r: r["date_start"])
    out = []
    for d in cfg["dyads"]:
        for r in [r for r in rows if r["dyad"] == d][-4:]:
            span = r["date_start"] if r["date_end"] == r["date_start"] else f"{r['date_start']} to {r['date_end']}"
            out.append(f"- {d}, {span}, {r['attacker']} on {r['target']}: {r['description'][:110]}")
    return "\n".join(out) or "None recorded."


def build_prompt(cfg, month, con=None):
    """Same month, repo and database in, same prompt out."""
    month_bounds(month)  # raises on a bad month
    parts = {"month": month,
             "dyads": "\n".join(f"- `{d}`: {_pair(cfg, d)}" for d in cfg["dyads"]),
             "indicators": _indicators_text(cfg, indicators(cfg)),
             "previous": _previous_text(month),
             "baseline": _baseline_text(con, cfg),
             "strikes": _strikes_text(cfg),
             "schema": json.dumps(SCHEMA, indent=1)}
    text = PROMPT.read_text(encoding="utf-8")
    for k, v in parts.items():
        text = text.replace("{{" + k + "}}", v)
    return text


# --- views --------------------------------------------------------------------------------------------------

def view(con, dyad, today):
    """The latest month's research for one pair, averaged over researchers. None if none or stale."""
    month = con.execute("SELECT max(month) FROM research_reports WHERE month <= ?", (today[:7],)).fetchone()[0]
    if not month:
        return None
    reps = con.execute("SELECT source, produced_at, doc FROM research_reports WHERE month=? ORDER BY source",
                       (month,)).fetchall()
    age = (date.fromisoformat(today) - date.fromisoformat(max(r["produced_at"] for r in reps))).days
    if age > STALE_DAYS:
        return None
    prev = con.execute("SELECT max(month) FROM research_reports WHERE month < ?", (month,)).fetchone()[0]

    def mean_scores(m):
        return dict(con.execute("SELECT indicator, avg(score) FROM research_scores WHERE month=? AND dyad=? "
                                "GROUP BY indicator ORDER BY indicator", (m, dyad)).fetchall())

    now_s, prev_s = mean_scores(month), (mean_scores(prev) if prev else {})
    docs = [(r["source"], json.loads(r["doc"])) for r in reps]
    events = sorted({(e["date"], e["title"], e["url"]) for _, d in docs for e in d["events"]
                     if dyad in e["dyads"] and e["date"] >= today})
    return {"month": month, "age_days": age, "sources": [s for s, _ in docs],
            "scores": {i: {"score": round(s, 1), "change": None if i not in prev_s else round(s - prev_s[i], 1)}
                       for i, s in now_s.items()},
            "summaries": [(s, d["summary"][dyad]) for s, d in docs if dyad in d["summary"]],
            "events": events,
            "forecasts": {s: d["forecast"][dyad] for s, d in docs if dyad in d["forecast"]}}


def digest_section(con, dyad, today):
    """Compact form for the AI digest: scores as [score, change vs last month]."""
    v = view(con, dyad, today)
    if not v:
        return None
    soon = (date.fromisoformat(today) + timedelta(days=30)).isoformat()
    return {"month": v["month"], "age_days": v["age_days"],
            "scores": {i: [s["score"], s["change"]] for i, s in v["scores"].items()},
            "next_30d": [f"{d} {t[:60]}" for d, t, _ in v["events"] if d <= soon][:4]}
