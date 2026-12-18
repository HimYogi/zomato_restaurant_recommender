# Architecture: AI-Powered Restaurant Recommendation System

**Approach chosen:** Streamlit monolith (Python)  
**Status:** Approved (implementation plan in [implementation-plan.md](./implementation-plan.md))  
**Related:** [problemStatement.md](./problemStatement.md)

### Decisions locked in

| Topic | Decision |
|-------|----------|
| Packaging | Streamlit monolith |
| Geography (v1) | **Bangalore only**; expand to other cities later as needed |
| Run path | **Local first** for development/testing; **public URL later** so others can explore |
| Public demo keys | App owner supplies LLM key via Streamlit secrets on deploy; visitors do not bring their own key |
| LLM | OpenAI-compatible API; default model `gpt-4o-mini` (or env override) unless policy changes |

---

## 1. Intent

Build a demo-ready app that takes user dining preferences, filters a real Zomato restaurant dataset, and uses an LLM to rank and explain recommendations in natural language. v1 is Bangalore-scoped: develop and test locally, then deploy to a public URL for others to try.

**Why this shape:** One Streamlit process keeps data filtering, prompting, and UI in one place so we can ship the full preference → recommend → explain loop without a separate API or frontend stack.

---

## 2. Goals, Non-Goals, Anti-Goals

### Goals

- Accept preferences: location (area), budget band, cuisine, minimum rating, free-text extras
- Load and clean the Hugging Face Zomato dataset once per session (cached)
- Deterministically filter candidates, then ask an LLM to rank and explain the top set
- Show a clear results view: name, cuisine, rating, cost, AI explanation (+ optional summary)

### Non-goals (v1)

- User accounts, history, or personalization across sessions
- Live Zomato API / real-time inventory or booking
- Multi-city coverage in v1 (Bangalore only now; other cities are a later expansion, not in the first release)
- Full production hardening (auth, aggressive rate limiting, multi-tenant isolation) — public demo may add light abuse guards later if needed
- Fine-tuning or training a custom model

### Anti-goals (failure even if “it works”)

- Dumping unfiltered rows into the LLM (cost, latency, hallucination risk)
- Opaque rankings with no explanation tied to user prefs
- A UI that only shows raw tables with no recommendation narrative

---

## 3. Approaches Considered

| Approach | Pros | Cons |
|----------|------|------|
| **A. Streamlit monolith** *(chosen)* | Fast to build/demo; one language; easy caching | Harder to reuse as a pure API later |
| **B. FastAPI + web UI** | Clean service boundary | More glue for a preference-demo |
| **C. Notebook / Gradio spike** | Fastest for prompt experiments | Not an app architecture |

**Decision:** A — demo speed and a single runnable surface matter more than API-first structure right now.

---

## 4. High-Level Architecture

```text
┌─────────────────────────────────────────────────────────────┐
│                     Streamlit App (single process)          │
│                                                             │
│  ┌──────────┐   ┌──────────────┐   ┌─────────────────────┐  │
│  │ UI Layer │──▶│ Orchestrator │──▶│ Recommendation      │  │
│  │ (forms + │   │ (validate,   │   │ Engine (prompt +    │  │
│  │  results)│◀──│  call layers)│◀──│  LLM client)        │  │
│  └──────────┘   └──────┬───────┘   └──────────▲──────────┘  │
│                        │                      │             │
│                        ▼                      │             │
│               ┌────────────────┐    structured candidates   │
│               │ Data Layer     │────────────────────────────┘
│               │ load / clean / │
│               │ filter / trim  │
│               └───────┬────────┘
│                       │
└───────────────────────┼─────────────────────────────────────┘
                        │
                        ▼
              Hugging Face Dataset
              ManikaSaini/zomato-restaurant-recommendation
                        +
                   LLM Provider API
              (OpenAI-compatible; key in env)
```

**Principle:** Structured filters first; LLM second. The model only sees a shortlist of cleaned candidate restaurants, never the full ~52k-row corpus.

---

## 5. Dataset Reality (Constraint)

Source: [ManikaSaini/zomato-restaurant-recommendation](https://huggingface.co/datasets/ManikaSaini/zomato-restaurant-recommendation)

| Fact | Implication |
|------|-------------|
| ~51.7k rows, ~574 MB | Cache after first load; avoid reloading on every widget change |
| Bangalore-centric areas (`location`, `listed_in(city)`) | “Location” in the UI means **Bangalore locality / listed city**, not Delhi vs Bangalore as separate metros. UI should label the product as Bangalore restaurants so this is obvious. |
| `rate` like `"4.1/5"`, cost as string with commas | Normalize to numeric rating and cost in preprocessing |
| `reviews_list` / `menu_item` can be huge | **Do not** send full reviews to the LLM; optional short snippet only |
| Duplicate listings across `listed_in(type)` / city | Deduplicate by `name` + `address` (or `url`) after load |

### Fields we use

| Dataset column | Role |
|----------------|------|
| `name` | Display + identity |
| `location`, `listed_in(city)` | Location filters |
| `cuisines` | Cuisine filter (substring / token match) |
| `rate`, `votes` | Rating filter + ranking signal |
| `approx_cost(for two people)` | Budget filter |
| `rest_type`, `listed_in(type)` | Context for LLM |
| `online_order`, `book_table` | Optional preference signals |
| `dish_liked` | LLM explanation context |
| `address`, `url` | Result detail / deep link |
| `reviews_list` | Optional truncated snippet only |

---

## 6. Component Design

### 6.1 UI Layer (`app.py` + thin Streamlit widgets)

**Inputs**

- Location: selectbox / multiselect from cleaned unique localities
- Budget: `Low` / `Medium` / `High` (mapped to cost bands — builder sets exact thresholds from data quartiles or fixed INR bands)
- Cuisine: text or select from top cuisines (+ free text allowed)
- Minimum rating: slider (e.g. 3.0–5.0)
- Additional preferences: free-text (family-friendly, quick service, rooftop, etc.)
- Controls: “Get recommendations”, optional “top K” (default 5)

**Outputs**

- Optional one-paragraph AI summary
- Ranked cards/sections: name, cuisine, rating, estimated cost (for two), explanation
- Empty / error states: no matches after filter; LLM failure with candidate table fallback

### 6.2 Data Layer (`src/data/`)

Responsibilities:

1. **Load** dataset via `datasets.load_dataset(...)` (or cached local parquet after first pull)
2. **Clean**
   - Parse `rate` → `rating_num` (drop `"NEW"`, `"-"`, nulls or keep separately)
   - Parse `approx_cost(for two people)` → `cost_for_two` (strip commas)
   - Normalize cuisine strings; fill nulls
   - Deduplicate
3. **Index helpers** for UI: unique locations, cuisine vocabulary
4. **Filter** by location, budget band, cuisine, min rating
5. **Trim for LLM**: sort by rating/votes, take top `N` candidates (default **15–20**), project to a compact schema

`@st.cache_data` (or disk cache) on load+clean so widget interactions do not re-download.

### 6.3 Integration / Orchestrator (`src/services/recommend.py`)

Single use-case function:

```text
preferences → filter → candidates → prompt → LLM → parsed recommendations → UI model
```

Validates that filters returned ≥1 row; if zero, return a structured “no match” without calling the LLM. If LLM parse fails, surface candidates with a generic message (graceful degradation).

### 6.4 Recommendation Engine (`src/llm/`)

- **Client:** OpenAI-compatible chat API (OpenAI, or compatible host such as Groq). API key from environment / Streamlit secrets. **Builder call:** default to OpenAI `gpt-4o-mini` (or equivalent cheap chat model) unless env overrides model name.
- **Prompt:** system + user message with preferences JSON and candidate list JSON
- **Tasks for the model:** rank subset, write per-restaurant explanation tied to prefs, optional overall summary
- **Response format:** require JSON (e.g. `summary`, `recommendations[{rank, name, reason}]`) so the UI can bind reliably; validate with a small schema (Pydantic)

The LLM does **not** invent restaurants outside the candidate list. Prompt must say: only recommend from the provided candidates; use exact names.

### 6.5 Config (`src/config.py` + `.env` / `.streamlit/secrets.toml`)

| Setting | Purpose |
|---------|---------|
| `LLM_API_KEY` / `OPENAI_API_KEY` | Auth |
| `LLM_MODEL` | Model id |
| `LLM_BASE_URL` | Optional; for compatible providers |
| `CANDIDATE_LIMIT` | Max rows sent to LLM (default 20) |
| `RESULT_LIMIT` | Default top recommendations shown (default 5) |
| Budget band edges | INR thresholds for low/medium/high |

---

## 7. End-to-End Request Flow

```mermaid
sequenceDiagram
    actor User
    participant UI as Streamlit UI
    participant Orch as Orchestrator
    participant Data as Data Layer
    participant LLM as LLM API

    User->>UI: Submit preferences
    UI->>Orch: RecommendRequest
    Orch->>Data: filter(prefs)
    Data-->>Orch: candidates (≤ N)
    alt no candidates
        Orch-->>UI: empty result
        UI-->>User: “No matches — loosen filters”
    else candidates found
        Orch->>Orch: build prompt
        Orch->>LLM: chat completion (JSON mode)
        LLM-->>Orch: ranked + explanations
        Orch->>Orch: validate / merge with candidate fields
        Orch-->>UI: RecommendationResponse
        UI-->>User: cards + summary
    end
```

---

## 8. Prompt Contract (Sketch)

**System (intent):** You are a restaurant recommendation assistant. Rank only from the given candidates. Explain fit using the user’s preferences. Return valid JSON matching the schema. Do not invent venues.

**User payload:**

- `preferences`: location, budget, cuisine, min_rating, notes
- `candidates`: array of `{name, location, cuisines, rating, cost_for_two, rest_type, dish_liked, online_order, book_table}`

**Expected JSON:**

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

Builder may refine wording; schema shape should stay stable for the UI.

---

## 9. Suggested Project Structure

```text
.
├── app.py                 # Streamlit entry: layout, widgets, render
├── requirements.txt
├── .env.example
├── README.md
├── docs/
│   ├── problemStatement.md
│   └── architecture.md
└── src/
    ├── __init__.py
    ├── config.py
    ├── data/
    │   ├── load.py        # HF load + cache
    │   ├── clean.py       # normalize columns, dedupe
    │   └── filter.py      # preference filters + candidate trim
    ├── llm/
    │   ├── client.py      # chat completion wrapper
    │   ├── prompts.py     # system/user templates
    │   └── parse.py       # JSON / Pydantic validation
    ├── services/
    │   └── recommend.py   # orchestrate filter → LLM → response
    └── models/
        └── schemas.py     # Preference, Candidate, Recommendation DTOs
```

No separate backend process. Tests (optional for v1): unit tests for clean/filter/parse without calling the LLM.

---

## 10. Budget Band Mapping (Builder Call)

Map UI budget to `cost_for_two` unless data exploration suggests better cutoffs:

| Band | Approx cost for two (INR) |
|------|---------------------------|
| Low | ≤ 400 |
| Medium | 401–800 |
| High | > 800 |

Document final thresholds in code comments after checking value distribution.

---

## 11. Error Handling & UX

| Case | Behavior |
|------|----------|
| Dataset download failure | Clear error + retry hint (network / HF) |
| Zero filter matches | No LLM call; suggest relaxing filters |
| LLM timeout / 4xx / 5xx | Show filtered candidates without AI prose; toast/error |
| Malformed LLM JSON | Retry once with stricter instruction, then fallback |
| Missing API key | Block recommend with setup instructions |

---

## 12. Security & Secrets

- Never commit API keys; use `.env` locally and Streamlit secrets for deploy
- Do not log full prompts if they might contain secrets (they shouldn’t) or huge PII; this dataset is public restaurant data
- Treat LLM output as untrusted text for display (Streamlit text is fine; avoid `unsafe_allow_html` on model output)

---

## 13. Performance Notes

- Cache cleaned DataFrame; filter in-memory with pandas
- Cap LLM context: ≤20 candidates, drop heavy columns
- First run may be slow (HF download); subsequent runs use cache
- Optional later: persist cleaned parquet under `data/processed/` to skip HF on cold start

---

## 14. Deployment

### Phase 1 — Local (now)

- `streamlit run app.py` with `.env` / secrets for the LLM API key
- Validate filter → LLM → UI loop before any public host

### Phase 2 — Public URL (later)

- Host on **Streamlit Community Cloud** (default) unless another host is chosen later
- Store `LLM_API_KEY` (and model settings) in Streamlit secrets so **visitors explore without their own key**
- Ensure the host can reach Hugging Face for dataset load (or ship a pre-cached parquet in-repo / release artifact to avoid cold-start download pain)
- Single instance is enough for an explore demo; no Redis/DB required for v1
- **Cost note:** LLM usage is billed to the deployer; if public traffic grows, add simple caps (e.g. max recommendations per session message, or disable LLM behind a flag) as a follow-up — not blocking first public deploy

---

## 15. What’s Left to the Builder

- Exact Streamlit layout and visual polish
- Final budget thresholds after EDA
- Exact model id / provider defaults in `.env.example`
- Whether to cache a local parquet copy of the cleaned set
- Depth of automated tests for v1
- Whether location UI uses `location`, `listed_in(city)`, or both

---

## 16. Success Criteria

- User can set prefs and get ≤5 ranked restaurants with explanations in one click
- Recommendations always correspond to filtered candidates (no invented names)
- App runs locally with only Python deps + one LLM API key
- Cold path documented in README (install, env, run)

---

## Approval

This draft reflects: Streamlit monolith, Bangalore-only v1 with later city expansion, local testing first then public URL with owner-hosted API key.

Approve this architecture (or note corrections) before implementation planning and coding begin.
