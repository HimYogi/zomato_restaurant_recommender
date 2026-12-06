"""Tests for rating/cost parsing and restaurant cleaning."""

from src.data.clean import clean_restaurants, parse_cost, parse_rating


def test_parse_rating_standard():
    assert parse_rating("4.1/5") == 4.1


def test_parse_rating_new_and_dash_are_none():
    assert parse_rating("NEW") is None
    assert parse_rating("-") is None


def test_parse_cost_strips_commas():
    assert parse_cost("1,200") == 1200.0


def test_clean_dedupes_name_address(sample_raw_df):
    cleaned = clean_restaurants(sample_raw_df)
    assert cleaned.duplicated(subset=["name", "address"]).sum() == 0


def test_clean_adds_numeric_columns(sample_raw_df):
    cleaned = clean_restaurants(sample_raw_df)
    assert {"rating_num", "cost_for_two"}.issubset(cleaned.columns)
