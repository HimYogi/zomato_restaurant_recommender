# Restaurant Recommendation System — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship a Bangalore-scoped Streamlit app that filters the Hugging Face Zomato dataset by user preferences and uses an OpenAI-compatible LLM to rank and explain top restaurants.

**Architecture:** Single Streamlit process: cached data load/clean → deterministic filters → trim ≤20 candidates → LLM JSON rank/explain → UI cards. Local first; public Streamlit Cloud later with owner-hosted API key.

**Tech Stack:** Python 3.11+, Streamlit, pandas, Hugging Face `datasets`, OpenAI Python SDK (compatible base URL), Pydantic v2, pytest, python-dotenv

**Spec:** [architecture.md](./architecture.md) · [problemStatement.md](./problemStatement.md)

## Global Constraints

- Geography v1: **Bangalore only**; UI must label Bangalore clearly
- Filter first, LLM second; never send the full ~52k rows to the model
- `CANDIDATE_LIMIT` default **20**; `RESULT_LIMIT` default **5**
- Budget bands (INR cost for two): Low ≤ **400**, Medium **401–800**, High **> 800**
- Default model: **`gpt-4o-mini`** via OpenAI-compatible API; key from env / Streamlit secrets
- Do **not** send full `reviews_list` / `menu_item` to the LLM
- Deduplicate cleaned rows by `name` + `address` (fallback `url`)
- Never commit API keys; no `unsafe_allow_html` on LLM output
- LLM may only recommend exact names from the candidate list

## Review Focus

Failure modes most likely to bite users; each is pinned by a test in the owning task:

1. **Unparseable `rate` / cost strings** (`"NEW"`, `"-"`, `"1,200"`) → cleaning yields nulls or numbers without crashing — Task 2
2. **Zero filter matches** → no LLM call; structured empty result — Task 3 / Task 5
3. **LLM invents a restaurant name** → drop or remap; only candidates surface — Task 4 / Task 5
4. **Malformed LLM JSON** → one retry then graceful fallback with candidates — Task 4 / Task 5
5. **Missing API key** → recommend blocked with setup message; no cryptic stack trace — Task 5 / Task 6

---

## File Structure (locked)

```text
.
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── docs/
│   ├── problemStatement.md
│   ├── architecture.md
│   └── implementation-plan.md
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── models/
│   │   └── schemas.py
│   ├── data/
│   │   ├── __init__.py
│   │   ├── load.py
│   │   ├── clean.py
│   │   └── filter.py
│   ├── llm/
│   │   ├── __init__.py
│   │   ├── client.py
│   │   ├── prompts.py
│   │   └── parse.py
│   └── services/
│       ├── __init__.py
│       └── recommend.py
└── tests/
    ├── conftest.py
    ├── test_clean.py
    ├── test_filter.py
    ├── test_parse.py
    └── test_recommend.py
```

Phase 7 may add `data/processed/restaurants.parquet` (gitignored or small sample) for faster Cloud cold start — optional artifact, not required for Phase 1–6.

---

## Phase 1 — Project scaffold & contracts

Foundation only: deps, config, DTOs. No dataset download yet.

### Task 1: Scaffold, config, schemas

**Files:**
- Create: `requirements.txt`, `.gitignore`, `.env.example`, `src/__init__.py`, `src/config.py`, `src/models/schemas.py`, `tests/conftest.py`
- Modify: none

**Interfaces:**
- Consumes: nothing
- Produces:
  - `Settings` from `src/config.py` via `get_settings() -> Settings` with fields: `llm_api_key: str | None`, `llm_model: str` (default `"gpt-4o-mini"`), `llm_base_url: str | None`, `candidate_limit: int` (20), `result_limit: int` (5), `budget_low_max: int` (400), `budget_medium_max: int` (800), `hf_dataset_id: str` (`"ManikaSaini/zomato-restaurant-recommendation"`)
  - Pydantic models in `src/models/schemas.py`:
    - `BudgetBand = Literal["low", "medium", "high"]`
    - `Preferences(location: str, budget: BudgetBand, cuisine: str, min_rating: float, notes: str = "", result_limit: int = 5)`
    - `Candidate(name: str, location: str, cuisines: str, rating: float | None, cost_for_two: float | None, rest_type: str | None, dish_liked: str | None, online_order: str | None, book_table: str | None, address: str | None = None, url: str | None = None)`
    - `RankedItem(rank: int, name: str, reason: str)`
    - `LLMRecommendationPayload(summary: str, recommendations: list[RankedItem])`
    - `RecommendStatus = Literal["ok", "no_matches", "llm_error", "missing_api_key"]`
    - `RecommendationResult(status: RecommendStatus, summary: str | None, items: list[dict], candidates: list[Candidate], message: str | None = None)` — `items` are UI-ready dicts merging candidate fields + `rank` + `reason`

- [ ] **Step 1: Add `requirements.txt`**

Pin at least: `streamlit`, `pandas`, `datasets`, `openai`, `pydantic`, `python-dotenv`, `pytest`

- [ ] **Step 2: Add `.gitignore`**

Ignore: `.env`, `.venv/`, `__pycache__/`, `.streamlit/secrets.toml`, `data/processed/`, `.pytest_cache/`, Hugging Face cache dirs if created under project

- [ ] **Step 3: Add `.env.example`**

Document: `OPENAI_API_KEY=` (or `LLM_API_KEY=`), `LLM_MODEL=gpt-4o-mini`, optional `LLM_BASE_URL=`

- [ ] **Step 4: Implement `get_settings()` and schemas with the Interfaces above**

Read env via dotenv; accept either `LLM_API_KEY` or `OPENAI_API_KEY` for the key.

- [ ] **Step 5: Write `tests/conftest.py` with a tiny sample raw DataFrame fixture (5–8 rows) covering: normal rate `"4.1/5"`, `"NEW"`, `"-"`, cost `"1,200"`, duplicate name+address, two locations, two cuisines**

- [ ] **Step 6: Run `pytest tests/ -q` — expect collect OK / no failures yet (or only pass if you added a trivial settings test)**

- [ ] **Step 7: Commit**

```bash
git add requirements.txt .gitignore .env.example src/config.py src/models/schemas.py tests/conftest.py
git commit -m "chore: scaffold config and recommendation schemas"
```

**Phase 1 done when:** settings load from env and schemas import cleanly.

---

## Phase 2 — Data ingestion, clean, filter

Maps to problem-statement steps 1–3 (ingest + structured filter). No LLM yet.

### Task 2: Load & clean

**Files:**
- Create: `src/data/__init__.py`, `src/data/load.py`, `src/data/clean.py`, `tests/test_clean.py`
- Modify: none

**Interfaces:**
- Consumes: `get_settings().hf_dataset_id`
- Produces:
  - `load_raw_dataset(dataset_id: str | None = None) -> pd.DataFrame` — loads HF `train` split to pandas
  - `clean_restaurants(df: pd.DataFrame) -> pd.DataFrame` — adds `rating_num`, `cost_for_two`; drops rows with null `name`; dedupes `name`+`address`; keeps usable columns listed in architecture §5
  - `parse_rating(value: object) -> float | None`
  - `parse_cost(value: object) -> float | None`

- [ ] **Step 1: Write failing tests in `tests/test_clean.py`**

```python
def test_parse_rating_standard():
    assert parse_rating("4.1/5") == 4.1

def test_parse_rating_new_and_dash_are_none():
    assert parse_rating("NEW") is None
    assert parse_rating("-") is None

def test_parse_cost_strips_commas():
    assert parse_cost("1,200") == 1200.0

def test_clean_dedupes_name_address(sample_raw_df):
    cleaned = clean_restaurants(sample_raw_df)
    assert cleaned.duplicated(subset=["name", "address"]).sum() == 0

def test_clean_adds_numeric_columns(sample_raw_df):
    cleaned = clean_restaurants(sample_raw_df)
    assert {"rating_num", "cost_for_two"}.issubset(cleaned.columns)
```

- [ ] **Step 2: Run `pytest tests/test_clean.py -v` — expect FAIL (import/name errors)**

- [ ] **Step 3: Implement `parse_rating`, `parse_cost`, `clean_restaurants` in `src/data/clean.py`**

- [ ] **Step 4: Implement `load_raw_dataset` in `src/data/load.py` using `datasets.load_dataset`**

Keep load thin; cleaning stays in `clean.py`. Do not call load from unit tests (use fixture).

- [ ] **Step 5: Run `pytest tests/test_clean.py -v` — expect PASS**

- [ ] **Step 6: Commit**

```bash
git add src/data/ tests/test_clean.py
git commit -m "feat: load and clean Zomato restaurant rows"
```

### Task 3: Filter & candidate trim

**Files:**
- Create: `src/data/filter.py`, `tests/test_filter.py`
- Modify: none

**Interfaces:**
- Consumes: `Preferences`, `Candidate`, budget thresholds from `Settings`, cleaned DataFrame with `rating_num`, `cost_for_two`, `location`, `cuisines`
- Produces:
  - `budget_cost_range(band: BudgetBand, low_max: int = 400, medium_max: int = 800) -> tuple[float | None, float | None]` — `(None, 400)`, `(401, 800)`, `(801, None)`
  - `filter_restaurants(df: pd.DataFrame, prefs: Preferences, *, low_max: int = 400, medium_max: int = 800) -> pd.DataFrame`
  - `to_candidates(df: pd.DataFrame, limit: int) -> list[Candidate]` — sort by `rating_num` desc, then `votes` desc; head `limit`; map columns; **exclude** `reviews_list` / `menu_item`
  - `unique_locations(df: pd.DataFrame) -> list[str]`
  - `top_cuisines(df: pd.DataFrame, n: int = 30) -> list[str]` — for UI helpers

Filter rules:
- `location`: case-insensitive equality on `location` column (v1; `listed_in(city)` optional secondary match if easy)
- `cuisine`: case-insensitive substring match on `cuisines`
- `min_rating`: `rating_num >= min_rating` (rows with null rating excluded when min_rating set)
- `budget`: `cost_for_two` within band; null costs excluded when filtering by budget

- [ ] **Step 1: Write failing tests in `tests/test_filter.py`**

Include at least:
- `test_budget_ranges`
- `test_filter_by_location_cuisine_rating_budget` on cleaned fixture
- `test_filter_zero_matches_returns_empty`
- `test_to_candidates_respects_limit_and_omits_heavy_fields`
- `test_to_candidates_sorted_by_rating_then_votes`

- [ ] **Step 2: Run `pytest tests/test_filter.py -v` — expect FAIL**

- [ ] **Step 3: Implement filter helpers with the Interfaces above**

- [ ] **Step 4: Run `pytest tests/test_filter.py tests/test_clean.py -v` — expect PASS**

- [ ] **Step 5: Commit**

```bash
git add src/data/filter.py tests/test_filter.py
git commit -m "feat: filter restaurants and trim LLM candidates"
```

**Phase 2 done when:** fixture data cleans and filters deterministically; candidate list ≤ limit and LLM-safe.

---

## Phase 3 — LLM recommendation engine

Maps to problem-statement steps 3–4 (prompt + rank/explain/summarize).

### Task 4: Prompts, client, JSON parse

**Files:**
- Create: `src/llm/__init__.py`, `src/llm/prompts.py`, `src/llm/client.py`, `src/llm/parse.py`, `tests/test_parse.py`
- Modify: none

**Interfaces:**
- Consumes: `Preferences`, `list[Candidate]`, `Settings`
- Produces:
  - `build_messages(prefs: Preferences, candidates: list[Candidate], result_limit: int) -> list[dict]` — system + user; system forbids inventing venues; user embeds JSON prefs + candidates; asks for schema in architecture §8
  - `complete_json(messages: list[dict], *, api_key: str, model: str, base_url: str | None = None) -> str` — OpenAI chat completions with JSON response format; returns raw content string
  - `parse_llm_payload(raw: str) -> LLMRecommendationPayload`
  - `align_recommendations(payload: LLMRecommendationPayload, candidates: list[Candidate], result_limit: int) -> tuple[str, list[dict]]` — keep only names in candidate set (case-sensitive exact match on `name`); sort by `rank`; truncate to `result_limit`; merge candidate fields into UI dicts with `reason`

- [ ] **Step 1: Write failing tests in `tests/test_parse.py`**

```python
def test_parse_valid_payload():
    raw = '{"summary": "Nice picks", "recommendations": [{"rank": 1, "name": "Jalsa", "reason": "Fits"}]}'
    parsed = parse_llm_payload(raw)
    assert parsed.recommendations[0].name == "Jalsa"

def test_parse_rejects_invalid_json():
    with pytest.raises(Exception):
        parse_llm_payload("not-json")

def test_align_drops_unknown_names(sample_candidates):
    payload = LLMRecommendationPayload(
        summary="x",
        recommendations=[
            RankedItem(rank=1, name="Not Real", reason="nope"),
            RankedItem(rank=2, name=sample_candidates[0].name, reason="yes"),
        ],
    )
    summary, items = align_recommendations(payload, sample_candidates, result_limit=5)
    assert all(i["name"] != "Not Real" for i in items)
    assert items[0]["name"] == sample_candidates[0].name
```

- [ ] **Step 2: Run `pytest tests/test_parse.py -v` — expect FAIL**

- [ ] **Step 3: Implement `parse_llm_payload` and `align_recommendations`**

- [ ] **Step 4: Implement `build_messages` (exact copy may vary; must require JSON with `summary` + `recommendations[{rank,name,reason}]` and “only from candidates”)**

- [ ] **Step 5: Implement `complete_json` using `openai` client; no network calls in unit tests**

- [ ] **Step 6: Run `pytest tests/test_parse.py -v` — expect PASS**

- [ ] **Step 7: Commit**

```bash
git add src/llm/ tests/test_parse.py
git commit -m "feat: LLM prompts, client, and safe JSON alignment"
```

### Task 5: Orchestrator

**Files:**
- Create: `src/services/__init__.py`, `src/services/recommend.py`, `tests/test_recommend.py`
- Modify: none

**Interfaces:**
- Consumes: cleaned `pd.DataFrame`, `Preferences`, `Settings`, Task 3–4 functions
- Produces:
  - `recommend(df: pd.DataFrame, prefs: Preferences, settings: Settings | None = None, *, llm_complete=None) -> RecommendationResult`
  - Behavior:
    1. If no API key → `status="missing_api_key"`, message with setup hint, no LLM
    2. Filter → if empty → `status="no_matches"`, no LLM
    3. `to_candidates(..., settings.candidate_limit)`
    4. Call `llm_complete` or real `complete_json` once; on parse failure retry **once** with a stricter user note; if still fail → `status="llm_error"`, return candidates, message explaining fallback
    5. On success → `status="ok"`, summary + merged items

- [ ] **Step 1: Write failing tests in `tests/test_recommend.py` using a fake `llm_complete` callable**

Cover:
- `test_missing_api_key`
- `test_no_matches_skips_llm` (fake must not be called)
- `test_ok_path_merges_reasons`
- `test_llm_error_returns_candidates_fallback` (fake returns garbage both times)

- [ ] **Step 2: Run `pytest tests/test_recommend.py -v` — expect FAIL**

- [ ] **Step 3: Implement `recommend` with injectable `llm_complete` for tests**

- [ ] **Step 4: Run `pytest tests/ -v` — expect PASS**

- [ ] **Step 5: Commit**

```bash
git add src/services/ tests/test_recommend.py
git commit -m "feat: orchestrate filter-then-LLM recommendations"
```

**Phase 3 done when:** recommend() is fully unit-tested without a live API key.

---

## Phase 4 — Streamlit UI

Maps to problem-statement steps 2 and 5 (input + output display).

### Task 6: App UI wired to orchestrator

**Files:**
- Create: `app.py`
- Modify: `src/data/load.py` (optional thin `get_cleaned_restaurants()` helper with `@st.cache_data` wrapper callable from app — keep caching in `app.py` if simpler)

**Interfaces:**
- Consumes: `load_raw_dataset`, `clean_restaurants`, `unique_locations`, `top_cuisines`, `recommend`, `Preferences`, `get_settings`
- Produces: runnable Streamlit app

UI requirements:
- Title/subtitle stating **Bangalore** restaurant recommendations
- Inputs: location selectbox, budget select (`Low`/`Medium`/`High`), cuisine (select or text), min rating slider (3.0–5.0, default 3.5), notes text area, result limit number (default 5, max 10)
- Button: **Get recommendations**
- States: spinner while running; `no_matches` info; `missing_api_key` error with `.env` / secrets hint; `llm_error` warning + show candidate table; `ok` show summary + ranked sections with Name, Cuisine, Rating, Estimated cost, Explanation (and link if `url` present)
- Do not render LLM HTML unsafely

- [ ] **Step 1: Implement `app.py` layout and wire `recommend` on button click**

Cache cleaned dataframe:

```python
@st.cache_data(show_spinner="Loading Bangalore restaurants…")
def get_cleaned_data():
    raw = load_raw_dataset()
    return clean_restaurants(raw)
```

- [ ] **Step 2: Manual check — `streamlit run app.py`**

Without key: missing-key message. With key + loose filters: ≤5 explained restaurants. Tight impossible filters: no-matches message.

- [ ] **Step 3: Commit**

```bash
git add app.py
git commit -m "feat: Streamlit UI for Bangalore recommendations"
```

**Phase 4 done when:** local happy path works with a real API key.

---

## Phase 5 — Local polish & docs

### Task 7: README and local run path

**Files:**
- Create: `README.md`
- Modify: `.env.example` if any knobs were renamed

**Interfaces:** none new

README must include:
- What it is (Bangalore Zomato + LLM)
- Setup: Python version, `python -m venv`, `pip install -r requirements.txt`, copy `.env.example` → `.env`
- Run: `streamlit run app.py`
- First-run note: HF download can be slow
- Success criteria from architecture §16 in plain language

- [ ] **Step 1: Write README with the sections above**

- [ ] **Step 2: Fresh-shell smoke: install, set key, run app, one recommend click**

- [ ] **Step 3: Run `pytest tests/ -v` — expect PASS**

- [ ] **Step 4: Commit**

```bash
git add README.md .env.example
git commit -m "docs: local setup and run instructions"
```

**Phase 5 done when:** a new clone can run locally from README alone.

---

## Phase 6 — Public deploy readiness

Maps to architecture §14 Phase 2. Do **after** local path is solid.

### Task 8: Cloud deploy checklist & hardening

**Files:**
- Create or modify: `README.md` (Deploy section), optional `data/processed/` export script `scripts/export_parquet.py`, optional load path to prefer local parquet if present
- Modify: `src/data/load.py` if parquet fallback is added

**Interfaces:**
- Produces (optional): `load_raw_dataset` checks `data/processed/restaurants.parquet` first, else HF
- Deploy docs: Streamlit Community Cloud; secrets `OPENAI_API_KEY` / `LLM_MODEL`; visitors need no key

- [ ] **Step 1: Decide parquet cache — if yes, add export script + load fallback; if no, document HF cold start on Cloud**

- [ ] **Step 2: Add README “Deploy to Streamlit Community Cloud” steps (repo, main file `app.py`, secrets)**

- [ ] **Step 3: Deploy once; verify public URL loads and one recommendation works without visitor-provided key**

- [ ] **Step 4: Commit deploy docs / parquet helper**

```bash
git add README.md src/data/load.py scripts/export_parquet.py
git commit -m "docs: Streamlit Cloud deploy path for public demo"
```

**Phase 6 done when:** a public URL works for exploratory traffic (owner pays LLM).

---

## Phase 7 — Later expansion (out of v1 scope)

Not scheduled for initial build; track only:

- Additional cities / datasets when needed
- Light abuse caps if public LLM cost grows
- Richer location UX (`listed_in(city)` facets)

---

## Spec coverage checklist

| Spec item | Task |
|-----------|------|
| HF data ingest + preprocess | 2 |
| User prefs (location, budget, cuisine, rating, notes) | 3, 6 |
| Filter then LLM prompt | 3, 4, 5 |
| Rank + explain + summary | 4, 5 |
| UI output fields | 6 |
| Bangalore-only labeling | 6, 7 |
| Local then public URL | 5, 8 |
| No invented restaurants | 4, 5 |
| Missing key / no matches / LLM fallback | 5, 6 |
| Secrets not committed | 1, 7, 8 |

---

## Execution

Implement phase-by-phase; do not start Phase 6 until Phase 5 smoke passes. Prefer completing Tasks 1→7 for a local demo before Cloud work.
