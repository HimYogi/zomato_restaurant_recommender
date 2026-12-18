# Evaluation Plan

How we judge whether the Bangalore restaurant recommendation system is correct, safe, and demo-ready.

**Specs:** [implementation-plan.md](./implementation-plan.md) · [architecture.md](./architecture.md) · [edge-case.md](./edge-case.md) · [problemStatement.md](./problemStatement.md)

---

## 1. What “good” means (v1)

| Gate | Pass condition |
|------|----------------|
| **G1 Functional** | User sets prefs → one click → ≤5 ranked restaurants with name, cuisine, rating, cost, AI explanation |
| **G2 Groundedness** | Every shown restaurant name exists in the filtered candidate set (no invented venues) |
| **G3 Local run** | Fresh clone works with Python deps + one LLM API key per README |
| **G4 Resilience** | Missing key, zero matches, and LLM/JSON failure degrade gracefully (no cryptic crash) |
| **G5 Bangalore scope** | UI clearly labels Bangalore; location choices are dataset localities |
| **G6 Public (Phase 6)** | Public URL works for a visitor **without** their own API key |

v1 does **not** require: multi-city accuracy, perfect prose quality, or production SLAs.

---

## 2. Eval layers

```text
Layer A  Automated unit tests (pytest)     — every PR / phase exit
Layer B  Deterministic integration checks  — filter → candidates contract
Layer C  Live LLM smoke (manual/scripted)  — needs API key
Layer D  Recommendation quality rubric     — small fixed preference suite
Layer E  Phase / deploy gates              — local then Cloud
```

---

## 3. Layer A — Automated unit eval

**Command:** `pytest tests/ -v`  
**Pass:** all green before Phase 5 exit and before any Cloud deploy.

| Suite | Must prove | Plan tasks |
|-------|------------|------------|
| `tests/test_clean.py` | `"4.1/5"` → 4.1; `"NEW"`/`"-"` → `None`; `"1,200"` → 1200; dedupe `name`+`address` | Task 2 |
| `tests/test_filter.py` | Budget bands; location/cuisine/rating filters; zero matches → empty; `to_candidates` ≤ limit, no heavy fields; sort rating then votes | Task 3 |
| `tests/test_parse.py` | Valid JSON parses; invalid JSON raises; invented names dropped by `align_recommendations` | Task 4 |
| `tests/test_recommend.py` | Missing key; no matches skips LLM; ok path merges reasons; garbage LLM → `llm_error` + candidates (retry once) | Task 5 |

### Review Focus (must never regress)

| # | Failure mode | Assert |
|---|--------------|--------|
| 1 | Bad rate/cost strings | Clean does not crash; nulls or numbers |
| 2 | Zero filter matches | No LLM call; `no_matches` |
| 3 | Invented restaurant name | Dropped; UI list ⊆ candidates |
| 4 | Malformed LLM JSON | One retry, then `llm_error` + candidates |
| 5 | Missing API key | `missing_api_key` + setup message |

Map detailed cases to IDs in [edge-case.md](./edge-case.md) (§9 priority list).

---

## 4. Layer B — Deterministic pipeline checks

No LLM required. Use cleaned sample or full cached frame.

| Check | Method | Pass |
|-------|--------|------|
| B1 Candidate cap | Filter a broad query; `len(to_candidates(...)) ≤ 20` | Always |
| B2 No heavy columns | Candidate dicts lack `reviews_list`, `menu_item` | Always |
| B3 Budget edges | Costs 400 / 401 / 800 / 801 land in Low / Medium / Medium / High | Always |
| B4 Null rating excluded | Rows with `rating_num=None` out when `min_rating` set | Always |
| B5 Deduped frame | `duplicated(["name","address"]).sum() == 0` after clean | Always |

---

## 5. Layer C — Live LLM smoke

**Requires:** valid `OPENAI_API_KEY` / `LLM_API_KEY`, network.  
**When:** end of Phase 4 and Phase 5; again after Cloud deploy.

### C1 Happy path

| Step | Action | Pass |
|------|--------|------|
| 1 | `streamlit run app.py` | App loads; Bangalore labeled |
| 2 | Pick a busy locality, Medium budget, common cuisine (e.g. North Indian), min rating 3.5, notes optional | Submit succeeds |
| 3 | Inspect results | ≤5 items; each has name, cuisine, rating, cost, explanation; optional summary |
| 4 | Spot-check names | Each name appeared in pre-LLM candidate set (or clearly from filter) |

### C2 Negative path (manual)

| Case | Action | Pass |
|------|--------|------|
| No key | Unset env / empty secrets | Friendly missing-key message; no traceback |
| Impossible filters | Extreme locality + rare cuisine + rating 5.0 + Low | `no_matches`; no LLM spend |
| LLM down (optional) | Invalid key or blocked network | `llm_error` + candidate fallback |

---

## 6. Layer D — Recommendation quality rubric

Small **fixed preference suite** (3–5 cases). Run live LLM; score each recommendation set. Goal is demo quality, not research SOTA.

### Fixed cases (suggested)

| Case ID | Location (example) | Budget | Cuisine | Min rating | Notes |
|---------|--------------------|--------|---------|------------|-------|
| Q1 | Banashankari | Medium | North Indian | 4.0 | family-friendly |
| Q2 | Indiranagar | High | Italian | 3.5 | good for date night |
| Q3 | Koramangala | Low | Chinese | 3.5 | quick service |
| Q4 | Whitefield | Medium | South Indian | 4.0 | (empty notes) |
| Q5 | HSR | Medium | Cafe | 4.0 | rooftop if possible |

*Use exact locality strings present in the cleaned dataset after load; replace examples if names differ.*

### Rubric (per case)

Score each dimension **0 / 1 / 2** (fail / partial / pass):

| Dimension | 0 | 1 | 2 |
|-----------|---|---|---|
| **Groundedness** | Any invented name | All real after align, weak merge | All names exact candidates; fields match source row |
| **Constraint fit** | Clear filter violation (wrong area/budget/cuisine/rating) | Minor stretch in explanation only | Structured filters satisfied; reasons cite prefs |
| **Usefulness** | Generic / empty reasons | Thin but on-topic | Specific reasons (dishes, type, cost, notes) |
| **Format** | Broken UI / missing fields | Most fields present | Summary + ranked cards complete |

**Case pass:** Groundedness = 2 **and** Constraint fit ≥ 1 **and** no format = 0.  
**Suite pass (v1):** ≥ **4 / 5** cases pass; **zero** groundedness failures across the suite.

### Anti-patterns (auto-fail the case)

- Restaurant outside filtered location/budget/cuisine/rating  
- Hallucinated venue name shown to user  
- HTML rendered as active markup from model text  

---

## 7. Layer E — Phase exit gates

Aligned with [implementation-plan.md](./implementation-plan.md):

| Phase | Exit eval |
|-------|-----------|
| 1 Scaffold | Settings/schemas import; pytest collects |
| 2 Data | `test_clean` + `test_filter` PASS |
| 3 LLM engine | `test_parse` + `test_recommend` PASS (fake LLM) |
| 4 UI | Layer C1 + C2 (no key / no matches) manual PASS |
| 5 Local polish | Fresh-shell install → one recommend; full `pytest` PASS; README complete |
| 6 Public | Public URL: load + one recommend **without** visitor key |
| 7 Expansion | Out of v1 eval scope |

**Rule:** Do not start Phase 6 until Phase 5 smoke passes.

---

## 8. Metrics to record (lightweight)

Optional log after each Layer D run or release candidate:

| Metric | Definition | v1 target |
|--------|------------|-----------|
| Unit pass rate | `pytest` green | 100% |
| Groundedness rate | `shown_names ⊆ candidate_names` | 100% of shown items |
| Smoke latency | Time from click to results (local, warm cache) | Informal; note if > ~30s regularly |
| Suite pass rate | Layer D cases passed / total | ≥ 80% |
| LLM error rate | `llm_error` / attempts in smoke | Investigate if frequent |

No dashboard required for v1; a short note in PR / release checklist is enough.

---

## 9. Release checklist (copy/paste)

```text
[ ] pytest tests/ -v  → all PASS
[ ] Review Focus cases still covered
[ ] UI shows Bangalore scope
[ ] Happy path: ≤5 explained restaurants
[ ] No key → missing_api_key message
[ ] Impossible filters → no_matches, no LLM
[ ] Spot-check: no invented names
[ ] README: install / env / run (and deploy if Phase 6)
[ ] (Phase 6) Public URL works without visitor key
[ ] (Optional) Layer D suite ≥ 4/5
```

---

## 10. Out of scope for eval v1

- Offline NDCG / ranking against human labels at scale  
- A/B tests across models  
- Load/performance benchmarking beyond informal latency notes  
- Multi-city correctness  

Revisit this doc when city expansion or abuse caps land (implementation Phase 7).
