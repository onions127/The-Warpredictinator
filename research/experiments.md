# Experiment log

Every feature test, kept or not, so the number of tries is visible (see `protocol.md`). Appended by
`python -m osint experiment`. Skill = 1 - Brier / Brier(base rate); delta = new minus current model.

| Date | Change | Hypothesis (written before running) | Skill delta per window and horizon | Verdict |
|---|---|---|---|---|
| 2026-12-15 | +log_deesc7 +log_deesc_since | ceasefire reports lower risk (sign -); re-check of the 2026-12-14 manual test | confirm 7d +0.000; confirm 30d +0.019; confirm 90d -0.071 | drop |
