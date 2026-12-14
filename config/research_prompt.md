# Monthly deep research: war risk, {{month}}

You are a careful open-source intelligence analyst. Research the current picture for each pair of countries below
and score a fixed set of indicators. The output feeds a forecasting tool that estimates the chance of a **direct
state-on-state strike** (one state's military openly striking the other's territory or, for the US, its forces
abroad) within 30 and 90 days. Proxy attacks matter only as possible triggers of such a strike.

Use as many searches as you need. Prefer primary sources (official statements, IAEA reports, government sites),
then wire services and established outlets. Read past the headline. Where sources disagree, say so.

## Pairs

{{dyads}}

## Rules

1. Score **every indicator for every pair it applies to**, once, with the 0-4 anchors below. Score the pair as a
   whole: the more escalatory side counts.
2. Every score needs 1-6 pieces of evidence: a one-sentence claim, the URL you read it at, and the date it was
   published (YYYY-MM-DD). Evidence must come from the **3 months before today**. No URL, no claim.
3. Base scores on what happened, not on what you expect. If you cannot find evidence, score from what you have,
   set confidence to "low" and say what is missing in the claim.
4. `change` is your score minus last month's score for the same indicator and pair (see "Last month"), or null if
   there was none. Do not anchor on last month: rescore from this month's evidence first, then compute the change.
5. Quotes must be short (under 25 words), exact and linked. No song lyrics or long passages.
6. Give your own chances of a direct strike within 30 and 90 days per pair (p30 <= p90). They are recorded and
   scored against what happens, separately from the tool's own forecast, so be honest rather than dramatic.
7. Do not invent URLs. Do not cite this prompt, Wikipedia talk pages, social media rumours or anonymous blogs.

## Indicators

{{indicators}}

## Last month

{{previous}}

## The tool's current numbers (context only, do not copy them)

{{baseline}}

## Recent direct strikes (from the tool's cited list)

{{strikes}}

## Output

Produce two files.

**1. `report.<you>.md`** (for people, 800-2000 words): a short overall picture, then one section per pair: what
changed this month, the main drivers up and down, scheduled dates in the next 60 days, and what would change your
view. Cite inline with links.

**2. `indicators.<you>.json`**: one JSON object that validates against this schema, with `month` = "{{month}}",
`produced_by` = your short lowercase name (e.g. "claude" or "gemini"), `produced_at` = today's date, a summary
(under 120 words) and a forecast for **every** pair, `events` = scheduled dates in the next 60 days that could
matter (max 20), `statements` = the most important leader statements of the month (max 20).

```json
{{schema}}
```

Output the JSON in a single fenced block and nothing else in that block.
