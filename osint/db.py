import sqlite3
import time
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS source_runs(
  id INTEGER PRIMARY KEY, source TEXT, started_at TEXT, finished_at TEXT,
  rows INTEGER, ok INTEGER, error TEXT);
-- ts: 'YYYY-MM-DD' for daily values, 'YYYY-MM-DDTHH:00' for hourly snapshots
CREATE TABLE IF NOT EXISTS signals(
  ts TEXT, dyad TEXT, name TEXT, value REAL, PRIMARY KEY(ts, dyad, name));
CREATE INDEX IF NOT EXISTS signals_dyad_name ON signals(dyad, name, ts);
CREATE TABLE IF NOT EXISTS gdelt_seen(file TEXT PRIMARY KEY, ingested_at TEXT);
CREATE TABLE IF NOT EXISTS headlines(
  url TEXT PRIMARY KEY, ts TEXT, source TEXT, title TEXT, dyads TEXT);
CREATE TABLE IF NOT EXISTS strike_days(
  date TEXT, dyad TEXT, attacker TEXT, target TEXT, kind TEXT,
  description TEXT, citations TEXT, PRIMARY KEY(date, dyad, attacker));
CREATE TABLE IF NOT EXISTS forecasts(
  id INTEGER PRIMARY KEY, made_at TEXT, dyad TEXT, provider TEXT, model TEXT,
  p7 REAL, p30 REAL, p90 REAL, window_start TEXT, window_end TEXT, confidence TEXT,
  drivers TEXT, changes TEXT, baseline_p7 REAL, baseline_p30 REAL, baseline_p90 REAL,
  digest TEXT, tokens_in INTEGER, tokens_out INTEGER, latency_ms INTEGER, status TEXT);
CREATE INDEX IF NOT EXISTS forecasts_dyad_made ON forecasts(dyad, made_at);
CREATE INDEX IF NOT EXISTS source_runs_source ON source_runs(source, id);
CREATE INDEX IF NOT EXISTS headlines_ts ON headlines(ts);
CREATE TABLE IF NOT EXISTS llm_calls(
  id INTEGER PRIMARY KEY, ts TEXT, dyad TEXT, provider TEXT, model TEXT,
  tokens_in INTEGER, tokens_out INTEGER, latency_ms INTEGER, ok INTEGER, error TEXT);
-- hidden A/B: the same AI call without the monthly research, scored later to see whether research helps
CREATE TABLE IF NOT EXISTS forecast_shadow(
  made_at TEXT, dyad TEXT, variant TEXT, provider TEXT, model TEXT,
  p7 REAL, p30 REAL, p90 REAL, status TEXT, PRIMARY KEY(made_at, dyad, variant));
CREATE TABLE IF NOT EXISTS research_reports(
  month TEXT, source TEXT, produced_at TEXT, sha TEXT, ingested_at TEXT, doc TEXT,
  PRIMARY KEY(month, source));
CREATE TABLE IF NOT EXISTS research_scores(
  month TEXT, source TEXT, indicator TEXT, dyad TEXT, score REAL, change REAL, confidence TEXT,
  PRIMARY KEY(month, source, indicator, dyad));
"""


def connect(path, readonly=False):
    if readonly:
        con = sqlite3.connect(f"file:{Path(path).as_posix()}?mode=ro", uri=True, check_same_thread=False)
    else:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        con = sqlite3.connect(path)
        con.execute("PRAGMA journal_mode=WAL")
        con.executescript(SCHEMA)
    con.execute("PRAGMA busy_timeout=10000")
    con.row_factory = sqlite3.Row
    return con


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def put_signals(con, rows, add=False):
    """rows: iterable of (ts, dyad, name, value). add=True sums into existing values."""
    rows = list(rows)
    sql = "INSERT INTO signals VALUES(?,?,?,?) ON CONFLICT(ts,dyad,name) DO UPDATE SET value=" + (
        "value+excluded.value" if add else "excluded.value")
    con.executemany(sql, rows)
    return len(rows)

