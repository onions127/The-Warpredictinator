"""The one AI step: providers behind forecast(); output validated, baseline on any failure."""
import json
import logging
import os
import time
from datetime import date, timedelta

import httpx
import jsonschema

from . import db, digest

log = logging.getLogger(__name__)

SYSTEM = """You are a cautious geopolitical forecaster. You get a JSON digest of pre-computed OSINT \
aggregates for one dyad. Estimate the probability of at least one DIRECT state-on-state strike day \
(one state's military openly striking the other's territory or, for the US, its forces abroad) within \
7, 30 and 90 days of as_of. Start from the statistical baseline and move away from it only for reasons \
visible in the digest. z-scores compare the last 7 days with the prior 90. ceasefire_events counts GDELT ceasefire/truce/retreat reports between the two; the baseline ignores them and tends to over-call right after a war while a ceasefire holds. monthly (if present) holds the latest monthly deep-research scores, 0-4 as [score, change vs last month], and dated events in the next 30 days; the baseline ignores it, it is slow-moving structural context, and higher scores mean more risk except talks_status and outside_restraint. Probabilities must satisfy \
p7 <= p30 <= p90. Reply with JSON only:
{"dyad": str, "p7": num, "p30": num, "p90": num,
 "window": {"start": "YYYY-MM-DD", "end": "YYYY-MM-DD"},
 "confidence": "low"|"medium"|"high",
 "drivers": [{"field": "<dotted digest key, e.g. gdelt_daily.z_q4>", "direction": "up"|"down", "note": str}],
 "would_change": [str]}
window = the most likely period for the next strike day, within 90 days of as_of. 1-4 drivers, 1-3 would_change items, notes under 20 words."""

SCHEMA = {
    "type": "object",
    "required": ["dyad", "p7", "p30", "p90", "window", "confidence", "drivers", "would_change"],
    "properties": {
        "dyad": {"type": "string"},
        "p7": {"type": "number", "minimum": 0, "maximum": 1},
        "p30": {"type": "number", "minimum": 0, "maximum": 1},
        "p90": {"type": "number", "minimum": 0, "maximum": 1},
        "window": {"type": "object", "required": ["start", "end"],
                   "properties": {"start": {"type": "string", "format": "date"}, "end": {"type": "string", "format": "date"}}},
        "confidence": {"enum": ["low", "medium", "high"]},
        "drivers": {"type": "array", "minItems": 1, "maxItems": 6, "items": {
            "type": "object", "required": ["field", "direction", "note"],
            "properties": {"field": {"type": "string"}, "direction": {"enum": ["up", "down"]}, "note": {"type": "string"}}}},
        "would_change": {"type": "array", "minItems": 1, "maxItems": 5, "items": {"type": "string"}},
    },
}


def validate(out, dig):
    """Raise ValueError if the model output breaks the contract."""
    try:
        jsonschema.validate(out, SCHEMA)
    except jsonschema.ValidationError as e:
        raise ValueError(f"schema: {e.message}") from None
    if out["dyad"] != dig["dyad"]:
        raise ValueError("wrong dyad")
    if not out["p7"] <= out["p30"] <= out["p90"]:
        raise ValueError("probabilities not non-decreasing")
    try:
        a, b, t = (date.fromisoformat(x) for x in (out["window"]["start"], out["window"]["end"], dig["as_of"]))
    except ValueError:
        raise ValueError("window dates not ISO") from None
    if not t < a <= b <= t + timedelta(days=90):
        raise ValueError("window outside (as_of, as_of+90]")
    known = digest.fields(dig)
    bad = [d["field"] for d in out["drivers"] if d["field"] not in known]
    if bad:
        raise ValueError(f"drivers reference unknown fields: {bad}")
    return out


def _gemini(cfg, user):
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY not set")
    model = cfg["llm"]["gemini_model"]
    r = httpx.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key": key},  # header, never in the URL (keeps the key out of logs)
        timeout=cfg["llm"]["timeout_s"],
        json={"systemInstruction": {"parts": [{"text": SYSTEM}]},
              "contents": [{"role": "user", "parts": [{"text": user}]}],
              "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2,
                                   "maxOutputTokens": cfg["llm"]["max_output_tokens"]}})
    if r.status_code >= 400:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
    j = r.json()
    u = j.get("usageMetadata", {})
    return j["candidates"][0]["content"]["parts"][0]["text"], model, u.get("promptTokenCount"), u.get("candidatesTokenCount")


def _ollama(cfg, user):
    base = os.environ.get("OLLAMA_BASE_URL")
    if not base:
        raise RuntimeError("OLLAMA_BASE_URL not set")
    model = cfg["llm"]["ollama_model"]
    r = httpx.post(f"{base.rstrip('/')}/api/chat", timeout=cfg["llm"]["timeout_s"], json={
        "model": model, "stream": False, "format": "json",
        "options": {"temperature": 0.2, "num_predict": cfg["llm"]["max_output_tokens"]},
        "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]})
    if r.status_code >= 400:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
    j = r.json()
    return j["message"]["content"], model, j.get("prompt_eval_count"), j.get("eval_count")


PROVIDERS = {"gemini": _gemini, "ollama": _ollama}


def forecast(con, cfg, dig, order=None):
    """Try providers in order. Returns (result dict | None, provider, model, tin, tout, ms, status)."""
    user = json.dumps(dig, separators=(",", ":"), ensure_ascii=False)
    budget = cfg["llm"]["max_input_tokens"]
    if digest.tokens(SYSTEM) + digest.tokens(user) > budget:
        raise ValueError("digest over token cap; call digest.trim first")
    errors = []
    for name in order or cfg["llm"]["provider_order"]:
        if name == "none":
            break
        t0 = time.monotonic()
        model = tin = tout = None
        try:
            text, model, tin, tout = PROVIDERS[name](cfg, user)
            out = validate(json.loads(text), dig)
            status, err = "ok", None
        except Exception as e:
            out, status, err = None, "error", f"{type(e).__name__}: {e}"[:300]
        ms = int((time.monotonic() - t0) * 1000)
        with con:
            con.execute("INSERT INTO llm_calls(ts,dyad,provider,model,tokens_in,tokens_out,latency_ms,ok,error) "
                        "VALUES(?,?,?,?,?,?,?,?,?)", (db.now(), dig["dyad"], name, model, tin, tout, ms, int(out is not None), err))
        log.info("llm %s %s: %s in=%s out=%s %dms %s", name, dig["dyad"], status, tin, tout, ms, err or "")
        if out:
            return out, name, model, tin, tout, ms, "ok"
        errors.append(f"{name}: {err}")
    return None, "baseline", None, None, None, None, ("fallback: " + " | ".join(errors)) if errors else "baseline-only"
