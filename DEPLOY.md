# Deploy to a home server (Phase 1, tailnet only)

Target: `<deploy-dir>/` on the server, data on the SSD, dashboard on the tailnet only.
Every step has **Verify** and **Rollback**. Run the the server commands yourself over Tailscale SSH and paste the output back if anything looks off.

What runs:

| Container | Does | Memory limit | Port |
|---|---|---|---|
| `worker` | collectors, forecasts, LLM calls | 384 MB | none |
| `web` | private dashboard + `/admin`, read-only DB | 192 MB | `127.0.0.1:8090` |
| `web-public` | Phase 2 only, off by default (`--profile public`) | 192 MB | `127.0.0.1:8091` |

Measured on the Windows build (Docker 29.9): worker peak **148 MiB** (forecast and backtest), collect 63 MiB, web 89 MiB. Image 1.14 GB. DB 23 MB after the 2015–2026 backfill.

---

## 0. Check the server has room (read-only)

```bash
df -h /home /var/lib/docker
free -m
ss -ltn '( sport = :8090 or sport = :8091 )'
sudo tailscale serve status
```

**Verify:** at least 5 GB free on the SSD; nothing listening on 8090/8091; `serve status` does **not** list `:<serve-port>`. If it does, pick another free port and use that one.
**Rollback:** nothing changed.

## 1. Copy the code (on Windows, PowerShell, in the project folder)

```powershell
git archive --format=tar.gz -o osint-iran.tgz HEAD
```

```powershell
scp osint-iran.tgz <user>@<server>:<deploy-parent>/
```

Then on the server:

```bash
mkdir -p <deploy-dir> && tar -xzf <deploy-dir>.tgz -C <deploy-dir> && rm <deploy-dir>.tgz
ls <deploy-dir>
```

**Verify:** the listing shows `compose.yaml`, `Dockerfile`, `osint/`, `config/` (with `strike_days.csv`).
**Rollback:** `rm -rf <deploy-dir>`

## 2. Copy the database (saves a 45-minute backfill)

On Windows, flush the write-ahead log into the main file first, then copy:

```powershell
uv run python -c "import sqlite3; sqlite3.connect('data/osint.db').execute('PRAGMA wal_checkpoint(TRUNCATE)')"
```

```powershell
scp data/osint.db <user>@<server>:<deploy-dir>/data/osint.db
```

On the server, give the container user (uid 10001) the data folder:

```bash
cd <deploy-dir>
sudo chown -R 10001:10001 data
ls -la data
```

**Verify:** `data/osint.db` is about 25 MB and owned by `10001`.
**Rollback:** `sudo chown -R <user>:<user> data && rm data/osint.db`

## 3. Secrets

```bash
cd <deploy-dir>
cp .env.example .env && chmod 600 .env
nano .env        # set GEMINI_API_KEY; leave OLLAMA_BASE_URL empty unless Ollama is reachable
```

**Verify:** `ls -l .env` shows `-rw-------`. Both lines may stay empty: the app then runs on the statistical model alone.
**Rollback:** `rm .env`

## 4. Build and start

```bash
cd <deploy-dir>
docker compose build
docker compose up -d worker web
```

**Verify:**

```bash
docker compose ps                                   # worker Up, web Up (healthy) after ~1 min
curl -s 127.0.0.1:8090/healthz                      # ok
curl -s -o /dev/null -w '%{http_code}\n' 127.0.0.1:8090/dyad/IRN-ISR   # 200
docker compose logs --tail 30 worker                # collector lines ending in "ok"
docker stats --no-stream                            # worker < 384MiB, web < 192MiB
```

Make a first forecast now instead of waiting for 08:00/20:00:

```bash
docker compose exec worker python -m osint forecast
```

**Rollback:** `docker compose down` (data stays in `./data`).

## 5. Publish on the tailnet with Tailscale Serve

Careful: SSH to the server runs over Tailscale. Serve only adds an HTTPS listener and does not touch SSH, but **never** run `tailscale serve reset` (it drops every other Serve listener on the host) and never touch ports other services already use.

```bash
sudo tailscale serve --bg --https=<serve-port> http://127.0.0.1:8090
sudo tailscale serve status
```

**Verify:** `serve status` lists `:<serve-port> → http://127.0.0.1:8090` and the existing entries unchanged. On your phone (on the tailnet) open `https://<server>.<your-tailnet>.ts.net:<serve-port>/`.
**Rollback:** `sudo tailscale serve --https=<serve-port> off`. That removes only this listener.

## 6. Backups (optional, recommended)

Rotating daily copy, one per weekday, made with SQLite's backup API, so it's safe while the worker writes (`deploy/backup.sh`):

```bash
( crontab -l 2>/dev/null; echo '30 3 * * * sh <deploy-dir>/deploy/backup.sh' ) | crontab -
sh <deploy-dir>/deploy/backup.sh && ls -la <deploy-dir>/data/backup
```

**Verify:** the test run above lists `osint-<Day>.db`; `crontab -l` shows the line. Copying those to `the NAS` is fine; the live DB stays on the SSD.
**Rollback:** `crontab -e` and delete the line.

---

## Updating

On Windows, repeat step 1 (it overwrites code, never `data/` or `.env`). Then on the server:

```bash
cd <deploy-dir>
docker tag osint-iran:current osint-iran:previous
docker compose build && docker compose up -d worker web
```

**Verify:** as in step 4.
**Rollback:** `IMAGE_TAG=previous docker compose up -d worker web`

**New strike days only:** edit `config/strike_days.csv` (copy it over like step 1). The worker mounts `config/` read-only and reads the file at every forecast, so no rebuild or restart is needed.

## Everyday commands

```bash
docker compose exec worker python -m osint collect          # all collectors once
docker compose exec worker python -m osint forecast         # forecast now (uses the LLM if a key is set)
docker compose exec worker python -m osint backtest         # writes data/reports/backtest.md
docker compose logs -f worker
```

## Remove everything

```bash
sudo tailscale serve --https=<serve-port> off
cd <deploy-dir> && docker compose down
docker image rm osint-iran:current osint-iran:previous
rm -rf <deploy-dir>      # deletes the database too: copy data/osint.db somewhere first
```
