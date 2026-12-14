# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Server-rendered HTML (FastAPI + Jinja2), one CSS file, inline SVG charts, no JS framework and no build step. Chosen to keep the stack small enough for a home server.

## Users

- **Phase 1 (now):** the owner alone, on his tailnet. Uses it equally as a quick phone glance (a couple of times a day, especially when news breaks) and as a desktop deep read of drivers, charts and the forecast log.
- **Phase 2 (only if Phase 1 earns it):** strangers on a public, read-only dashboard who need to understand what the number means and how far to trust it, without any background.

## Product Purpose

Estimate the probability of a direct state-on-state strike between Iran and Israel, and between Iran and the United States, within 7, 30 and 90 days, plus a most-likely date window and a confidence level. Success means forecasts that beat the base rate in backtest and in live scoring, and a reader who understands both the number and its limits.

## Positioning

Nearly all the work is deterministic code: collection, counting, z-scores and a statistical baseline, all reproducible. One LLM call per forecast reads a small digest of aggregates and explains the call; if it fails, the baseline stands. The tool keeps a public score of its own past forecasts so it can be judged rather than trusted.

## Operating Context

Forecasts run twice a day and up to every 4 hours when risk is high. Sources are public OSINT (GDELT, State Dept advisories, OpenSky, EIA Brent, Wikipedia pageviews, RSS headline counts, Polymarket as a benchmark only). Labels are hand-curated strike days with citations in config/strike_days.csv. 2026 has been an active-conflict year, so the regime (quiet or active) matters as much as the number.

## Capabilities and Constraints

- Per dyad: P7/P30/P90, statistical baseline beside the final number, regime, most-likely window, top drivers referencing digest fields, what would change the call, source freshness, risk time series, scored forecast log.
- Runs on a home server with a ≤1 GB RAM budget; pages must be light.
- Phase 2 shows only read-only public views; admin and anything that calls the LLM stay private.
- Some sources restrict display (Polymarket terms unverified; RSS titles not shown publicly).

## Brand Commitments

None yet. Working name: OSINT Iran.

## Evidence on Hand

Real backtest results and live forecasts once generated (data/reports/backtest.md, forecasts table). No testimonials, users or endorsements exist; never fabricate them.

## Product Principles

1. An estimate, never a prophecy: every number carries its uncertainty, baseline and track record.
2. Show the working: drivers point at real fields; method is open.
3. Honest about failure: if the model does not beat the base rate, say so on the page.
4. Calm under pressure: the page is read when news is alarming; it must not amplify alarm.
5. Glanceable first, deep second.

## Accessibility & Inclusion

Probabilities must never rely on colour alone; text values always present. Readable on a phone in sunlight and on a desktop.
