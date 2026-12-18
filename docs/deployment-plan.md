# Bangalore Bites — Streamlit Deployment Plan

**Goal:** Ship the existing Streamlit monolith as a public demo on **Streamlit Community Cloud** (no API/frontend split).

**Architecture:** One Python process (`app.py`) loads/cleans the HF Zomato dataset, filters candidates, calls Groq (OpenAI-compatible), and renders the UI. Secrets live in Streamlit Cloud app secrets (not in git).

**Tech stack:** Streamlit, pandas, Hugging Face `datasets`, OpenAI client → Groq, pydantic.

---

## 1. Why this path

| Option | Verdict |
|--------|---------|
| **Streamlit Community Cloud** *(chosen)* | Matches the current app; free public URL; secrets UI; no rewrite |
| Railway / other PaaS running Streamlit | Works, but extra Dockerfile/Procfile and custom domain setup you don’t need yet |
| Split FastAPI + Vercel | Explicitly out of scope |

---

## 2. Preconditions

Before deploying:

1. **GitHub repository** with this project (Streamlit Cloud deploys from GitHub). There is currently **no git remote** on this machine — create/push a repo first.
2. **Groq API key** (or other OpenAI-compatible key) for the demo owner. Visitors do not bring their own key.
3. Working local run: `streamlit run app.py` with `.env` set, plus `pytest tests/ -v` green.

### Repo hygiene (do before push)

| Item | Action |
|------|--------|
| `.env` | Must stay gitignored (never commit keys) |
| `requirements.txt` | Already present — Cloud installs from it |
| Entry file | `app.py` at repo root |
| Python | Prefer **3.11** in Cloud advanced settings |
| Optional | Add `packages.txt` only if a system library is needed later (not required today) |

---

## 3. Secrets & env mapping

Locally the app reads `.env` via `get_settings()`, then falls back to `st.secrets` in `_settings_with_secrets()`.

On Streamlit Cloud, set **Secrets** (TOML) to:

```toml
LLM_API_KEY = "your-groq-key-here"
LLM_MODEL = "openai/gpt-oss-20b"
LLM_BASE_URL = "https://api.groq.com/openai/v1"
```

Notes:

- Any of `LLM_API_KEY`, `GROQ_API_KEY`, or `OPENAI_API_KEY` works; prefer `LLM_API_KEY`.
- Optional overrides (same names as `.env.example`): `CANDIDATE_LIMIT`, `RESULT_LIMIT`, `BUDGET_LOW_MAX`, `BUDGET_MEDIUM_MAX`, `HF_DATASET_ID`.
- Do **not** put secrets in the repo or in Streamlit Cloud “public” settings.

---

## 4. Deploy steps (Streamlit Community Cloud)

### 4.1 Publish the code

1. Create a GitHub repo (private is fine for Community Cloud).
2. Commit current work (exclude `.env`).
3. Push `main` (or your chosen default branch).

```bash
# After creating the empty GitHub repo:
git remote add origin <YOUR_GITHUB_REPO_URL>
git add -A
git status   # confirm .env is NOT listed
git commit -m "chore: prepare Bangalore Bites for Streamlit Cloud"
git push -u origin main
```

### 4.2 Create the Cloud app

1. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
2. **New app** → select the repo, branch (`main`), and main file path: **`app.py`**.
3. Open **Advanced settings**:
   - Python version: **3.11**
   - Paste the secrets TOML from §3
4. Click **Deploy**.

### 4.3 First boot expectations

- Cloud runs `pip install -r requirements.txt`.
- First request downloads the Hugging Face dataset (~50k rows). Expect **several minutes** and a loading spinner; later sessions use cache and start faster.
- If the dataset download fails (network / HF rate limit), the UI shows the existing data-load warning banner — retry / reboot the app.

---

## 5. Verification checklist

After the public URL is live:

- [ ] Hero and theme CSS load (pastel page, not default Streamlit chrome only)
- [ ] Locality multiselect populates with Bangalore areas
- [ ] Submit **Get recommendations** with 1+ localities → ranked cards + reasons
- [ ] **View on Zomato** opens an external URL and is not full-width
- [ ] With secrets removed/wrong key, app fails gracefully (missing-key / LLM error path — no stack trace dump)
- [ ] Empty / no-match filters show empty state, not a crash

---

## 6. Operational notes

| Topic | Guidance |
|-------|----------|
| Redeploys | Push to the tracked branch; Cloud auto-redeploys |
| Reboot | Use Cloud “Reboot app” after secret changes |
| Logs | Cloud **Manage app** → logs for pip / HF / LLM failures |
| Abuse | v1 has no auth; if the demo is hammered, add light rate limits or turn the app private later |
| Cost | Streamlit Community Cloud hosting is free (quota limits apply); Groq usage is billed to your API key |
| Resource | Dataset load + pandas filter is memory-sensitive; if Cloud OOMs, lower work via `CANDIDATE_LIMIT` or cache warm-up / reboot |

---

## 7. Out of scope (this plan)

- Splitting into FastAPI + Vercel/Railway
- Custom domain / paid Streamlit teams features (unless you need them later)
- User accounts, multi-city, live Zomato API
- Dockerfile / self-hosted Streamlit on Railway

---

## 8. Suggested order of work

1. Confirm local app + tests
2. Create GitHub remote and push (no secrets)
3. Create Streamlit Cloud app pointing at `app.py`
4. Add secrets TOML
5. Deploy and run §5 checklist
6. Share the public URL

**Done when:** A stranger can open the Cloud URL, set Bangalore preferences, and get explained recommendations without installing anything.
