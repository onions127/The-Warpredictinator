# How an indicator earns a place

Written before any test, so the rules can't be bent to fit results. Change it only in its own commit, with the
reason, and never in the same commit as a test result.

## Two kinds of indicator

- **Hard:** a number with daily or monthly history back to about 2015 (event counts, prices, deployments, IAEA
  dates). It can be backtested honestly.
- **Soft:** needs judgement (leaders' threats, public mood, restraint from allies). It is scored once a month by
  deep research using the fixed 0-4 anchors in `config/indicators.yaml`. It **cannot** be backtested: research
  done now about 2024 already knows what happened in 2024. It can only be tested going forward.

## Hard indicators: backtest, one at a time

1. Before running, write the hypothesis and the **expected sign** in the `--note` of the command.
2. Build the column in `osint/features.py` using only data published by the end of the day before (the as-of rule;
   `tests/test_model.py` enforces it for existing features and a new feature needs the same test).
3. Screen: `python -m osint experiment --add <col> --window screen --note "..."`. Leave-one-year-out over
   2015-2025: each year is predicted by a model trained on every other year, minus the 90 (or 7, 30) days before
   it, whose labels look into it. The command also prints the 30-day Brier per held-out year: a pass carried by one
   year is read as weak.
4. Only if it passes screening, confirm **once**: `--window confirm confirm_ex2026` (2024 onward, and 2024-2025 to
   check that the result is not only the 2026 war).
5. **Keep it only if** 30-day skill improves by at least **+0.01** in every window run, **no** horizon loses more than
   **0.01**, and the model's coefficient has the expected sign.
6. Every run is appended to `experiments.md`, kept or not. Twenty tries make one lucky pass likely; the log shows how
   many were made.

The command prints `keep` or `drop` from rule 5; the sign check is done by reading the fitted coefficient.

### Change log

- **2026-12-15, screen changed** from walk-forward 2019-2023 to leave-one-year-out 2015-2025. The old window held
  2 strike onsets (both IRN-USA, none IRN-ISR) and its models trained on 1 earlier strike, so a trigger feature could
  only be punished for false alarms, never rewarded for a hit; the current model itself scored below the base rate
  there. The new screen scores 6 onsets with up to 5 in each training set. It trains on later years to predict
  earlier ones, which is acceptable for picking features because the confirm windows and live scoring stay
  forward-only. Decided after two candidates (killings, vows) failed the old screen; their re-runs under the new one
  count as new tries in `experiments.md`. Rule 5 is unchanged.

## Soft indicators: watch them live

- Each month the research scores every indicator with evidence (`research/YYYY-MM/`). The scores go to the AI step
  and the dashboard as background only.
- **Hidden A/B:** every AI forecast that had monthly research also makes the same call without it
  (`forecast_shadow`). After about 3 months, compare the Brier scores of the two on closed windows.
- **Agreement:** months researched by both Claude and Gemini show how repeatable each score is. An indicator whose
  two scores often differ by 2 or more is too vague: fix its anchors or drop it.
- A soft indicator becomes a model input only after about **6 months** of live scores, and only if adding it
  improves the live score on the same rule as above. With few strikes in 6 months the test is weak; the dashboard and
  methodology page say so.

## Dropped outright

Anything without a measurable definition, or whose data we may not legally store or show (see `PUBLIC.md`). At most
it appears as a sentence in the monthly report.
