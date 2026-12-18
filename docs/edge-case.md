# Edge Cases & Corner Scenarios

Catalog of failure modes, boundary inputs, and corner scenarios for the Bangalore restaurant recommendation system.

**Sources:** [architecture.md](./architecture.md) · [implementation-plan.md](./implementation-plan.md)  
**How to use:** Treat each row as a test or manual-check candidate. `Status` values map to `RecommendStatus` where applicable (`ok`, `no_matches`, `llm_error`, `missing_api_key`).

---

## 1. Data loading & cleaning

| ID | Scenario | Expected behavior |
|----|----------|-------------------|
| D01 | Hugging Face download fails (network / 403 / timeout) | Clear error + retry hint; do not hang silently |
| D02 | HF dataset schema drifts (missing column) | Fail fast with readable message naming the column |
| D03 | First load is large (~52k rows / ~574 MB) | Progress/spinner; cache so widget reruns do not re-download |
| D04 | Cached data present; user refreshes widgets | Serve from `@st.cache_data` / parquet; no second full HF pull |
| D05 | `rate` = `"4.1/5"` | `rating_num = 4.1` |
| D06 | `rate` = `"NEW"` | `rating_num = None`; row may remain for non-rating filters |
| D07 | `rate` = `"-"` or empty / null | `rating_num = None` |
| D08 | `rate` unexpected text (e.g. `"Rated"`) | `rating_num = None`; no crash |
| D09 | `approx_cost` = `"1,200"` | `cost_for_two = 1200.0` (commas stripped) |
| D10 | `approx_cost` null / empty / non-numeric | `cost_for_two = None`; no crash |
| D11 | `name` null or blank | Row dropped in clean |
| D12 | Duplicate `name` + `address` across `listed_in(type)` | Single row after dedupe |
| D13 | Same name, different address | Keep both (not duplicates) |
| D14 | Duplicate identity only via `url` when address missing | Dedupe fallback on `url` per plan |
| D15 | `cuisines` null | Filled/normalized to empty or safe default; filter substring still safe |
| D16 | `reviews_list` / `menu_item` huge (MBs per row) | Never passed into LLM candidate payload |
| D17 | Moji/encoding glitches in names (e.g. `CafÃ©`) | Repaired in `clean` via latin-1/utf-8 round-trip when possible (`Café`); matching uses repaired `name` |
| D19 | Very long restaurant name overflows card / displaces rating | UI truncates with ellipsis; full name on hover (`title` tooltip) |
| D18 | Parquet cache missing on Cloud; HF slow/unreachable | Documented cold-start path or clear load error |

---

## 2. Filtering & candidates

| ID | Scenario | Expected behavior |
|----|----------|-------------------|
| F01 | Filters yield **zero** rows | `status=no_matches`; **no LLM call**; suggest loosening filters |
| F02 | Location with no restaurants after other filters | Same as F01 |
| F03 | Cuisine substring match case-insensitive (`italian` vs `Italian`) | Matches |
| F04 | Cuisine typo / no substring hits | `no_matches` (or empty cuisine set) |
| F05 | Cuisine empty string | Define one rule: treat as “any cuisine” **or** require input — pick in UI and stick to it |
| F06 | `min_rating` set; rows with `rating_num=None` | Excluded from results |
| F07 | `min_rating` at slider max (5.0) | Only perfect 5.0s (likely few/zero) → possible `no_matches` |
| F08 | Budget **Low** (≤ 400) | Only `cost_for_two ≤ 400`; null costs excluded |
| F09 | Budget **Medium** (401–800) | Inclusive band per plan; null costs excluded |
| F10 | Budget **High** (> 800) | Only `cost_for_two > 800`; null costs excluded |
| F11 | Cost exactly **400** | In **Low**, not Medium |
| F12 | Cost exactly **401** | In **Medium** |
| F13 | Cost exactly **800** | In **Medium** |
| F14 | Cost exactly **801** | In **High** |
| F15 | Many matches (> `CANDIDATE_LIMIT`) | Trim to ≤ **20**; sort `rating_num` desc, then `votes` desc |
| F16 | Fewer matches than `RESULT_LIMIT` (e.g. 2 matches, limit 5) | LLM/UI may return ≤ 2 items; no padding with invented rows |
| F17 | `location` vs `listed_in(city)` mismatch | v1: primary equality on `location`; document if city facet unused |
| F18 | User expects **Delhi** (problem-statement example) | Not in dataset; UI must state **Bangalore only** |
| F19 | Extremely long free-text `notes` | Still sent in prompt; consider soft char cap later for cost |
| F20 | Conflicting prefs (e.g. Low budget + fine-dining notes) | Still filter by structured fields; LLM explains tradeoffs among survivors only |

---

## 3. LLM, parse & alignment

| ID | Scenario | Expected behavior |
|----|----------|-------------------|
| L01 | Missing API key | `status=missing_api_key`; setup hint; **no** LLM call; no raw traceback in UI |
| L02 | Empty / whitespace-only API key | Treat as missing (same as L01) |
| L03 | Valid key but wrong / revoked | `llm_error` (or provider 401 mapped); show candidates fallback |
| L04 | LLM timeout | `llm_error`; candidates without AI prose |
| L05 | LLM 4xx / 5xx / rate limit | Same as L04 |
| L06 | Malformed JSON (first attempt) | **Retry once** with stricter instruction |
| L07 | Malformed JSON (second attempt) | `status=llm_error`; return candidates + fallback message |
| L08 | Valid JSON but wrong schema (missing `recommendations`) | Fail parse → retry / then `llm_error` |
| L09 | LLM invents restaurant **not** in candidates | Drop in `align_recommendations`; never show invented name |
| L10 | LLM returns name with wrong casing / extra spaces | Exact match required → drop unless exact; do not fuzzy-match in v1 |
| L11 | LLM returns duplicate names | Dedupe or keep first by rank; still ≤ `result_limit` |
| L12 | LLM returns ranks out of order | Sort by `rank` before display |
| L13 | LLM returns more than `result_limit` | Truncate to limit |
| L14 | LLM returns empty `recommendations` but valid JSON | `ok` with empty items **or** treat as soft failure — prefer show candidates with message |
| L15 | LLM returns empty / null `summary` | Show recommendations without summary (or default blank) |
| L16 | LLM ignores prefs in `reason` text | Still display (soft quality issue); structured filters already enforced |
| L17 | Prompt would include full reviews | Guard: candidate projection omits heavy columns |
| L18 | Compatible provider via `LLM_BASE_URL` | Client uses base URL; same JSON contract |
| L19 | Model without JSON mode support | Prefer models that support JSON; if fail, parse best-effort then retry/fallback |
| L20 | All LLM rows dropped by align (all invented) | Fallback like `llm_error` / empty items + candidates |

---

## 4. Orchestrator status matrix

| ID | Condition | Status | LLM called? | UI |
|----|-----------|--------|-------------|-----|
| O01 | No API key | `missing_api_key` | No | Error + `.env` / secrets instructions |
| O02 | Filters empty | `no_matches` | No | Info: loosen filters |
| O03 | LLM success + aligned items | `ok` | Yes | Summary + ranked cards |
| O04 | LLM/parse fail after retry | `llm_error` | Yes (≤2) | Warning + candidate table |
| O05 | Success path but align drops everything | Prefer `llm_error` or empty `ok` + message | Yes | Candidates visible |

---

## 5. UI / UX

| ID | Scenario | Expected behavior |
|----|----------|-------------------|
| U01 | User clicks recommend before data finished loading | Disable button or show loading; no partial crash |
| U02 | Double-click / rapid re-submit | One in-flight run or clear spinner; avoid stacked LLM calls if possible |
| U03 | `result_limit` at UI max (10) | Cap respected; candidates still ≤ 20 |
| U04 | `result_limit` = 1 | Single card + summary OK |
| U05 | Missing `url` on restaurant | Hide link; still show other fields |
| U06 | Null rating/cost on displayed candidate | Show “N/A” / em dash; no `None` raw |
| U07 | LLM output contains HTML / script-like text | Render as plain text only; **no** `unsafe_allow_html` |
| U08 | Very long `reason` | Wrap/readable; don’t break layout |
| U09 | Empty notes field | Allowed; prompt gets `""` |
| U10 | Location select empty / unset | Block submit or treat as required field |
| U11 | App title does not mention Bangalore | **Fail product requirement** — must label Bangalore |
| U12 | Dark/narrow mobile viewport | Inputs usable; cards readable (basic responsive Streamlit) |

---

## 6. Config, secrets & security

| ID | Scenario | Expected behavior |
|----|----------|-------------------|
| S01 | `.env` committed by mistake | Prevented by `.gitignore`; rotate key if leaked |
| S02 | Only `OPENAI_API_KEY` set (not `LLM_API_KEY`) | Accepted |
| S03 | Only `LLM_API_KEY` set | Accepted |
| S04 | Both keys set | Document precedence (prefer one; e.g. `LLM_API_KEY` first) |
| S05 | Cloud deploy without secrets | Public visitors hit `missing_api_key` — fix secrets |
| S06 | Logging full prompts with candidate PII-like fields | Avoid verbose prompt logging in production demo |
| S07 | Public URL abuse / cost spike | Out of v1; later soft caps (architecture §14) |

---

## 7. Performance & scale

| ID | Scenario | Expected behavior |
|----|----------|-------------------|
| P01 | Widget interaction after warm cache | Filter in-memory; no HF reload |
| P02 | Candidate payload near limit (20 × fields) | Stays within practical context; no reviews dump |
| P03 | Concurrent Cloud users | Single instance best-effort; may queue/slow — acceptable for explore demo |
| P04 | Cold start on Streamlit Cloud | Spinner + optional parquet; README warns about first load |

---

## 8. Boundary value cheat sheet

| Surface | Boundaries to exercise |
|---------|------------------------|
| Rating | `None`, just below `min_rating`, equal `min_rating`, `5.0` |
| Cost | `None`, 400, 401, 800, 801, `1,200` string |
| Limits | 0 matches; 1 match; 19/20/21 filtered rows; `result_limit` 1 and 10 |
| Names | Exact candidate; invented; case variant; duplicate ranks |
| Keys | Missing; whitespace; invalid; valid |

---

## 9. Priority for automated tests

Must-cover from implementation-plan **Review Focus**:

1. **D05–D10** — rating/cost parsing (`test_clean`)
2. **F01** — zero matches skips LLM (`test_filter` / `test_recommend`)
3. **L09** — invented names dropped (`test_parse`)
4. **L06–L07** — malformed JSON retry then fallback (`test_recommend`)
5. **L01** — missing API key (`test_recommend` + UI manual)

Strongly recommended next: **F11–F14** (budget edges), **F15** (trim limit), **L10** (case mismatch), **D12** (dedupe).

---

## 10. Explicitly out of scope (not bugs in v1)

- Multi-city / Delhi coverage  
- Live booking, payments, Zomato API sync  
- User accounts / history  
- Perfect LLM explanation quality  
- Hard multi-tenant rate limiting on public demo  

When city expansion lands, revisit **F17–F18** and dataset load paths as new edge-case sections.
