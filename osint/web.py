"""Read-only dashboard. OSINT_PUBLIC=1 (not PUBLIC: Windows sets that to C:\\Users\\Public): read-only DB, no admin routes, cached pages, per-IP rate limit.
The web tier never writes and never calls the LLM; forecasts come from the worker."""
import json
import os
import time
from collections import defaultdict, deque
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from jinja2 import Environment, FileSystemLoader

from . import config, db, research
from .charts import series_svg

HERE = Path(__file__).resolve().parent
TZ = ZoneInfo(os.environ.get("TZ", "Asia/Jerusalem"))
ACTIVE_DAYS = 30  # same as features.ACTIVE_DAYS (kept here so the web tier needs no pandas)
EXPECTED_MIN = {"gdelt_live": 15, "opensky": 60, "rss": 60, "polymarket": 60,
                "advisories": 360, "eia": 360, "wiki": 360, "gdelt_daily": 360,
                "research": 1440}
SOURCE_NAMES = {"gdelt_live": "GDELT events (15 min)", "gdelt_daily": "GDELT events (daily)",
                "advisories": "Travel advisories", "opensky": "Air traffic (OpenSky)", "eia": "Brent oil price (EIA)",
                "wiki": "Wikipedia pageviews", "polymarket": "Polymarket (benchmark)", "rss": "News headlines",
                "research": "Monthly research (from GitHub)"}
PROVIDERS = {"gemini": "Gemini", "ollama": "local model (Ollama)"}

env = Environment(loader=FileSystemLoader(HERE / "templates"), autoescape=True)
env.globals["css_v"] = int((HERE / "static" / "style.css").stat().st_mtime)  # cache-bust after an update


def today():
    return datetime.now(TZ).date()


def pct(p):
    return f"{round(p * 100)}%"


def day_label(d):
    return f"{d.day} {d:%b}"


def age_text(seconds):
    m = seconds / 60
    if m < 90:
        return f"{max(int(m), 0)} min"
    if m < 48 * 60:
        return f"{round(m / 60)} h"
    return f"{round(m / 1440)} days"


def dyad_meta(cfg, dyad_id):
    d, c = cfg["dyads"][dyad_id], cfg["countries"]
    name = lambda k: c[k].get("short", c[k]["name"])
    return {"id": dyad_id, "a": name(d["a"]), "b": name(d["b"]), "label": f"{name(d['a'])}–{name(d['b'])}"}


def strikes(con, dyad):
    return [date.fromisoformat(r[0]) for r in
            con.execute("SELECT DISTINCT date FROM strike_days WHERE dyad=? ORDER BY date", (dyad,))]


def regime(con, dyad, t):
    row = con.execute("SELECT date, description FROM strike_days WHERE dyad=? AND date<=? ORDER BY date DESC LIMIT 1",
                      (dyad, t.isoformat())).fetchone()
    if not row:
        return {"active": False, "days_since": None, "last": None}
    days = (t - date.fromisoformat(row["date"])).days
    return {"active": days < ACTIVE_DAYS, "days_since": days, "last": row["description"]}


def score(rows, strike_days, t, h=7):
    """Resolve each forecast's h-day call: strike day in (made, made+h] -> 1; window passed with none -> 0."""
    out = []
    for r in rows:
        made = datetime.fromisoformat(r["made_at"]).date()
        hit = any(made < s <= made + timedelta(days=h) for s in strike_days)
        closed = hit or t > made + timedelta(days=h)
        y = 1 if hit else 0
        out.append({"made_at": r["made_at"], "p": r["p7"], "b": r["baseline_p7"],
                    "outcome": ("strike" if hit else "none") if closed else "open",
                    "closes": day_label(made + timedelta(days=h)),
                    "brier": (r["p7"] - y) ** 2 if closed else None,
                    "brier_base": (r["baseline_p7"] - y) ** 2 if closed and r["baseline_p7"] is not None else None})
    return out


def score_summary(scored):
    done = [s for s in scored if s["brier"] is not None]
    if not done:
        return {"short": "none scored yet",
                "text": "Each forecast is scored once its 7-day window has passed. None has closed yet."}
    b = sum(s["brier"] for s in done) / len(done)
    base = [s["brier_base"] for s in done if s["brier_base"] is not None]
    bb = sum(base) / len(base) if base else None
    if bb is None:
        verdict = ""
    elif b < bb - 0.002:
        verdict = "better than the statistics alone"
    elif b > bb + 0.002:
        verdict = "worse than the statistics alone"
    else:
        verdict = "about the same as the statistics alone"
    text = f"{len(done)} forecast{'s' if len(done) != 1 else ''} scored. Average score {b:.3f}"
    text += f" vs {bb:.3f} for the statistics alone." if bb is not None else "."
    return {"short": verdict or f"{len(done)} scored", "text": text}


PRIVATE_ONLY = {"opensky"}  # OpenSky allows public-site use only to feeders (PUBLIC.md, gate 3)


def freshness(con, now, public=False):
    out = []
    for src, every in EXPECTED_MIN.items():
        if public and src in PRIVATE_ONLY:
            continue
        last_ok = con.execute("SELECT max(finished_at) FROM source_runs WHERE source=? AND ok=1", (src,)).fetchone()[0]
        last = con.execute("SELECT ok, error FROM source_runs WHERE source=? ORDER BY id DESC LIMIT 1", (src,)).fetchone()
        if not last_ok:
            out.append({"name": SOURCE_NAMES[src], "age": "never", "ok": False, "status": "No data yet"})
            continue
        age = (now - datetime.fromisoformat(last_ok)).total_seconds()
        ok = bool(last["ok"]) and age <= every * 60 * 3
        status = "Last run failed" if not last["ok"] else "Late"
        out.append({"name": SOURCE_NAMES[src], "age": age_text(age), "ok": ok, "status": status})
    return out


def forecast_view(r):
    if not r:
        return None
    made = datetime.fromisoformat(r["made_at"])
    ws, we = date.fromisoformat(r["window_start"]), date.fromisoformat(r["window_end"])
    rows = [{"h": h, "p": r[f"p{h}"], "b": r[f"baseline_p{h}"], "pct": pct(r[f"p{h}"]), "bpct": pct(r[f"baseline_p{h}"])}
            for h in (7, 30, 90)]
    by = (f"{PROVIDERS[r['provider']]}, checked against the statistics" if r["provider"] in PROVIDERS
          else "statistics only (no AI)")
    return {"rows": rows, "window": f"{day_label(ws)} to {day_label(we)}", "confidence": r["confidence"],
            "made": f"{day_label(made)}, {made:%H:%M}", "by": by, "ai": r["provider"] in PROVIDERS,
            "drivers": json.loads(r["drivers"] or "[]"), "changes": json.loads(r["changes"] or "[]")}


def monthly_view(con, cfg, dyad_id, t):
    v = research.view(con, dyad_id, t.isoformat())
    if not v:
        return None
    names = research.indicators(cfg)
    y, m = map(int, v["month"].split("-"))
    rows = [{"name": names[i]["name"] if i in names else i, "score": f"{s['score']:g}",
             "sign": names.get(i, {}).get("sign", 1),
             "change": None if not s["change"] else ("up" if s["change"] > 0 else "down"),
             "delta": f"{s['change']:+g}" if s["change"] else ""} for i, s in v["scores"].items()]
    who = {"claude": "Claude", "gemini": "Gemini"}
    return {"label": date(y, m, 1).strftime("%B %Y"), "rows": rows,
            "summaries": [(who.get(s, s), text) for s, text in v["summaries"]],
            "events": [{"date": day_label(date.fromisoformat(d)), "title": title, "url": url} for d, title, url in v["events"]],
            "link": (cfg.get("research") or {}).get("web", "") + v["month"] if (cfg.get("research") or {}).get("web") else None}


def dyad_page(con, cfg, dyad_id, admin):
    t, now = today(), datetime.now()
    meta = dyad_meta(cfg, dyad_id)
    latest = con.execute("SELECT * FROM forecasts WHERE dyad=? ORDER BY made_at DESC LIMIT 1", (dyad_id,)).fetchone()
    s_days = strikes(con, dyad_id)
    start = t - timedelta(days=365)
    hist = con.execute("SELECT made_at, p30 FROM forecasts WHERE dyad=? AND made_at>=? ORDER BY made_at",
                       (dyad_id, start.isoformat())).fetchall()
    daily = {datetime.fromisoformat(h["made_at"]).date(): h["p30"] for h in hist}  # last forecast of each day
    recent, seen = [], set()  # score one forecast per day (the day's last), so busy crisis days don't outweigh quiet ones
    for r in con.execute("SELECT made_at, p7, baseline_p7 FROM forecasts WHERE dyad=? ORDER BY made_at DESC LIMIT 2000",
                         (dyad_id,)):
        if r["made_at"][:10] not in seen and len(recent) < 400:
            seen.add(r["made_at"][:10])
            recent.append(r)
    scored = score(recent, s_days, t)
    log = [{"made": f"{day_label(datetime.fromisoformat(s['made_at']))} {datetime.fromisoformat(s['made_at']):%H:%M}",
            "pct": pct(s["p"]), "outcome": s["outcome"], "closes": s["closes"],
            "brier": f"{s['brier']:.3f}" if s["brier"] is not None else None} for s in scored[:20]]
    return env.get_template("dyad.html").render(
        nav=[dyad_meta(cfg, d) for d in cfg["dyads"]], current=dyad_id, dyad=meta, admin=admin,
        regime=regime(con, dyad_id, t), f=forecast_view(latest),
        series=series_svg(sorted(daily.items()), s_days, start, t, label="30-day chance"),
        series_points=len(daily), score=score_summary(scored), log=log, freshness=freshness(con, now, public=not admin),
        monthly=monthly_view(con, cfg, dyad_id, t))


class RateLimit:
    """Sliding window per client. shortcut: in-process and keyed on the socket peer, which is the proxy
    when behind Tailscale/Cloudflare; key on the proxy's client-IP header once Phase 2 picks a proxy."""

    def __init__(self, n, per_s):
        self.n, self.per, self.hits = n, per_s, defaultdict(deque)

    def allow(self, key):
        now = time.monotonic()
        if len(self.hits) > 10_000:  # bound memory: forget clients with no hit inside the window
            for k in [k for k, d in self.hits.items() if not d or now - d[-1] > self.per]:
                del self.hits[k]
        q = self.hits[key]
        while q and now - q[0] > self.per:
            q.popleft()
        if len(q) >= self.n:
            return False
        q.append(now)
        return True


def create_app(public=None, db_path=None, cfg=None):
    if public is None:  # fail closed: any value other than empty/0/false/no means public (no /admin)
        public = os.environ.get("OSINT_PUBLIC", "").strip().lower() not in ("", "0", "false", "no")
    cfg = cfg or config.load()
    path = db_path or config.db_path()
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
    con = lambda: db.connect(path, readonly=True)
    cache, ttl = {}, 60 if public else 0
    limiter = RateLimit(int(os.environ.get("RATE_LIMIT_PER_MIN", 60)), 60)

    @app.middleware("http")
    async def guard(request: Request, call_next):
        if public and not request.url.path.startswith("/static/") and not limiter.allow(request.client.host if request.client else "?"):
            return PlainTextResponse("Too many requests. Try again in a minute.", status_code=429,
                                     headers={"Retry-After": "60"})
        resp = await call_next(request)
        resp.headers.update({
            "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
                                       "frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
            "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY"})
        return resp

    def cached(key, build):
        hit = cache.get(key)
        if hit and hit[0] > time.monotonic():
            return hit[1]
        html = build()
        if ttl:
            cache[key] = (time.monotonic() + ttl, html)
        return html

    @app.get("/", include_in_schema=False)
    def index():
        return RedirectResponse(f"/dyad/{next(iter(cfg['dyads']))}", status_code=302)

    @app.get("/dyad/{dyad_id}", response_class=HTMLResponse)
    def dyad(dyad_id: str):
        if dyad_id not in cfg["dyads"]:
            raise HTTPException(404)

        def build():
            c = con()
            try:
                return dyad_page(c, cfg, dyad_id, admin=not public)
            finally:
                c.close()
        return cached(("dyad", dyad_id), build)

    @app.get("/methodology", response_class=HTMLResponse)
    def methodology():
        return cached(("methodology",), lambda: env.get_template("methodology.html").render(
            nav=[dyad_meta(cfg, d) for d in cfg["dyads"]], current=None, admin=not public,
            dyads=[dyad_meta(cfg, d) for d in cfg["dyads"]]))

    @app.get("/healthz", response_class=PlainTextResponse)
    def healthz():
        c = con()  # fails (500) when the DB is missing or unreadable, so the container shows unhealthy
        try:
            c.execute("SELECT 1 FROM forecasts LIMIT 1").fetchall()
        finally:
            c.close()
        return "ok"

    if not public:
        app.include_router(admin_router(con, cfg))
    return app


def admin_router(con, cfg):
    """Private only (never mounted when OSINT_PUBLIC=1). Read-only: runs are triggered with `docker compose exec worker`."""
    r = APIRouter(prefix="/admin")

    @r.get("", response_class=HTMLResponse)
    def admin():
        c = con()
        try:
            runs = c.execute("SELECT source, finished_at AS at, rows, ok, error FROM source_runs "
                             "WHERE id IN (SELECT max(id) FROM source_runs GROUP BY source) ORDER BY source").fetchall()
            calls = c.execute("SELECT * FROM llm_calls ORDER BY id DESC LIMIT 30").fetchall()
            totals = c.execute("SELECT provider, count(*) n, sum(ok) ok, avg(tokens_in) tin, avg(tokens_out) tout, "
                               "avg(latency_ms) ms FROM llm_calls GROUP BY provider").fetchall()
            fc = c.execute("SELECT made_at, dyad, provider, p7, p30, p90, baseline_p7, baseline_p30, baseline_p90, "
                           "status FROM forecasts ORDER BY id DESC LIMIT 20").fetchall()
            size = Path(c.execute("PRAGMA database_list").fetchone()["file"]).stat().st_size
            return env.get_template("admin.html").render(
                nav=[dyad_meta(cfg, d) for d in cfg["dyads"]], current=None, admin=True,
                runs=runs, calls=calls, totals=totals, forecasts=fc, db_mb=f"{size / 2**20:.1f}")
        finally:
            c.close()
    return r

