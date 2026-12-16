# Going public (Phase 2): go/no-go

Nothing is public now. The public profile exists and has been tested locally. Exposing it is the owner's call, and only after every gate below is **pass**.

## Gates

| # | Gate | Status | Evidence / what's left |
|---|---|---|---|
| 1 | Backtest beats the base rate | **pass** | Walk-forward 2024+ (`data/reports/backtest.md`): skill 0.17 / 0.26 / 0.16 at 7 / 30 / 90 days. Quiet periods are about level with the base rate. Caveat: C and the feature set were chosen on this same window, so it is slightly optimistic; the 8 weeks of live scoring (gate 2) are the clean test. |
| 2 | At least **8 weeks** of live forecasts scored | open | Counted on each dyad's page under "Is this any good?". Needs about 112 scored 7-day calls per dyad (2 a day). Earliest pass is about 8 weeks after the server goes live. |
| 3 | Source licenses allow public display | open | See the table below. OpenSky decided 2026-12-16 (private only unless a feeder); Polymarket still needs a decision. |
| 4 | Security audit, no open high findings | **pass** (manual) | 2026-12-14. `/cso` was removed from gstack 1.104+, so this was a plain manual audit (see `SECURITY.md`): 0 high, 1 medium (= gate 5), 1 low fixed (web tiers now mount `/data` read-only), 4 low accepted. Re-run before go-live if the code changes. |
| 5 | Rate limiting and caching on public routes | **partial** | Pages are cached 60 s and each client gets 60 requests a minute (`tests/test_web.py::test_public_rate_limit`). **Before go-live:** the limiter keys on the socket peer. Behind Funnel or Cloudflare that peer is the proxy, so every visitor would share one 60/min budget. Key it on the proxy's client-IP header for whichever option is chosen. |
| 6 | Admin unreachable from the public path, shown by a rejected request | **pass** | `OSINT_PUBLIC=1` never mounts `/admin`. Local run: public `GET /admin` returned **404** while private returned 200, and no admin link appears on public pages (`test_public_profile_rejects_admin_and_serves_read_only_views`). |
| 7 | Methodology / disclaimer page | **pass** (polish pending) | `/methodology` covers definitions, sources, method, scoring and known blind spots, and every page footer carries the disclaimer. A design pass on it is still to do. |

Also before go-live: re-run gate 6 against the real public URL from outside the tailnet (phone on mobile data).

### Source licenses

| Source | Shown publicly as | License / terms | OK? |
|---|---|---|---|
| GDELT | derived counts | Free for any use, citation required (credited in footer) | yes |
| US State Dept advisories | levels (in model) | US government work, public domain | yes |
| EIA Brent | price change (in model) | US government work, public domain | yes |
| Wikimedia pageviews | z-score (in model) | CC0 | yes |
| News RSS | headline **counts** only; titles never shown | Counts only; no text redistributed | yes |
| OpenSky | nothing in public mode (freshness row, footer and methodology mention hidden; `tests/test_web.py::test_opensky_only_on_the_private_profile`) | OpenSky's reply to ticket 838499 (2026-12-16): personal non-commercial use within the API credit limits is allowed; a public-facing site or app may use the API **only if the owner is a feeder** (runs a receiver feeding OpenSky), with no money involved (no ads, donations or subscriptions); no cloud servers whitelisted; independent researchers' history (Trino) requests get no reply | **private only**. Before go-live also drop the `air_*` lines from the AI digest (`osint/digest.py`), since forecasts are shared by both profiles. If the owner becomes a feeder: re-enable both and note it here |
| Polymarket | not shown; only its name in the sources list | Terms not reviewed | **check**, or hide the row in public mode |
| Strike records | dates and descriptions, linking to sources | Own compilation; Wikipedia linked, not copied | yes |

## Exposure options

Only `web-public` ever goes out: read-only DB, no admin, no LLM, no pipeline triggers. `worker`, `web`, `/admin`, `.env` and the LLM key stay private.

| | Tailscale Funnel on :10000 | Cloudflare Tunnel | Cloud host |
|---|---|---|---|
| Setup | one command on the server | `cloudflared` container + a domain on Cloudflare | VM + DB replication (MIGRATION.md) |
| Cost | free | free tier (needs a domain, about €10 a year) | about €4–8 a month |
| URL | `https://<server>.<tailnet>.ts.net:10000`, which reveals the tailnet name | your own domain | your own domain |
| Load on the server | all traffic | all traffic, cached at Cloudflare's edge | none |
| DDoS / bots | Tailscale relays only | Cloudflare WAF, bot rules | the VM's own |
| Ports | Funnel allows only 443, 8443 and 10000; use whichever is not already serving a private service (never expose a private one) | no ports opened | n/a |
| Rollback | one command | stop the container | delete the VM |

Recommendation once the gates pass: **Cloudflare Tunnel** if you want a real domain and edge caching; **Funnel** for a quick, revocable trial.

### Exact commands: Funnel trial (proposal only, do not run before the gates pass)

```bash
cd <deploy-dir>
docker compose --profile public up -d web-public
curl -s -o /dev/null -w '%{http_code}\n' 127.0.0.1:8091/admin        # must print 404
sudo tailscale funnel --bg --https=10000 http://127.0.0.1:8091
sudo tailscale funnel status
```

**Exposed:** exactly `https://<server>.<tailnet>.ts.net:10000/` → `web-public` (dashboard pages, `/methodology`, `/static`, `/healthz`).
**Verify from outside:** on a phone with Wi-Fi off: `/dyad/IRN-ISR` returns 200, `/admin` returns 404.
**Rollback:**

```bash
sudo tailscale funnel --https=10000 off
docker compose stop web-public
```

That removes all public access. The tailnet dashboard on <serve-port> is unaffected.
