# Monthly research

Once a month a researcher (Claude, Gemini, or both) scores the indicators in `config/indicators.yaml` with cited
evidence. Files live in `research/YYYY-MM/`:

- `report.<who>.md`: the readable report.
- `indicators.<who>.json`: the scores, checked against `config/research_schema.json`.

The worker fetches `research/latest.json` from GitHub once a day and loads new files. Nothing reaches the
dashboard until it is merged to `main`. How an indicator earns a place in the model: `protocol.md`.

## By hand (Gemini Deep Research, or Claude on claude.ai)

```bash
uv run python -m osint research-prompt --month 2027-01 > prompt.txt   # paste this into the research tool
# save its two outputs as research/2027-01/report.gemini.md and research/2027-01/indicators.gemini.json
uv run python -m osint research-ingest research/2027-01 --check       # fix anything it reports
uv run python -m osint research-ingest research/2027-01               # loads locally, rewrites latest.json
git add research/2027-01 research/latest.json && git commit -m "Research 2027-01 (gemini)" && git push
```

If the tool returns the JSON inside its report, copy only the fenced JSON block into the `.json` file.

## Automatic (Claude Code cloud scheduled task)

Create it once with `/schedule` in Claude Code (cron `0 6 1 * *`, the 1st of each month), on this repository, with
this prompt:

> In this repository, run the monthly war-risk research for the current month (YYYY-MM).
> 1. `uv sync`, then `uv run python -m osint research-prompt --month YYYY-MM > /tmp/prompt.md` and read it fully.
> 2. Do the research it describes with web search: as many searches as needed, primary sources first, every claim
>    with a URL you actually read. Write `research/YYYY-MM/report.claude.md` and `research/YYYY-MM/indicators.claude.json`.
> 3. Run `uv run python -m osint research-ingest research/YYYY-MM --check` and fix every error it reports until it
>    prints `valid`. Never weaken the checks or edit `config/`.
> 4. Run `uv run python -m osint research-ingest research/YYYY-MM` (rewrites `research/latest.json`; the local
>    database it creates is git-ignored).
> 5. On a branch `research/YYYY-MM-claude`, commit only `research/YYYY-MM/` and `research/latest.json` and open a pull
>    request titled "Research YYYY-MM (claude)". Do not merge it.

You review and merge the pull request; the worker picks it up within a day.
