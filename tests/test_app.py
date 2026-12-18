"""UI helper tests for Streamlit app wiring."""

from __future__ import annotations

import pandas as pd
import pytest

from src.config import Settings


def _base_settings(**overrides) -> Settings:
    data = dict(
        llm_api_key=None,
        llm_model="openai/gpt-oss-20b",
        llm_base_url="https://api.groq.com/openai/v1",
        candidate_limit=20,
        result_limit=5,
        budget_low_max=400,
        budget_medium_max=800,
        hf_dataset_id="ManikaSaini/zomato-restaurant-recommendation",
    )
    data.update(overrides)
    return Settings(**data)


def test_settings_with_secrets_survives_missing_secrets_toml():
    """No secrets.toml must not raise — return env-based settings unchanged."""
    from app import _settings_with_secrets

    base = _base_settings(llm_api_key=None)
    # Reproduce Streamlit's behavior when secrets.toml is absent.
    class BoomSecrets:
        def get(self, *_args, **_kwargs):
            raise FileNotFoundError("No secrets found")

    import app as app_mod

    original = app_mod.st.secrets
    try:
        app_mod.st.secrets = BoomSecrets()
        result = _settings_with_secrets(base)
    finally:
        app_mod.st.secrets = original

    assert result.llm_api_key is None
    assert result is base or result.llm_api_key == base.llm_api_key


def test_safe_load_cleaned_data_returns_error_on_failure(monkeypatch):
    from app import safe_load_cleaned_data

    def boom():
        raise ConnectionError("HF hub unreachable")

    monkeypatch.setattr("app.get_cleaned_data", boom)
    df, err = safe_load_cleaned_data()
    assert df is None
    assert err is not None
    assert "HF hub unreachable" in err


def test_safe_load_cleaned_data_ok(monkeypatch):
    from app import safe_load_cleaned_data

    frame = pd.DataFrame({"location": ["BTM"]})
    monkeypatch.setattr("app.get_cleaned_data", lambda: frame)
    df, err = safe_load_cleaned_data()
    assert err is None
    assert df is not None
    assert list(df["location"]) == ["BTM"]


@pytest.mark.parametrize(
    ("cuisine_pick", "cuisine_custom", "expected"),
    [
        ("North Indian", "", "North Indian"),
        ("North Indian", "   ", "North Indian"),
        ("North Indian", "Biryani", "Biryani"),
        ("North Indian", "  Chinese  ", "Chinese"),
        ("Cafe", "South Indian", "South Indian"),
    ],
)
def test_resolve_cuisine_custom_overrides_dropdown(
    cuisine_pick: str, cuisine_custom: str, expected: str
):
    """Typed cuisine wins when non-empty; otherwise dropdown is used (never both)."""
    from app import resolve_cuisine

    assert resolve_cuisine(cuisine_pick, cuisine_custom) == expected
