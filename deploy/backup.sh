#!/bin/sh
# Daily rotating SQLite backup, one file per weekday, made with SQLite's backup API (safe while the worker writes).
# cron: 30 3 * * * sh <deploy-dir>/deploy/backup.sh
cd "$(dirname "$0")/.." || exit 1
docker compose exec -T worker python -c "
import os, sqlite3, time
os.makedirs('/data/backup', exist_ok=True)
sqlite3.connect('/data/osint.db').backup(sqlite3.connect('/data/backup/osint-' + time.strftime('%a') + '.db'))"
