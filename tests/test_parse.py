"""Tests for LLM JSON parse and recommendation alignment."""

import pytest

from src.llm.parse import align_recommendations, parse_llm_payload
from src.models.schemas import Candidate, LLMRecommendationPayload, RankedItem


@pytest.fixture
def sample_candidates() -> list[Candidate]:
    return [
        Candidate(
            name="Jalsa",
            location="Banashankari",
            cuisines="North Indian, Mughlai, Chinese",
            rating=4.1,
            cost_for_two=800.0,
            rest_type="Casual Dining",
            dish_liked="Pasta, Dum Biryani",
            online_order="Yes",
            book_table="Yes",
            address="942, 21st Main Road",
            url="https://www.zomato.com/bangalore/jalsa-banashankari",
        ),
        Candidate(
            name="Spice Elephant",
            location="Banashankari",
            cuisines="Chinese, North Indian, Thai",
            rating=4.1,
            cost_for_two=800.0,
            rest_type="Casual Dining",
            dish_liked="Momos",
            online_order="Yes",
            book_table="No",
        ),
    ]


def test_parse_valid_payload():
    raw = '{"summary": "Nice picks", "recommendations": [{"rank": 1, "name": "Jalsa", "reason": "Fits"}]}'
    parsed = parse_llm_payload(raw)
    assert parsed.recommendations[0].name == "Jalsa"


def test_parse_rejects_invalid_json():
    with pytest.raises(Exception):
        parse_llm_payload("not-json")


def test_align_drops_unknown_names(sample_candidates):
    payload = LLMRecommendationPayload(
        summary="x",
        recommendations=[
            RankedItem(rank=1, name="Not Real", reason="nope"),
            RankedItem(rank=2, name=sample_candidates[0].name, reason="yes"),
        ],
    )
    summary, items = align_recommendations(payload, sample_candidates, result_limit=5)
    assert all(i["name"] != "Not Real" for i in items)
    assert items[0]["name"] == sample_candidates[0].name
    assert items[0]["reason"] == "yes"
    assert items[0]["cuisines"] == sample_candidates[0].cuisines
