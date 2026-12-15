# Merged indicator shortlist (Claude + Gemini)

Inputs: [claude-report.md](claude-report.md) / [claude-report.json](claude-report.json) (55 indicators) and [gemini.md](gemini.md) / [gemini.json](gemini.json) (48 indicators). Merged on 2026-12-15, then re-checked the same day (see **Second pass** at the end). This file is the input for `config/indicators.yaml` and the backtest protocol (M2).

Rules used:
- An indicator is **Agreed** when both runs propose it. Ids below use the Claude id; the Gemini id is in brackets.
- An evidence claim counts only if it has a working source URL for the specific claim. Gemini cites mostly homepages, so its claims are marked ✗ (contradicted) or ? (not checked) unless the Claude run confirmed them.
- **Backfill 2015** means free data, known at the time, back to 2015.

## Tier 1: backtest first (hard, backfillable, agreed or strongly evidenced)

| # | Indicator | Agreed? | Backfill 2015 | Lead | Evidence status |
|---|---|---|---|---|---|
| 1 | `senior_figure_killed_14d` [`senior_irgc_proxy_commander_killing`] | Both | yes (hand-coded) | 4–14 d | Confirmed: 2018, 2020, Apr 2024, Oct 2024. False alarm: Aug 2024. Use Gemini's `exp(-d/10)` decay as a second form. |
| 2 | `retaliation_vow_open` [soft `khamenei_irgc_operational_vow`] | Both | yes as an event; no as a daily soft score | 1–10 wk | Confirmed for 2018, Apr 2024, Aug 2024. Khamenei's 10 Apr 2024 Eid vow ("will be punished"): ✓, 3 days before True Promise I. |
| 3 | `us_ordered_departure_14d` [`embassy_drawdowns_evacuations`] | Both | yes | 1 d–5 wk | Confirmed: May 2019, Jun 2025. Feb 2026 is Wikipedia only. Gemini's "preceded Jan 2020": ✗ (none found). |
| 4 | `iaea_resolution_against_iran` + `iaea_board_week` [`iaea_bog_censure_resolutions`] | Both (board-week calendar is Claude's) | yes | 0–4 wk | Confirmed: Jun 2025, Jun 2026, Sep 2026. False alarms: Jun and Nov 2024. |
| 5 | `us_deadline_days_left` + `agreement_expiry_days_left` [soft `us_presidential_ultimatum_deadline`, `ceasefire_expiry_violation_status`] | Both (as a hard day count it is Claude's) | yes | 0–14 d after expiry | Confirmed: Mar 2025 letter, 20 Feb 2026 deadline, 17 Aug 2026 MoU expiry → 30 Aug. |
| 6 | `talks_breakdown_14d` [soft `us_iran_mediation_talks_status`] | Both | yes | 0–14 d | Confirmed for 2026 (Apr 11, Jun 1, Jul 8, Nov 3). |
| 7 | `gdelt_cameo_15_force_posture` | Both | yes | 1–4 wk | Untested; costs almost nothing to add. |
| 8 | `israel_lebanon_escalation` [`hezbollah_cross_border_intensity`] | Both | yes, if from GDELT (Gemini used ACLED: licence problem, and no data before 2016) | 1 d–3 wk | Confirmed: Oct 2024, Jun 2026 (Ramat David). |
| 9 | `rial_free_market_return` [`iran_rial_free_market_rate`] | Both | yes (bonbast archive from 2012) | coincident–4 wk | Gemini's "Feb 2026 new lows": ✓ (records on 27 Jan, ~1.6m in early Feb, 1.75m on 28 Feb). But new records also came in Apr, Aug and Nov 2026, so use returns or z-scores, not "record low". Lead not shown yet. |
| 10 | `gpr_daily_index` | Claude only | yes | 1–4 wk | Established academic series; free. |
| 11 | `gdelt_cameo_17_coerce` | Claude only | yes | 1–14 d | Confirmed: 2026 seizure and blockade triggers (Apr 19, Sep 8–9). |

## Tier 2: backtest next (hard, weaker or partial history)

| Indicator | Source | Note |
|---|---|---|
| `us_carriers_centcom` (+ Gemini `us_naval_warships_red_sea_gulf`, the destroyer count) | Both | USNI archive confirmed only from Nov 2017; Gemini's "since 2015": ✗ unverified. Many false alarms. |
| `oil_implied_vol_ovx` [`oil_ovx_implied_volatility`] | Both | **Moved down from Tier 1.** Event study: high in the last days before 4 of 9 onsets but not a week earlier; 149 false-alarm days against 20 hit days. Use the 250-day percentile for the 7-day horizon only. Data from the CBOE CSV, not FRED. |
| `public_imminence_warning` | Claude only (missing from the first merge) | Hours to 5 days: 10–12 Apr 2024, 1 Oct 2024, 11–12 Jun 2025. A 7-day feature; hand-coded. |
| `us_israel_leader_meeting` [`us_israel_high_level_visits`] | Both | 10–11 Feb 2026 Netanyahu at the White House, 2.5 weeks before the war. Many visits without strikes; test as a 30-day trigger. |
| `carrier_or_bomber_surge_event` [`us_bomber_deployments_diego_garcia`] | Both | B-2s in Mar 2025 preceded the war by about 10 weeks (a 90-day signal). Gemini's "surge before Feb 2026": ? (no B-2 reporting found for Feb 2026). |
| `air_defense_deployment_event` [`us_thaad_patriot_deployments`] | Both | THAAD to Israel announced 13 Oct 2024, 13 days before Israel's 26 Oct strike: ✓. Mostly reactive (it protects against the expected retaliation). |
| `military_air_activity_adsb` [`adsb_tanker_airlift_surge`] | Both | Gemini's "tankers surged before 13 Jun 2025": ✗. About 30 tankers left the US on the night of 15–16 Jun, after Israel's strike but 6 days before the US strike on 22 Jun. Useful for IRN–USA only; no free history (OpenSky by application). |
| `iaea_heu_stockpile` [`iaea_60_90_uranium_stockpile`] + Gemini `nuclear_breakout_time_days` | Both | Index by leak or publication date (both runs agree). Unknown after Jun 2025. |
| `shekel_ta35_stress` [`israeli_shekel_ta35_divergence`] | Both | Claude rates it speculative, Gemini moderate; test it. |
| `israel_5y_cds` | Gemini only | Likely paid data; check for a free source first. |
| `proxy_attacks_on_us_forces` [`acled_proxy_attacks_us_forces`] | Both | Build from GDELT, not ACLED (EULA restricts ML use). Tower 22 shows proxy volume did not lead to a direct strike. |
| `fordow_natanz_activity_alerts` | Gemini only | Hand-coded events; evidence ?. |
| `us_election_proximity` [`us_election_proximity_war_powers`] | Both | Agreed sign for IRN–USA is −; Gemini also gives − for IRN–ISR, but Israel struck on 26 Oct 2024, 10 days before the election (the election shaped targets, not timing). Use IRN–USA only. |
| `idf_reserve_callups_homefront` + `idf_homefront_guidance_change` | Both | Days before or coincident (Golan shelters opened 8 May 2018). Hand-coded; 7-day horizon. |
| `us_munitions_interceptor_resupply` [`us_arms_transfer_israel`] | Both | Gemini moderate, Claude speculative. Lead of weeks to months and many routine notices; test last. |
| `gdelt_gkg_military_iran_share` [`gdelt_gkg_wmd_conflict_tone`] | Both | Heavy backfill; use BigQuery. |
| `inspector_access_restriction`, `nuclear_deadline_days_left` [`jcpoa_snapback_deadline_proximity`] | Both | Weak; snapback 2025 was a false alarm. |

## Live-only / soft (score monthly, validate live; never backfill)

- Leader-rhetoric scores. Gemini's split is better: Iran (`khamenei_irgc_operational_vow`), US president, and Israeli PM/DM, each with a 0–3 rubric.
- Talks status and ceasefire integrity (Gemini rubrics). They sit alongside the hard event versions in Tier 1.
- Airspace/NOTAM, airline suspensions, Home Front Command guidance. These are nowcast signals for the intraday digest.
- Airline suspensions: not only a nowcast. Lufthansa halted Tehran flights from 6 Apr 2024, a week before 13 Apr ✓, but airlines also halted in Aug 2024 (false alarm). No structured archive.
- Hormuz transits (PortWatch from 2019) and war-risk premium. Both runs agree they move with strikes, not before.
- Prediction markets: benchmark only (plan decision).
- Telegram channel volume (Gemini): live only. Its claim that it "preceded all 2024–2026 episodes" is ?.
- Polls, coalition stability, succession: low prior.

## Dropped or parked

- **Brent–WTI spread** (Gemini, ranked #14): ✗. In the event study the 10-day change had no consistent sign before the 9 onsets (percentiles from 6 to 97), and in 2026 the spread was lower before strikes (AUC 0.18–0.27). The blockade changed what the spread measures.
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

## Second pass (2026-12-15): Gemini's claims and market indicators re-checked

**Gemini claims checked against sources**

| Claim | Verdict | Source |
|---|---|---|
| Khamenei vowed punishment on 10 Apr 2024 | ✓ | [Al Jazeera](https://www.aljazeera.com/news/2024/4/10/irans-khamenei-blasts-israel-west-for-bloody-gaza-war-in-eid-speech) · [AA](https://aa.com.tr/en/middle-east/israel-will-be-punished-khamenei-warns-in-eid-sermon/3187856) |
| Lufthansa suspended Tehran flights about 10 Apr 2024 | ✓ (from 6 Apr; extended on 11 Apr) | [Bloomberg](https://www.bloomberg.com/news/articles/2024-04-11/lufthansa-suspends-services-to-iran-amid-rising-tensions) · [VOA](https://www.voanews.com/amp/lufthansa-extends-tehran-flights-suspension-until-april-18/7567616.html) |
| THAAD to Israel announced 13 Oct 2024 | ✓ | [NPR](https://www.npr.org/2024/10/13/g-s1-28084/us-israel-thaad) |
| USAF tankers surged before 13 Jun 2025 | ✗ (left the US on 15–16 Jun) | [The Aviationist](https://theaviationist.com/2025/06/16/sudden-deployment-dozens-usaf-tankers/) · [Air & Space Forces](https://www.airandspaceforces.com/usaf-tankers-deploy-europe-as-us-weighs-options-israel-iran-war/) |
| Rial hit new lows in Feb 2026 | ✓ (the first merge had this wrong) | [Al Jazeera, 27 Jan](https://www.aljazeera.com/amp/news/2026/1/27/irans-currency-drops-to-record-low-against-dollar-as-tensions) · [bne IntelliNews](https://www.intellinews.com/iran-s-rial-hits-record-low-of-irr1-749-500-against-dollar-as-israeli-strikes-send-currency-into-freefall-428654/) |
| B-2 surge before Feb 2026 | ? (none found; the B-2 reporting is all Mar–Jun 2025) | — |

**Market event study** ([market_event_study.py](market_event_study.py); CBOE OVX and EIA Brent/WTI, values known at t−1, 2015-06 to 2026-12-14). Onsets are direct strikes with no direct strike in the previous 30 days: 2018-05-10, 2019-06-20, 2020-01-08, 2024-04-13, 2024-10-01, 2025-06-13, 2026-02-28, 2026-08-30, 2026-11-02.

| Feature | Before onsets | AUC 7 d (2015–23 / 2024–25 / 2026) | Verdict |
|---|---|---|---|
| OVX, 250-day percentile | ≥84th at t−1 before 4 of 9 onsets (2019, Oct 2024, Jun 2025, Feb 2026); a week earlier only 2019 and Feb 2026 | 0.58 / 0.66 / 0.52 | Short-lead or coincident, not Gemini's "strong, 2–14 days". Tier 2, 7-day horizon. |
| OVX, 10-day change | Top-5% alarms: 20 hit days, 149 false-alarm days (63 in 2020, COVID) | 0.54 / 0.56 / 0.39 | Noise. Do not use. |
| Brent–WTI 10-day change | Percentiles 6–97; no consistent sign | 0.18 / 0.62 / 0.37 | Dropped. |

Caveats: only 21 pre-2024 positive days at 7 days, so the 2015–23 AUCs are very noisy. 2026 days overlap heavily, so its AUCs are not independent.

**What changed in the ranking:** OVX left Tier 1; Brent–WTI was dropped; the retaliation vow got a confirmed Apr 2024 date; the rial note was corrected; `public_imminence_warning`, leader meetings, tanker surges, IDF reserve and Home Front signals, and arms resupply were added to Tier 2 (the first merge had left them out). The top of the list (killings and vows, ordered departures, IAEA, deadlines, talks breakdown) is unchanged: Gemini's research agrees with it and adds no evidence against it.
