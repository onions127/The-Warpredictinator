# When to move off the server, and how

The stack is small: measured peak about 150 MiB for the worker and 90 MiB for web, with a 23 MB database after 11 years of history. Nothing needs moving now. Move when one of these triggers holds.

## Triggers (measurable)

| Trigger | Threshold | How to measure on the server |
|---|---|---|
| Worker RAM | peak > 300 MiB (80% of its 384 MiB limit), or any OOM kill | `docker compose exec worker sh -c 'echo $(( $(cat /sys/fs/cgroup/memory.peak) / 1048576 ))'` · `docker inspect osint-iran-worker-1 --format '{{.State.OOMKilled}}'` |
| Host RAM | under 1 GiB available for most of a day | `free -m` (the "available" column) |
| DB size | over 2 GB, or SSD under 15 GB free | `du -h data/osint.db` · `df -h /home` |
| Collector lag | GDELT 15-min feed over 1 hour behind on 3+ days in a week | `/admin` page, or the SQL below |
| Collector failures | more than 10% of runs failing in a day | SQL below |
| Forecast time | a forecast run over 5 minutes, or "database is locked" in logs | `docker compose logs worker \| grep -E "forecast\|locked"` |
| Scope | more than about 10 dyads, or adding a heavy source (GDELT GKG, full-text news) | config change |

```bash
docker compose exec worker python -c "
import sqlite3; c = sqlite3.connect('/data/osint.db')
print(c.execute(\"SELECT source, round(100.0*sum(ok=0)/count(*),1) AS fail_pct, max(finished_at) FROM source_runs WHERE finished_at >= datetime('now','-1 day') GROUP BY source\").fetchall())"
```

## Target options

| Option | When | Cost | Notes |
|---|---|---|---|
| Raise limits on the server | RAM trigger only, host has room | none | Edit `mem_limit` in `compose.yaml`; up to about 1 GB total stays within the budget. |
| Another home machine | the server is busy or short on SSD | none | Same compose file; move the data as below. |
| Small cloud VM (2 vCPU / 4 GB) | Phase 2 traffic, or the server at its limits | about €4–8 a month (**running cost: ask the owner first**) | Same compose file. Public web can live there while the worker stays home. |
| Split: worker at home, public web in the cloud | Phase 2 only | VM, plus object storage for replication | Replicate the DB one way to a read-only copy (for example Litestream). The public host never holds API keys. |
| Postgres | only with several writers (more than one worker) | none to small | Not needed while one worker writes. SQLite in WAL mode handles a writer plus readers. |

## Moving the data, step by step

1. **Freeze writes:** `docker compose stop worker` (web stays up and read-only).
2. **Consistent copy:** `docker compose exec -T web python -c "import sqlite3; s=sqlite3.connect('file:/data/osint.db?mode=ro', uri=True); s.backup(sqlite3.connect('/data/move.db'))"` (web's read-only container can still write in `/data`).
3. **Check it:** `python3 -c "import sqlite3; c=sqlite3.connect('data/move.db'); print(c.execute('PRAGMA integrity_check').fetchone(), c.execute('SELECT count(*) FROM signals').fetchone(), c.execute('SELECT count(*) FROM forecasts').fetchone())"`. Note the counts.
4. **Transfer:** `scp data/move.db <target>:<path>/data/osint.db`, plus the project folder (DEPLOY step 1) and `.env` (`chmod 600` there).
5. **Start on the target:** DEPLOY steps 2–4 (ownership, build, `up -d`). Re-run step 3's check there: same counts.
6. **Switch access:** remove the old Serve listener (`sudo tailscale serve --https=<serve-port> off` on the server) and add one on the target, the same way.
7. **Keep the old copy** stopped, not deleted, for two weeks.

**Rollback:** on the target `docker compose down`; on the server `docker compose start worker` and re-add the Serve listener. Forecasts made on the target in between are lost unless you copy its DB back the same way.
