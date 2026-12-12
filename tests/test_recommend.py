"""Tests for recommendation orchestrator (fake LLM, no network)."""

from __future__ import annotations

from src.config import Settings
from src.data.clean import clean_restaurants
from src.models.schemas import Preferences
from src.services.recommend import recommend


def _settings(**overrides) -> Settings:
    base = dict(
        llm_api_key="test-key",
        llm_model="openai/gpt-oss-20b",
        llm_base_url="https://api.groq.com/openai/v1",
        candidate_limit=20,
        result_limit=5,
        budget_low_max=400,
        budget_medium_max=800,
        hf_dataset_id="ManikaSaini/zomato-restaurant-recommendation",
    )
    base.update(overrides)
    return Settings(**base)


def test_missing_api_key(sample_raw_df):
    cleaned = clean_restaurants(sample_raw_df)
    prefs = Preferences(
        locations=["Banashankari"],
        budget="medium",
        cuisine="North Indian",
        min_rating=3.5,
    )
    called = {"n": 0}

    def fake_llm(messages, **kwargs):
        called["n"] += 1
        return "{}"

    result = recommend(
        cleaned,
        prefs,
        _settings(llm_api_key=None),
        llm_complete=fake_llm,
    )
    assert result.status == "missing_api_key"
    assert called["n"] == 0
    assert result.message


def test_no_matches_skips_llm(sample_raw_df):
    cleaned = clean_restaurants(sample_raw_df)
    prefs = Preferences(
        locations=["Banashankari"],
        budget="low",
        cuisine="Italian",
        min_rating=4.5,
    )
    called = {"n": 0}

    def fake_llm(messages, **kwargs):
        called["n"] += 1
        return "{}"

    result = recommend(cleaned, prefs, _settings(), llm_complete=fake_llm)
    assert result.status == "no_matches"
    assert called["n"] == 0


def test_ok_path_merges_reasons(sample_raw_df):
    cleaned = clean_restaurants(sample_raw_df)
    prefs = Preferences(
        locations=["Banashankari"],
        budget="medium",
        cuisine="North Indian",
        min_rating=4.0,
    )

    def fake_llm(messages, **kwargs):
        return (
            '{"summary": "Great Banashankari picks",'
            ' "recommendations": [{"rank": 1, "name": "Jalsa", "reason": "Strong North Indian fit"}]}'
        )

    result = recommend(cleaned, prefs, _settings(), llm_complete=fake_llm)
    assert result.status == "ok"
    assert result.summary == "Great Banashankari picks"
    assert result.items
    assert result.items[0]["name"] == "Jalsa"
    assert result.items[0]["reason"] == "Strong North Indian fit"
    assert "cuisines" in result.items[0]


def test_llm_error_returns_candidates_fallback(sample_raw_df):
    cleaned = clean_restaurants(sample_raw_df)
    prefs = Preferences(
        locations=["Banashankari"],
        budget="medium",
        cuisine="North Indian",
        min_rating=4.0,
    )
    calls = {"n": 0}

    def fake_llm(messages, **kwargs):
        calls["n"] += 1
        return "not-json"

    result = recommend(cleaned, prefs, _settings(), llm_complete=fake_llm)
    assert result.status == "llm_error"
    assert calls["n"] == 2  # initial + one retry
    assert result.candidates
    assert result.message
