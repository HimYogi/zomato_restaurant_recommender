"""Streamlit UI for Bangalore Bites restaurant recommendations."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pandas as pd
import streamlit as st

from src.config import Settings, get_settings
from src.data.clean import clean_restaurants
from src.data.filter import top_cuisines, unique_locations
from src.data.load import load_raw_dataset
from src.models.schemas import BudgetBand, Preferences
from src.services.recommend import recommend
from src.ui.components import (
    empty_state,
    filter_chip_strip,
    hero,
    info_banner,
    restaurant_card,
    section_title,
    summary_card,
    warning_banner,
)
from src.ui.theme import apply_theme

BUDGET_LABELS: dict[str, BudgetBand] = {
    "Low": "low",
    "Medium": "medium",
    "High": "high",
}


def _clear_selected_locations() -> None:
    """on_click callback — must clear before the multiselect is instantiated."""
    st.session_state.selected_locations = []


def resolve_cuisine(cuisine_pick: str, cuisine_custom: str) -> str:
    """Prefer a non-empty typed cuisine; otherwise use the dropdown selection.

    Typed and dropdown values are never combined.
    """
    custom = cuisine_custom.strip()
    return custom or cuisine_pick


@st.cache_data(show_spinner="Loading Bangalore restaurants…")
def get_cleaned_data() -> pd.DataFrame:
    # Cache version bump when clean_restaurants semantics change (e.g. mojibake repair).
    _clean_cache_version = 3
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
    _mark = Path(__file__).resolve().parent / "src" / "ui" / "assets" / "bangalore_bites_mark.svg"
    st.set_page_config(
        page_title="Bangalore Bites",
        page_icon=str(_mark) if _mark.exists() else "🍽️",
        layout="centered",
    )
    apply_theme()
    hero()

    settings = _settings_with_secrets(get_settings())
    df, load_error = safe_load_cleaned_data()
    if load_error is not None or df is None:
        warning_banner(
            "Could not load Bangalore restaurant data. "
            "Check your network connection and try refreshing the page. "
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
            "Locations",
            options=locations if locations else [],
            max_selections=5,
            placeholder="Select up to 5 localities",
            disabled=not locations,
            key="selected_locations",
            help="Pick 1–5 Bangalore areas. Recommendations include restaurants in any selected area.",
        )
    with clear_col:
        st.write("")  # align with label
        st.write("")
        st.button(
            "Clear",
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
            "Or type a cuisine",
            value="",
            placeholder="e.g. Biryani, Cafe, Chinese",
        )
        min_rating = st.slider("Minimum rating", min_value=3.0, max_value=5.0, value=3.5, step=0.1)
        notes = st.text_area(
            "Additional preferences",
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
        warning_banner("Restaurant data failed to load. Check your network and try again.")
        return

    if not selected_locations:
        info_banner("Pick at least one locality (up to 5), then get recommendations.")
        return

    cuisine = resolve_cuisine(cuisine_pick, cuisine_custom)
    prefs = Preferences(
        locations=list(selected_locations)[:5],
        budget=BUDGET_LABELS[budget_label],
        cuisine=cuisine,
        min_rating=float(min_rating),
        notes=notes.strip(),
        result_limit=int(result_limit),
    )

    filter_chip_strip(
        locations=prefs.locations,
        budget_label=budget_label,
        cuisine=cuisine,
        min_rating=float(min_rating),
    )

    with st.spinner("Finding restaurants…"):
        result = recommend(df, prefs, settings)

    if result.status == "missing_api_key":
        warning_banner(
            result.message
            or (
                "Missing API key. Set LLM_API_KEY (or GROQ_API_KEY) in `.env` locally, "
                "or in Streamlit secrets when deployed."
            )
        )
        info_banner(
            "Local: copy `.env.example` → `.env` and add your key. "
            "Cloud: add the same key under App settings → Secrets."
        )
        return

    if result.status == "no_matches":
        empty_state(
            title="No restaurants matched.",
            body=result.message
            or (
                "Try loosening filters—such as lowering the minimum rating "
                "or adding a nearby locality."
            ),
        )
        return

    if result.status == "llm_error":
        warning_banner(
            result.message
            or "Could not get ranked explanations from the LLM. Showing filtered candidates."
        )
        if result.candidates:
            section_title("Filtered candidates")
            st.dataframe(_candidates_table(result.candidates), use_container_width=True)
        return

    # status == "ok"
    if result.summary:
        summary_card(result.summary)

    section_title("Recommendations")
    if not result.items:
        info_banner("No ranked recommendations to show.")
        return

    for item in result.items:
        restaurant_card(item)


if __name__ == "__main__":
    main()
