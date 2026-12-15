# Experiment log

Every feature test, kept or not, so the number of tries is visible (see `protocol.md`). Appended by
`python -m osint experiment`. Skill = 1 - Brier / Brier(base rate); delta = new minus current model.

| Date | Change | Hypothesis (written before running) | Skill delta per window and horizon | Verdict |
|---|---|---|---|---|
| 2026-12-15 | +log_deesc7 +log_deesc_since | ceasefire reports lower risk (sign -); re-check of the 2026-12-14 manual test | confirm 7d +0.000; confirm 30d +0.019; confirm 90d -0.071 | drop |
| 2026-12-15 | +killed14 | senior_figure_killed_14d (Tier 1 #1): a senior IRGC general or top proxy leader killed by the other state, made public in t-14..t-1, raises risk (sign + both dyads); config/senior_killings.csv, 18 cited rows | screen 7d -0.099; screen 30d -0.021; screen 90d -0.004 | drop |
| 2026-12-15 | +killed_decay10 | senior_figure_killed_14d second form (pre-registered in indicators.yaml): exp(-days/10) since the last killing made public; sign + both dyads | screen 7d -0.109; screen 30d -0.038; screen 90d +0.038 | drop |
| 2026-12-15 | +vow_open | retaliation_vow_open (Tier 1 #2): an explicit Iranian vow naming a specific act of the other state, open until Iran strikes it or 90 days pass, raises risk (sign + both dyads); config/retaliation_vows.csv, 11 cited rows through 2025 (2026 not coded yet) | screen 7d -0.131; screen 30d -0.711; screen 90d -0.237 | drop |
| 2026-12-15 | +killed14 | re-run of killed14 under the leave-one-year-out screen (protocol change 72d909e); sign + both dyads, as before | screen 7d -0.012; screen 30d +0.009; screen 90d -0.005 | drop |
| 2026-12-15 | +vow_open | re-run of vow_open under the leave-one-year-out screen (protocol change 72d909e); sign + both dyads, as before | screen 7d +0.005; screen 30d +0.004; screen 90d +0.008 | drop |
| 2026-12-15 | +departure14 | us_ordered_departure_14d (Tier 1 #3): a US ordered or authorized departure from a post in Iraq, Israel, Jordan, Lebanon or the Gulf announced in t-14..t-1 raises risk (sign + both dyads); config/us_departures.csv, 12 cited rows (8 in 2015-2025); DoD-family flag not tested separately (1 event) | screen 7d -0.032; screen 30d -0.009; screen 90d -0.008 | drop |
| 2026-12-15 | +iaea_res30 | iaea_resolution_against_iran (Tier 1 #4): ordinal of the latest IAEA Board resolution against Iran in t-30..t-1 (1 censure, 2 non-compliance, 3 UNSC referral) raises risk (sign + both dyads); config/iaea_resolutions.csv, 9 cited rows (7 in 2015-2025) | screen 7d -0.034; screen 30d -0.022; screen 90d -0.026 | drop |
| 2026-12-15 | +iaea_board_week +iaea_res30 | iaea_board_week (Tier 1 #5) with iaea_res30: board week = regular IAEA Board meeting starts in t..t+6 (56 cited dates, specials excluded) | screen 7d -0.025; screen 30d -0.022; screen 90d -0.027 | drop |
| 2026-12-15 | +iaea_board_week | iaea_board_week (Tier 1 #5) alone | screen 7d +0.006; screen 30d +0.000; screen 90d -0.001 | drop |
| 2026-12-15 | +deadline_active | us_deadline_days_left (Tier 1 #6) as deadline_active: 3 cited public US deadlines 2018-2025, open from day after public until resolved or expiry+30 | screen 7d +0.019; screen 30d +0.033; screen 90d +0.032 | keep |
| 2026-12-15 | +deadline_due14 | us_deadline_days_left (Tier 1 #6) as deadline_due14: 3 cited public US deadlines 2018-2025, open from day after public until resolved or expiry+30 | screen 7d -0.017; screen 30d +0.130; screen 90d +0.061 | drop |
| 2026-12-15 | +deadline_active | us_deadline_days_left (Tier 1 #6) confirm: deadline_active, 7 cited deadlines 2018-2026 (4 in 2026 coded before this run) | confirm 7d -0.015; confirm 30d -0.015; confirm 90d +0.057; confirm_ex2026 7d +0.112; confirm_ex2026 30d +0.010; confirm_ex2026 90d +0.137 | drop |
| 2026-12-15 | +expiry_near | agreement_expiry_days_left (Tier 1 #7) as expiry_near: fixed-term agreement covering the dyad expires within +-14 days (JPOA 2015, 2231 termination and snapback 2025; 2026 rows coded too) | screen 7d +0.000; screen 30d +0.000; screen 90d -0.004 | drop |
| 2026-12-15 | +talks_break14 | talks_breakdown_14d (Tier 1 #8): 9 cited breakdowns 2018-2025 (cancelled round, withdrawal, formal rejection, deal declared over), flag for t-14..t-1 | screen 7d -0.011; screen 30d -0.005; screen 90d -0.001 | drop |
| 2026-12-15 | +z_r15 | gdelt_cameo_15_force_posture (Tier 1 #9): z_r15 = 7-day count of CAMEO root 15 between the dyad's actors, both directions, z vs prior 90 days (backfilled 2015-2026; 3 seen days unrefetchable read 0) | screen 7d +0.000; screen 30d -0.001; screen 90d -0.003 | drop |
