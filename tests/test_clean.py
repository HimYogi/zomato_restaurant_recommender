"""Tests for rating/cost parsing and restaurant cleaning."""

import pandas as pd

from src.data.clean import clean_restaurants, fix_mojibake, parse_cost, parse_rating


def test_parse_rating_standard():
    assert parse_rating("4.1/5") == 4.1


def test_parse_rating_new_and_dash_are_none():
    assert parse_rating("NEW") is None
    assert parse_rating("-") is None


def test_parse_cost_strips_commas():
    assert parse_cost("1,200") == 1200.0


def test_fix_mojibake_cafe():
    assert fix_mojibake("CafÃ©") == "Café"
    assert fix_mojibake("Sector 7 Café") == "Sector 7 Café"


def test_fix_mojibake_deeply_nested_sector_7():
    # Real dataset form: UTF-8 misread as Latin-1 repeatedly (5 layers).
    nested = "Sector 7 CafÃ©"
    for _ in range(4):
        nested = nested.encode("utf-8").decode("latin-1")
    assert "Ã" in nested
    assert fix_mojibake(nested) == "Sector 7 Café"


def test_clean_repairs_mojibake_names():
    nested = "Sector 7 CafÃ©"
    for _ in range(4):
        nested = nested.encode("utf-8").decode("latin-1")
    raw = pd.DataFrame(
        [
            {
                "name": nested,
                "address": "1 Main St",
                "location": "Indiranagar",
                "cuisines": "Cafe",
                "rate": "4.2/5",
                "approx_cost(for two people)": "800",
                "url": "https://www.zomato.com/bangalore/sector-7",
            },
            {
                "name": "CafÃ© Down The Alley",
                "address": "2 Main St",
                "location": "Indiranagar",
                "cuisines": "Cafe",
                "rate": "4.0/5",
                "approx_cost(for two people)": "700",
                "url": "https://www.zomato.com/bangalore/cafe-alley",
            },
        ]
    )
    cleaned = clean_restaurants(raw)
    assert cleaned.iloc[0]["name"] == "Sector 7 Café"
    assert cleaned.iloc[1]["name"] == "Café Down The Alley"
    assert cleaned["name"].astype(str).str.contains("Ã").sum() == 0


def test_clean_dedupes_name_address(sample_raw_df):
    cleaned = clean_restaurants(sample_raw_df)
    assert cleaned.duplicated(subset=["name", "address"]).sum() == 0


def test_clean_adds_numeric_columns(sample_raw_df):
    cleaned = clean_restaurants(sample_raw_df)
    assert {"rating_num", "cost_for_two"}.issubset(cleaned.columns)
