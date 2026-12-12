"""Streamlit UI for Bangalore restaurant recommendations."""

from __future__ import annotations

from dataclasses import replace

import pandas as pd
import streamlit as st

from src.config import Settings, get_settings
from src.data.clean import clean_restaurants
from src.data.filter import top_cuisines, unique_locations
from src.data.load import load_raw_dataset
from src.models.schemas import BudgetBand, Preferences
from src.services.recommend import recommend

BUDGET_LABELS: dict[str, BudgetBand] = {
    "Low": "low",
    "Medium": "medium",
    "High": "high",
}


def _clear_selected_locations() -> None:
    """on_click callback — must clear before the multiselect is instantiated."""
    st.session_state.selected_locations = []


@st.cache_data(show_spinner="Loading Bangalore restaurants…")
def get_cleaned_data() -> pd.DataFrame:
    raw = load_raw_dataset()
    return clean_restaurants(raw)


def safe_load_cleaned_data() -> tuple[pd.DataFrame | None, str | None]:
    """Load cleaned restaurants; return (df, None) or (None, error message)."""
    try:
        return get_cleaned_data(), None
    except Exception as exc:  # noqa: BLE001 — surface friendly UI error
        return None, f"{type(exc).__name__}: {exc}"


def _settings_with_secrets(base: Settings) -> Settings:
    """Prefer env/.env; fall back to Streamlit secrets when present."""
    if base.llm_api_key:
        return base
    try:
        secrets = st.secrets
        # Avoid StreamlitSecretNotFoundError when no secrets.toml exists.
        loader = getattr(secrets, "load_if_toml_exists", None)
        if callable(loader) and not loader():
            return base

        key = None
        for name in ("LLM_API_KEY", "GROQ_API_KEY", "OPENAI_API_KEY"):
            value = secrets.get(name)
            if value is not None and str(value).strip():
                key = str(value).strip()
                break
        if not key:
            return base

        model = str(secrets.get("LLM_MODEL") or "").strip() or base.llm_model
        base_url_raw = secrets.get("LLM_BASE_URL")
        base_url = (
            str(base_url_raw).strip()
            if base_url_raw is not None and str(base_url_raw).strip()
            else base.llm_base_url
        )
        return replace(base, llm_api_key=key, llm_model=model, llm_base_url=base_url)
    except Exception:  # noqa: BLE001 — missing/invalid secrets must not crash UI
        return base


def _format_cost(value: float | None) -> str:
    if value is None:
        return "—"
    return f"₹{value:,.0f} for two"


def _format_rating(value: float | None) -> str:
    if value is None:
        return "—"
    return f"{value:.1f}"


def _render_ranked_item(item: dict) -> None:
    rank = item.get("rank", "")
    name = item.get("name") or "Unknown"
    header = f"{rank}. {name}" if rank != "" else name
    st.subheader(header)
    st.write(f"**Cuisine:** {item.get('cuisines') or '—'}")
    st.write(f"**Rating:** {_format_rating(item.get('rating'))}")
    st.write(f"**Estimated cost:** {_format_cost(item.get('cost_for_two'))}")
    reason = item.get("reason") or ""
    st.write("**Explanation:**")
    st.write(reason)  # plain text — never unsafe_allow_html
    url = item.get("url")
    if url:
        st.markdown(f"[View on Zomato]({url})")


def _candidates_table(candidates: list) -> pd.DataFrame:
    rows = []
    for c in candidates:
        data = c.model_dump() if hasattr(c, "model_dump") else dict(c)
        rows.append(
            {
                "Name": data.get("name"),
                "Location": data.get("location"),
                "Cuisine": data.get("cuisines"),
                "Rating": data.get("rating"),
                "Cost for two": data.get("cost_for_two"),
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    st.set_page_config(
        page_title="Bangalore Restaurant Recommendations",
        layout="centered",
    )

    st.title("Bangalore Restaurant Recommendations")
    st.caption(
        "Filter Zomato Bangalore restaurants by your preferences, "
        "then get an AI-ranked shortlist with explanations."
    )

    settings = _settings_with_secrets(get_settings())
    df, load_error = safe_load_cleaned_data()
    if load_error is not None or df is None:
        st.error(
            "Could not load Bangalore restaurant data. "
            "Check your network connection and try refreshing the page.\n\n"
            f"Details: {load_error}"
        )
        return

    locations = unique_locations(df)
    cuisine_options = top_cuisines(df, n=30)

    # Outside the form so "Clear locations" can update without submitting recommend.
    if "selected_locations" not in st.session_state:
        st.session_state.selected_locations = []

    loc_col, clear_col = st.columns([4, 1])
    with loc_col:
        selected_locations = st.multiselect(
            "Locations (Bangalore areas)",
            options=locations if locations else [],
            max_selections=5,
            placeholder="Select up to 5 localities",
            disabled=not locations,
            key="selected_locations",
            help="Pick 1–5 areas. Recommendations include restaurants in any selected area.",
        )
    with clear_col:
        st.write("")  # align with label
        st.write("")
        st.button(
            "Clear locations",
            disabled=not st.session_state.selected_locations,
            on_click=_clear_selected_locations,
        )

    with st.form("preferences_form"):
        budget_label = st.selectbox("Budget", options=list(BUDGET_LABELS.keys()), index=1)
        cuisine_pick = st.selectbox(
            "Cuisine",
            options=cuisine_options if cuisine_options else ["North Indian"],
            index=0,
        )
        cuisine_custom = st.text_input(
            "Or type a cuisine (overrides selection if filled)",
            value="",
            placeholder="e.g. Biryani, Cafe, Chinese",
        )
        min_rating = st.slider("Minimum rating", min_value=3.0, max_value=5.0, value=3.5, step=0.1)
        notes = st.text_area(
            "Additional preferences (optional)",
            value="",
            placeholder="Family-friendly, rooftop, quick service…",
        )
        result_limit = st.number_input(
            "Number of recommendations",
            min_value=1,
            max_value=10,
            value=int(settings.result_limit),
            step=1,
        )
        submitted = st.form_submit_button("Get recommendations", type="primary")

    if not submitted:
        return

    if not locations:
        st.error("Restaurant data failed to load. Check your network and try again.")
        return

    if not selected_locations:
        st.info("Pick at least one locality (up to 5), then click Get recommendations.")
        return

    cuisine = cuisine_custom.strip() or cuisine_pick
    prefs = Preferences(
        locations=list(selected_locations)[:5],
        budget=BUDGET_LABELS[budget_label],
        cuisine=cuisine,
        min_rating=float(min_rating),
        notes=notes.strip(),
        result_limit=int(result_limit),
    )

    with st.spinner("Finding restaurants…"):
        result = recommend(df, prefs, settings)

    if result.status == "missing_api_key":
        st.error(
            result.message
            or (
                "Missing API key. Set LLM_API_KEY (or GROQ_API_KEY) in `.env` locally, "
                "or in Streamlit secrets when deployed."
            )
        )
        st.info(
            "Local: copy `.env.example` → `.env` and add your key. "
            "Cloud: add the same key under App settings → Secrets."
        )
        return

    if result.status == "no_matches":
        st.info(
            result.message
            or "No restaurants matched those filters. Try loosening location, cuisine, budget, or rating."
        )
        return

    if result.status == "llm_error":
        st.warning(
            result.message
            or "Could not get ranked explanations from the LLM. Showing filtered candidates."
        )
        if result.candidates:
            st.subheader("Filtered candidates")
            st.dataframe(_candidates_table(result.candidates), use_container_width=True)
        return

    # status == "ok"
    if result.summary:
        st.markdown("### Summary")
        st.write(result.summary)

    st.markdown("### Recommendations")
    if not result.items:
        st.info("No ranked recommendations to show.")
        return

    for item in result.items:
        with st.container():
            _render_ranked_item(item)
            st.divider()


if __name__ == "__main__":
    main()
