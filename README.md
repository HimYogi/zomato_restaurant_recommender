# Bangalore Bites

AI-assisted restaurant recommender for **Bangalore**. A Streamlit app filters the Hugging Face [Zomato restaurant dataset](https://huggingface.co/datasets/ManikaSaini/zomato-restaurant-recommendation), then uses a Groq (OpenAI-compatible) LLM to rank and explain a shortlist that matches the user’s preferences.

---

## Tech stack

| Layer | Choice |
|-------|--------|
| UI | Streamlit |
| Language | Python 3.11+ |
| Data | Hugging Face `datasets` + pandas |
| Validation | Pydantic v2 |
| LLM | Groq via OpenAI Python client (`LLM_BASE_URL` → `https://api.groq.com/openai/v1`) |
| Default model | `openai/gpt-oss-20b` (overridable) |
| Config | `python-dotenv` / Streamlit secrets |
| Tests | pytest |

Core packages: `streamlit`, `pandas`, `datasets`, `openai`, `pydantic`, `python-dotenv`, `pytest`.

---

## System prompt

Defined in `src/llm/prompts.py` as `SYSTEM_PROMPT` and sent as the chat `system` message on every recommendation call:

```text
You are a restaurant recommendation assistant for Bangalore.
Rank and explain restaurants ONLY from the provided candidate list.
Use each restaurant's exact name string — do not invent, rename, or add venues.
Return valid JSON only with this schema:
{
  "summary": "string",
  "recommendations": [
    {"rank": 1, "name": "Exact candidate name", "reason": "Why this fits the preferences"}
  ]
}
Do not include markdown fences or any text outside the JSON object.
```

The **user** message then supplies structured JSON: preferences, `result_limit`, and the trimmed candidate list (name, location, cuisines, rating, cost, etc. — never full reviews).

If the first reply fails schema/JSON parse, a second user turn is appended (`STRICT_RETRY_NOTE`) asking for JSON-only with exact candidate names.

---

## Response schema

The model must return a single JSON object. It is validated with Pydantic as `LLMRecommendationPayload`:

```json
{
  "summary": "string",
  "recommendations": [
    {
      "rank": 1,
      "name": "Exact candidate name",
      "reason": "Why this fits the preferences"
    }
  ]
}
```

| Field | Type | Role |
|-------|------|------|
| `summary` | string | Short overall explanation |
| `recommendations` | array | Ranked picks |
| `recommendations[].rank` | int | Display order (lower = better) |
| `recommendations[].name` | string | Must match a candidate **exactly** |
| `recommendations[].reason` | string | Preference-tied explanation |

After parse, `align_recommendations` keeps only names that exist in the candidate set, dedupes, and truncates to `result_limit` before the UI shows cards.

---

## Prompt versions — what changed and why

| Version | What changed | Why |
|---------|--------------|-----|
| **v1** (initial) | System prompt locked to Bangalore + candidate-only ranking; JSON schema in-prompt; user payload with a single `location`; candidate fields projected without heavy columns; strict JSON retry note on parse failure | Ground the model, cut hallucination, keep tokens small, recover from messy LLM output |
| **v2** (current) | User preference field `location` → `locations` (list) | UI moved to multi-select (up to 5 Bangalore areas); the prompt had to mirror the new preference shape |

The **system** prompt text itself did not need a rewrite for v2 — only the structured user payload changed. Guardrails (Bangalore scope, exact names, JSON-only) stayed the same.

---

## How the scope limit is enforced

“Scope” here means: **Bangalore only**, **short LLM context**, and **no invented restaurants**.

1. **Geography (product scope)**  
   Dataset and UI are Bangalore-only. Location choices come from cleaned dataset localities; copy and the system prompt both state Bangalore.

2. **Deterministic filter before the LLM**  
   `filter_restaurants` keeps rows matching selected localities, cuisine substring, min rating, and budget band. Zero matches → `no_matches` and **no LLM call**.

3. **Candidate cap (context scope)**  
   `to_candidates(..., candidate_limit)` sorts by rating then votes and takes at most **20** rows (`CANDIDATE_LIMIT`, default 20). Heavy columns (`reviews_list`, `menu_item`, …) are never put in the prompt.

4. **Result cap**  
   The user message asks for **up to `result_limit`** recommendations (UI default 5, max 10). `align_recommendations` truncates to that limit after ranking.

5. **Prompt + post-checks (hallucination scope)**  
   System prompt: rank **only** from the provided list, exact names, JSON only.  
   Code: drop unknown names, drop duplicates, one JSON retry, then fall back to filtered candidates without AI ranking if alignment yields nothing.

---

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Set at least one of `LLM_API_KEY`, `GROQ_API_KEY`, or `OPENAI_API_KEY` in `.env` (value = your Groq key). Defaults:

- `LLM_MODEL=openai/gpt-oss-20b`
- `LLM_BASE_URL=https://api.groq.com/openai/v1`

## Run

```bash
streamlit run app.py
```

Open the URL Streamlit prints (usually http://localhost:8501). First launch downloads the HF dataset (~50k rows); later runs use cache.

## Tests

```bash
pytest tests/ -v
```

## Project layout

- `app.py` — Streamlit UI
- `src/ui/` — theme CSS and components
- `src/data/` — load, clean, filter
- `src/llm/` — prompts, client, JSON parse/align
- `src/services/recommend.py` — filter → LLM → align orchestrator
- `docs/` — architecture, eval, edge cases, deployment plan
