# Bangalore Bites

Pastel-themed Streamlit app that filters the Hugging Face [Zomato restaurant dataset](https://huggingface.co/datasets/ManikaSaini/zomato-restaurant-recommendation) for **Bangalore**, then uses an OpenAI-compatible LLM (Groq by default) to rank and explain a shortlist of restaurants that match your preferences.

## Requirements

- Python **3.11+**
- A Groq API key (or any OpenAI-compatible provider key)

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and set at least one of:

- `LLM_API_KEY=` (preferred), or
- `GROQ_API_KEY=`, or
- `OPENAI_API_KEY=`

Defaults (also in `.env.example`):

- `LLM_MODEL=openai/gpt-oss-20b`
- `LLM_BASE_URL=https://api.groq.com/openai/v1`

## Run

```bash
streamlit run app.py
```

Open the local URL Streamlit prints (usually http://localhost:8501). Choose a Bangalore area, budget, cuisine, and minimum rating, then click **Get recommendations**.

### First run

The first launch downloads the Hugging Face dataset (~50k rows). That can take a few minutes depending on your network. Later runs reuse the cache and start much faster.

## What “done” looks like

- You set preferences and get **up to 5** ranked restaurants with plain-language explanations in one click
- Every recommendation is a real restaurant from the filtered candidates (no invented names)
- The app runs locally with only the Python dependencies above plus one LLM API key
- This README is enough to install, configure env, and run

## Tests

```bash
pytest tests/ -v
```

## Project layout

- `app.py` — Streamlit UI
- `src/ui/` — pastel theme CSS and HTML components
- `.streamlit/config.toml` — Streamlit theme tokens
- `src/data/` — load, clean, filter
- `src/llm/` — prompts, client, JSON alignment
- `src/services/recommend.py` — filter-then-LLM orchestrator
- `docs/` — architecture and implementation plan
- `stitch_bangalore_bites_restaurant_finder/` — Stitch design reference
