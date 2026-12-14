# Security audit (2026-12-14)

Manual audit of the whole repository (gstack's `/cso` was removed in gstack 1.104; its changelog reports a plain
audit request finds more real issues). Read in full: `web.py`, `sources.py`, `gdelt.py`, `llm.py`, `digest.py`,
`db.py`, templates, `Dockerfile`, `compose.yaml`, `deploy/backup.sh`, DEPLOY.md steps 3–6. Git history scanned for
key patterns (none). Status: **complete for the code; dependency CVE scan not run** (no scanner installed).

## Trust boundaries

- **Visitors (Phase 2):** only `web-public`: GET pages, `/methodology`, `/healthz`, `/static`. No input reaches SQL or
  the filesystem except the dyad id, checked against config before use and before the cache key.
- **Tailnet:** private `web` incl. read-only `/admin` (no actions). Runs need SSH + `docker compose exec`.
- **Upstream data:** GDELT zips, RSS XML, JSON APIs, EIA XLS, all over HTTPS from URLs in config.
- **LLM:** sees only `digest.build` output: numbers, the hand-cited strike file and, since the monthly research,
  up to four event titles (60 chars) from `research/YYYY-MM/indicators.*.json`. No headline titles or links, so there
  is **no prompt-injection path** from RSS. Research files reach the worker only after a merge to `main` (owner
  review), are schema-checked (links must be http(s), sizes capped at 1 MB) and shown autoescaped. Output is schema-checked; its text is
  shown HTML-escaped (Jinja autoescape); only the server-built SVG and the sample-mode CSS use `|safe`.

## Findings

| ID | Severity | Status | Finding |
|---|---|---|---|
| S1 | medium | open (= PUBLIC.md gate 5) | Behind Funnel/Cloudflare the rate limiter sees one peer (the proxy), so one visitor can use up the 60/min budget for everyone. Key on the chosen proxy's client-IP header, only for requests from that proxy. |
| S2 | low | **fixed** | Web tiers mounted `/data` read-write though they only read; a compromised public container could rewrite forecasts. `compose.yaml` now mounts it `:ro` for web/web-public (worker keeps rw). Checked in Docker: pages and healthz 200, web cannot write, and it still sees worker writes under WAL. |
| S3 | low | accepted | Downloads are read fully into memory and one very long line inside a GDELT zip would be buffered whole. Needs control of GDELT's HTTPS endpoint; worst case the worker hits its 384 MB cap and restarts. Size cap is in TODOS.md. |
| S4 | low | accepted | RSS parsed with `xml.etree` (no external entities; expat in Python 3.11 limits entity expansion). Feeds are fixed HTTPS URLs in config. |
| S5 | low | accepted | CSP allows `'unsafe-inline'` styles (bar widths are inline `style=`). No script is allowed at all (`default-src 'self'`, no inline script), so this does not open XSS. |
| S6 | low | accepted | Base images pinned by tag, not digest; Python deps pinned by `uv.lock` (`--frozen`). Pin digests if supply-chain risk matters more later. |

Checked and fine: path traversal under `/static` (404), unknown/injected dyad ids (404, not reflected), no OpenAPI/docs
routes, 500s show no traceback, `uvicorn proxy_headers=False` (client IP not spoofable), Gemini key sent in a header
and never logged, `.env` git-ignored and only on the worker, containers non-root / read-only rootfs / caps dropped /
no-new-privileges / no Docker socket, Tailscale step uses Serve on <serve-port> only (never Funnel, never `serve reset`).
