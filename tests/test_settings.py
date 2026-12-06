"""Smoke tests for settings and schema imports."""

from src.config import get_settings
from src.models.schemas import Candidate, Preferences, RecommendationResult


def test_get_settings_defaults(monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("LLM_MODEL", raising=False)
    monkeypatch.delenv("LLM_BASE_URL", raising=False)
    monkeypatch.delenv("CANDIDATE_LIMIT", raising=False)
    monkeypatch.delenv("RESULT_LIMIT", raising=False)
    monkeypatch.delenv("BUDGET_LOW_MAX", raising=False)
    monkeypatch.delenv("BUDGET_MEDIUM_MAX", raising=False)
    monkeypatch.delenv("HF_DATASET_ID", raising=False)

    settings = get_settings()
    assert settings.llm_api_key is None
    assert settings.llm_model == "llama-3.3-70b-versatile"
    assert settings.llm_base_url == "https://api.groq.com/openai/v1"
    assert settings.candidate_limit == 20
    assert settings.result_limit == 5
    assert settings.budget_low_max == 400
    assert settings.budget_medium_max == 800
    assert settings.hf_dataset_id == "ManikaSaini/zomato-restaurant-recommendation"


def test_preferences_and_candidate_schemas():
    prefs = Preferences(
        location="Banashankari",
        budget="medium",
        cuisine="North Indian",
        min_rating=3.5,
    )
    assert prefs.notes == ""
    assert prefs.result_limit == 5

    candidate = Candidate(
        name="Jalsa",
        location="Banashankari",
        cuisines="North Indian",
        rating=4.1,
        cost_for_two=800.0,
        rest_type="Casual Dining",
        dish_liked="Pasta",
        online_order="Yes",
        book_table="Yes",
    )
    result = RecommendationResult(
        status="ok",
        summary="Nice picks",
        items=[{"rank": 1, "name": "Jalsa", "reason": "Fits"}],
        candidates=[candidate],
    )
    assert result.status == "ok"
    assert result.candidates[0].name == "Jalsa"
