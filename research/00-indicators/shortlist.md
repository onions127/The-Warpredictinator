# Merged indicator shortlist (Claude + Gemini)

Inputs: [claude-report.md](claude-report.md) / [claude-report.json](claude-report.json) (55 indicators) and [gemini.md](gemini.md) / [gemini.json](gemini.json) (48 indicators). Merged on 2026-12-15. This file is the input for `config/indicators.yaml` and the backtest protocol (M2).

Rules used:
- An indicator is **Agreed** when both runs propose it. Ids below use the Claude id; the Gemini id is in brackets.
- An evidence claim counts only if it has a working source URL for the specific claim. Gemini cites mostly homepages, so its claims are marked ✗ (contradicted) or ? (not checked) unless the Claude run confirmed them.
- **Backfill 2015** means free data, known at the time, back to 2015.

## Tier 1: backtest first (hard, backfillable, agreed or strongly evidenced)

| # | Indicator | Agreed? | Backfill 2015 | Lead | Evidence status |
|---|---|---|---|---|---|
| 1 | `senior_figure_killed_14d` [`senior_irgc_proxy_commander_killing`] | Both | yes (hand-coded) | 4–14 d | Confirmed: 2018, 2020, Apr 2024, Oct 2024. False alarm: Aug 2024. Use Gemini's `exp(-d/10)` decay as a second form. |
| 2 | `retaliation_vow_open` [soft `khamenei_irgc_operational_vow`] | Both | yes as an event; no as a daily soft score | 1–10 wk | Confirmed for 2018, Apr 2024, Aug 2024. Gemini's claim of Khamenei vows on 3 and 10 Apr 2024: ? |
| 3 | `us_ordered_departure_14d` [`embassy_drawdowns_evacuations`] | Both | yes | 1 d–5 wk | Confirmed: May 2019, Jun 2025. Feb 2026 is Wikipedia only. Gemini's "preceded Jan 2020": ✗ (none found). |
| 4 | `iaea_resolution_against_iran` + `iaea_board_week` [`iaea_bog_censure_resolutions`] | Both (board-week calendar is Claude's) | yes | 0–4 wk | Confirmed: Jun 2025, Jun 2026, Sep 2026. False alarms: Jun and Nov 2024. |
| 5 | `us_deadline_days_left` + `agreement_expiry_days_left` [soft `us_presidential_ultimatum_deadline`, `ceasefire_expiry_violation_status`] | Both (as a hard day count it is Claude's) | yes | 0–14 d after expiry | Confirmed: Mar 2025 letter, 20 Feb 2026 deadline, 17 Aug 2026 MoU expiry → 30 Aug. |
| 6 | `talks_breakdown_14d` [soft `us_iran_mediation_talks_status`] | Both | yes | 0–14 d | Confirmed for 2026 (Apr 11, Jun 1, Jul 8, Nov 3). |
| 7 | `gdelt_cameo_15_force_posture` | Both | yes | 1–4 wk | Untested; costs almost nothing to add. |
| 8 | `israel_lebanon_escalation` [`hezbollah_cross_border_intensity`] | Both | yes, if from GDELT (Gemini used ACLED: licence problem, and no data before 2016) | 1 d–3 wk | Confirmed: Oct 2024, Jun 2026 (Ramat David). |
| 9 | `oil_implied_vol_ovx` [`oil_ovx_implied_volatility`] | Both | yes | coincident–2 wk | Gemini's "spiked before Oct 2024 / Jun 2025": ?. Take data from CBOE CSV, not FRED. |
| 10 | `rial_free_market_return` [`iran_rial_free_market_rate`] | Both | yes (bonbast archive from 2012) | coincident–4 wk | Gemini's "Feb 2026 new lows": ✗ (the collapse was Dec 2025). Lead not shown yet. |
| 11 | `gpr_daily_index` | Claude only | yes | 1–4 wk | Established academic series; free. |
| 12 | `gdelt_cameo_17_coerce` | Claude only | yes | 1–14 d | Confirmed: 2026 seizure and blockade triggers (Apr 19, Sep 8–9). |

## Tier 2: backtest next (hard, weaker or partial history)

| Indicator | Source | Note |
|---|---|---|
| `us_carriers_centcom` (+ Gemini `us_naval_warships_red_sea_gulf`, the destroyer count) | Both | USNI archive confirmed only from Nov 2017; Gemini's "since 2015": ✗ unverified. Many false alarms. |
| `carrier_or_bomber_surge_event` [`us_bomber_deployments_diego_garcia`] | Both | B-2s in Mar 2025 preceded the war by about 10 weeks (a 90-day signal). Gemini's "surge before Feb 2026": ?. |
| `air_defense_deployment_event` [`us_thaad_patriot_deployments`] | Both | THAAD to Israel 13 Oct 2024, before 26 Oct: plausible (?). Mostly reactive. |
| `iaea_heu_stockpile` [`iaea_60_90_uranium_stockpile`] + Gemini `nuclear_breakout_time_days` | Both | Index by leak or publication date (both runs agree). Unknown after Jun 2025. |
| `shekel_ta35_stress` [`israeli_shekel_ta35_divergence`] | Both | Claude rates it speculative, Gemini moderate; test it. |
| `brent_wti_spread` | Gemini only | Cheap (EIA). Mechanism plausible; evidence ?. |
| `israel_5y_cds` | Gemini only | Likely paid data; check for a free source first. |
| `proxy_attacks_on_us_forces` [`acled_proxy_attacks_us_forces`] | Both | Build from GDELT, not ACLED (EULA restricts ML use). Tower 22 shows proxy volume did not lead to a direct strike. |
| `fordow_natanz_activity_alerts` | Gemini only | Hand-coded events; evidence ?. |
| `us_election_proximity` [`us_election_proximity_war_powers`] | Both | Agreed sign for IRN–USA is −; Gemini also gives − for IRN–ISR. |
| `gdelt_gkg_military_iran_share` [`gdelt_gkg_wmd_conflict_tone`] | Both | Heavy backfill; use BigQuery. |
| `inspector_access_restriction`, `nuclear_deadline_days_left` [`jcpoa_snapback_deadline_proximity`] | Both | Weak; snapback 2025 was a false alarm. |

## Live-only / soft (score monthly, validate live; never backfill)

- Leader-rhetoric scores. Gemini's split is better: Iran (`khamenei_irgc_operational_vow`), US president, and Israeli PM/DM, each with a 0–3 rubric.
- Talks status and ceasefire integrity (Gemini rubrics). They sit alongside the hard event versions in Tier 1.
- Airspace/NOTAM, airline suspensions, Home Front Command guidance. These are nowcast signals for the intraday digest.
- Hormuz transits (PortWatch from 2019) and war-risk premium. Both runs agree they move with strikes, not before.
- Prediction markets: benchmark only (plan decision).
- Telegram channel volume (Gemini): live only. Its claim that it "preceded all 2024–2026 episodes" is ?.
- Polls, coalition stability, succession: low prior.

## Dropped or parked

- **Google Trends backfill via `pytrends`** (Gemini, ranked #15): ✗. Scraping is against Google's terms, and the official API covers about 5 years. Wikipedia pageviews (already in the model, CC0) cover the same attention signal.
- **Any feature built on ACLED** until licensed (EULA of 8 Jul 2025 restricts AI/ML use).
- **Defence ETF (ITA) relative strength**, **symbolic calendar**, **UNSC sessions**, **Houthi attacks**, **US arms notifications**: weak or speculative in both runs. Parked.
- **Gemini's 2026 post-ceasefire claims** that PortWatch drops and Telegram spikes flagged exchange weeks: ✗ unsupported. The verified pattern is talks collapsing, coercion at sea, Lebanon escalation, and IAEA board decisions (see claude-report.md §C).

## Method points both runs agree on

1. About 10 independent episodes before 2026: use strong L2 regularisation, composite scores (posture, nuclear, market stress), and event-level walk-forward evaluation.
2. Regime matters: add a post-Apr-2024 term or interact the triggers with the existing regime flag.
3. As-of discipline:
   - IAEA data by leak or publication date.
   - GDELT by `DATEADDED` (Gemini's point; check that the 1.0 daily files match).
   - Event codings from contemporaneous reports, not Wikipedia hindsight.
4. Sources that start after 2023 (Polymarket, PortWatch, Telegram): don't fill them with zeros before they start. Use a separate live-era model or keep them as benchmarks only.
