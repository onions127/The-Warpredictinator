# QA report: OSINT Iran dashboard + CLI (2026-12-14)

Surfaces: functional (HTTP routes on private and public profiles, CLI). Visual/browser checks were done in the
design audit just before (`.impeccable/audit/`). Isolation: DB copies in the scratchpad; Docker check on ./data-docker.

## Contracts

| Contract | Result |
|---|---|
| `/` redirects to first dyad; both dyad pages 200; unknown/lowercase/script-injected dyad 404, no reflection | pass |
| `/methodology` 200; `/docs`, `/openapi.json` 404; static path traversal 404; POST 405 | pass |
| Private `/admin` 200 | **fail -> fixed (ISSUE-001)** |
| Public `/admin` and `/admin/` 404 (local and Docker), no Admin link in public HTML | pass |
| Public security headers (CSP, nosniff, no-referrer, DENY) | pass |
| Public rate limit: 429 + Retry-After after the limit; /static exempt | pass |
| Public 60 s cache holds through a DB change; private shows it at once | pass (new test) |
| Empty DB: dyad page renders "No forecast yet" | pass; copy was wrong -> fixed (ISSUE-005) |
| Missing DB: healthz 500 (container unhealthy), no file created | pass |
| Missing DB: dyad page bare "Internal Server Error" | deferred (low) |
| HEAD on pages | 405, deferred (low) |
| CLI: no args -> usage, exit 2 | pass |
| CLI: forecast --provider none / bogus -> baseline with fallback status | pass |
| CLI: collect --only eia (live fetch) | pass |
| CLI: features / forecast on a fresh DB | **traceback -> fixed (ISSUE-002)** |
| CLI: collect --only <typo> | **traceback -> fixed (ISSUE-003)** |
| CLI: backtest --test-start after the last known outcome | **traceback -> fixed (ISSUE-004)** |
| CLI `status` | does not exist; /admin covers it |

## Issues

- **ISSUE-001 (high, fixed).** Windows sets `PUBLIC=C:\Users\Public`. Since the review made the switch fail closed,
  every local run on Windows started as the public profile and hid `/admin`. Renamed the switch to `OSINT_PUBLIC`
  (web.py, compose.yaml, launch.json). Test: `test_windows_public_folder_variable_does_not_hide_admin`.
- **ISSUE-002 (medium, fixed).** `features`/`forecast` on a DB without 90 days of history crashed with
  "No objects to concatenate". Now `error: no dyad has enough news history yet ... see DEPLOY.md`, exit 1.
- **ISSUE-003 (low, fixed).** `collect --only nosuchsource` crashed in `max()`. Now lists the valid sources.
- **ISSUE-004 (low, fixed).** `backtest --test-start 2030-01-01` crashed with KeyError 'h'. Now says to pick an earlier start.
- **ISSUE-005 (medium, fixed).** Empty state said the first forecast comes "after a day of data"; it needs ~3 months.
- Tests for 002-004: `test_cli_explains_instead_of_crashing`, `test_backtest_after_the_last_known_outcome_says_so`.

Summary: 5 issues, 5 fixed and verified (red before, green after, live replay), 2 low deferred to TODOS.md. 59 tests pass.
