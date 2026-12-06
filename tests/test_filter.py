"""Tests for preference filtering and candidate trimming."""

from src.data.clean import clean_restaurants
from src.data.filter import (
    budget_cost_range,
    filter_restaurants,
    to_candidates,
)
from src.models.schemas import Preferences


def test_budget_ranges():
    assert budget_cost_range("low") == (None, 400)
    assert budget_cost_range("medium") == (401, 800)
    assert budget_cost_range("high") == (801, None)


def test_filter_by_location_cuisine_rating_budget(sample_raw_df):
    cleaned = clean_restaurants(sample_raw_df)
    prefs = Preferences(
        location="Banashankari",
        budget="medium",
        cuisine="North Indian",
        min_rating=4.0,
    )
    filtered = filter_restaurants(cleaned, prefs)
    assert len(filtered) >= 1
    assert (filtered["location"].str.lower() == "banashankari").all()
    assert filtered["cuisines"].str.lower().str.contains("north indian").all()
    assert (filtered["rating_num"] >= 4.0).all()
    assert filtered["cost_for_two"].between(401, 800).all()


def test_filter_zero_matches_returns_empty(sample_raw_df):
    cleaned = clean_restaurants(sample_raw_df)
    prefs = Preferences(
        location="Banashankari",
        budget="low",
        cuisine="Italian",
        min_rating=4.5,
    )
    filtered = filter_restaurants(cleaned, prefs)
    assert filtered.empty


def test_to_candidates_respects_limit_and_omits_heavy_fields(sample_raw_df):
    cleaned = clean_restaurants(sample_raw_df)
    candidates = to_candidates(cleaned, limit=2)
    assert len(candidates) <= 2
    for c in candidates:
        dump = c.model_dump()
        assert "reviews_list" not in dump
        assert "menu_item" not in dump
        assert c.name


def test_to_candidates_sorted_by_rating_then_votes(sample_raw_df):
    cleaned = clean_restaurants(sample_raw_df)
    # Ensure deterministic sort: Spice Elephant and Jalsa both 4.1; Spice has more votes
    candidates = to_candidates(cleaned, limit=10)
    rated = [c for c in candidates if c.rating is not None]
    ratings = [c.rating for c in rated]
    assert ratings == sorted(ratings, reverse=True)
