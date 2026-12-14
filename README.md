# The Warpredictinator

A self-hosted dashboard that estimates the chance of a **direct state-on-state strike** within 7, 30 and 90 days for
Iran–Israel and Iran–US, from open data. Every forecast is logged and scored against what happened.

Not a prediction service and not advice. The model is a small, honest baseline: read `/methodology` in the app,
`PUBLIC.md` for what still has to pass before it goes public, and `SECURITY.md` for the audit.

## How it works

- **Collectors** (`osint/sources.py`, `osint/gdelt.py`): GDELT event counts, Wikipedia pageviews, Brent oil,
  travel advisories, flight counts, RSS headline counts. Each runs and fails on its own.
- **Model** (`osint/model.py`): L2 logistic regression on as-of-yesterday features, refit monthly, checked with a
  walk-forward backtest from 2024 against the base rate.
- **AI step** (`osint/llm.py`, optional): one call on a compact numeric digest (under 2000 tokens), schema-checked,
  falling back to the baseline. Works with Gemini or a local Ollama, or with no LLM at all.
- **Dashboard** (`osint/web.py`): server-rendered pages, one per pair; a read-only public profile behind `OSINT_PUBLIC=1`.

Adding a pair is a config change in `config/dyads.yaml`.

## Run it

```bash
uv sync
uv run pytest -q                     # offline
uv run python -m osint backfill      # large download, see DEPLOY.md
uv run python -m osint forecast
uv run python -m osint serve --port 8000
```

Docker: `docker compose up -d` (see `DEPLOY.md`). Keys go in `.env` (`GEMINI_API_KEY`, `OLLAMA_BASE_URL`); see `.env.example`.
