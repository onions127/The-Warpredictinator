import argparse
import logging
import sys
import traceback
from datetime import date

import httpx
import pandas as pd

from . import config, db, features, gdelt, model, research, sources

log = logging.getLogger("osint")
UA = "osint-iran/0.1 (self-hosted research tool; https://www.gdeltproject.org attribution)"


def client():
    return httpx.Client(timeout=60, headers={"User-Agent": UA}, follow_redirects=True)


def run_source(con, name, fn):
    """Run one collector; a failure is logged and recorded, never raised."""
    started = db.now()
    try:
        rows, ok, err = fn(), 1, None
        con.commit()
    except Exception as e:  # one broken source must not stop the others
        con.rollback()
        rows, ok, err = 0, 0, f"{type(e).__name__}: {e}"
        log.error("%s failed: %s", name, err)
        log.debug(traceback.format_exc())
    with con:
        con.execute("INSERT INTO source_runs(source,started_at,finished_at,rows,ok,error) VALUES(?,?,?,?,?,?)",
                    (name, started, db.now(), rows, ok, err))
    return rows, ok, err


def collect(cfg, con, only=None):
    jobs = {"gdelt_live": lambda c: gdelt.live(con, cfg, c),
            "gdelt_daily": lambda c: gdelt.daily_recent(con, cfg, c),
            "research": lambda c: research.fetch(con, cfg, c)}
    jobs.update({k: (lambda c, f=f: f(con, cfg, c)) for k, f in sources.SOURCES.items()})
    unknown = sorted(set(only or ()) - set(jobs))
    if unknown:
        raise model.NoData(f"unknown source {', '.join(unknown)}; choose from: {', '.join(jobs)}")
    results = {}
    with client() as c:
        for name, job in jobs.items():
            if only and name not in only:
                continue
            results[name] = run_source(con, name, lambda: job(c))
    width = max(map(len, results))
    for name, (rows, ok, err) in results.items():
        print(f"{name:<{width}}  {rows:>7} rows  {'ok' if ok else 'FAILED: ' + err}")
    return results


def main(argv=None):
    try:
        return _main(argv)
    except (model.NoData, research.Invalid) as e:  # expected states (no history yet, typo): one line, no traceback
        print(f"error: {e}", file=sys.stderr)
        return 1


def _main(argv=None):
    p = argparse.ArgumentParser(prog="osint")
    p.add_argument("--config")
    p.add_argument("-v", action="store_true")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collect", help="run every collector once")
    c.add_argument("--only", nargs="*")
    b = sub.add_parser("backfill", help="GDELT 1.0 daily + Wikipedia + Brent history")
    b.add_argument("--start", default="2015-01-01")
    b.add_argument("--end", default=None)
    sub.add_parser("features", help="build the daily feature table and print its shape")
    bt = sub.add_parser("backtest", help="walk-forward backtest -> data/reports/backtest.md")
    bt.add_argument("--test-start", default="2024-01-01")
    fc = sub.add_parser("forecast", help="make one forecast per dyad now")
    fc.add_argument("--provider", nargs="*", help="override provider order, e.g. --provider none")
    ex = sub.add_parser("experiment", help="test adding/dropping model features (research/protocol.md)")
    ex.add_argument("--add", nargs="*", default=[])
    ex.add_argument("--drop", nargs="*", default=[])
    ex.add_argument("--window", nargs="+", default=["screen"], choices=["screen", "confirm", "confirm_ex2026"])
    ex.add_argument("--note", default="", help="hypothesis and expected sign, written before running")
    rp = sub.add_parser("research-prompt", help="print the monthly deep-research prompt")
    rp.add_argument("--month", help="YYYY-MM (default: this month)")
    ri = sub.add_parser("research-ingest", help="validate and load research/YYYY-MM files")
    ri.add_argument("paths", nargs="+")
    ri.add_argument("--check", action="store_true", help="validate only (no database needed)")
    sub.add_parser("run", help="scheduler loop: collectors + adaptive forecasts")
    sv = sub.add_parser("serve", help="web dashboard (OSINT_PUBLIC=1 for the read-only public profile)")
    sv.add_argument("--host", default="127.0.0.1")
    sv.add_argument("--port", type=int, default=8000)
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.v else logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    cfg = config.load(args.config)
    if args.cmd == "serve":  # read-only: never opens the DB for writing
        import uvicorn
        from .web import create_app
        uvicorn.run(create_app(cfg=cfg), host=args.host, port=args.port, proxy_headers=False, access_log=False)
        return 0
    if args.cmd == "research-ingest" and args.check:
        from pathlib import Path
        for f in [f for p in args.paths for f in research.files(Path(p))]:
            print(f, *research.ingest(None, cfg, f.read_bytes(), check=True))
        return 0
    if args.cmd == "research-prompt" and not config.db_path().exists():
        print(research.build_prompt(cfg, args.month or date.today().isoformat()[:7]))
        return 0
    con = db.connect(config.db_path())
    if args.cmd == "research-prompt":
        print(research.build_prompt(cfg, args.month or date.today().isoformat()[:7], con))
        return 0
    if args.cmd == "research-ingest":
        from pathlib import Path
        for f in [f for p in args.paths for f in research.files(Path(p))]:
            print(f, *research.ingest(con, cfg, f.read_bytes()))
        if any(Path(p).resolve().is_relative_to(research.RESEARCH) for p in args.paths):
            print("latest.json:", research.write_latest())
        return 0

    if args.cmd == "collect":
        res = collect(cfg, con, args.only)
        return 0 if any(ok for _, ok, _ in res.values()) else 1
    if args.cmd == "backfill":
        from datetime import datetime, timedelta, timezone
        start = date.fromisoformat(args.start)
        end = date.fromisoformat(args.end) if args.end else datetime.now(timezone.utc).date() - timedelta(days=1)
        with client() as cl:
            run_source(con, "eia", lambda: sources.eia(con, cfg, cl))
            wiki_start = max(start, date(2015, 7, 1))  # pageview API starts July 2015
            run_source(con, "wiki_backfill", lambda: sources.wiki(con, cfg, cl, wiki_start, end))
            run_source(con, "gdelt_backfill", lambda: gdelt.daily(con, cfg, cl, start, end))
        return 0
    from . import labels, pipeline
    if args.cmd == "features":
        rows = labels.load()
        labels.sync(con, rows)
        df = pipeline.frame(con, cfg, pipeline.today(), rows)
        for dyad, g in df.groupby("dyad"):
            print(f"{dyad}: {len(g)} rows {g.index.min().date()} -> {g.index.max().date()}, "
                  f"strike days {int(g.index.isin(pd.to_datetime(labels.strike_dates(rows, dyad))).sum())}, "
                  f"features non-null {g[features.FEATURES].notna().all(axis=1).mean():.0%}")
        print(f"strike_days table: {con.execute('SELECT count(*) FROM strike_days').fetchone()[0]} rows "
              f"from {len(rows)} cited entries")
        return 0
    if args.cmd == "backtest":
        sc, _ = pipeline.backtest_report(con, cfg, args.test_start)
        print(sc.to_string(index=False))
        print(f"full report: {config.db_path().parent / 'reports' / 'backtest.md'}")
        return 0
    if args.cmd == "forecast":
        for dyad, provider, p, status, ntok in pipeline.run_forecast(con, cfg, args.provider):
            print(f"{dyad}: p7={p[0]:.3f} p30={p[1]:.3f} p90={p[2]:.3f} via {provider} "
                  f"(digest ~{ntok} tokens) {status}")
        return 0
    if args.cmd == "experiment":
        res, verdict, years = pipeline.experiment(con, cfg, args.add, args.drop, args.window)
        print(res.to_string(index=False))
        if years is not None:
            print("\nscreen, 30-day Brier per held-out year (lower is better):")
            print(years.to_string(index=False))
        print(f"verdict: {verdict}")
        change = " ".join([f"+{a}" for a in args.add] + [f"-{d}" for d in args.drop])
        deltas = "; ".join(f"{r.window} {r.h}d {r.delta:+.3f}" for r in res.itertuples())
        log = research.RESEARCH / "experiments.md"
        with open(log, "a", encoding="utf-8") as f:
            f.write(f"| {date.today()} | {change} | {args.note} | {deltas} | {verdict} |\n")
        print(f"logged to {log}")
        return 0
    if args.cmd == "run":
        return scheduler(cfg, con)


def scheduler(cfg, con):
    """One loop, one job at a time: runs never overlap. Intervals in minutes."""
    import time
    from datetime import datetime
    from . import pipeline
    from .web import EXPECTED_MIN  # one cadence table for the scheduler and the dashboard's freshness check
    groups = {}
    for name, every in EXPECTED_MIN.items():
        groups.setdefault(every, []).append(name)
    last, retry_at = {}, 0.0
    while True:
        now = time.monotonic()
        for every, names in groups.items():
            if now - last.get(every, -1e9) >= every * 60:
                last[every] = now
                collect(cfg, con, names)
        try:
            if now >= retry_at and pipeline.forecast_due(con, cfg, datetime.now(pipeline.TZ)):
                for row in pipeline.run_forecast(con, cfg):
                    log.info("forecast %s", row)
        except Exception:
            retry_at = now + 30 * 60  # back off: a crash after the LLM call must not re-spend quota every minute
            log.exception("forecast failed; retrying in 30 min")
        time.sleep(60)


if __name__ == "__main__":
    sys.exit(main())
