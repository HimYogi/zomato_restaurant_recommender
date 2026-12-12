"""DTOs for preferences, candidates, and recommendation responses."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

BudgetBand = Literal["low", "medium", "high"]
RecommendStatus = Literal["ok", "no_matches", "llm_error", "missing_api_key"]


class Preferences(BaseModel):
    locations: list[str]
    budget: BudgetBand
    cuisine: str
    min_rating: float
    notes: str = ""
    result_limit: int = 5


class Candidate(BaseModel):
    name: str
    location: str
    cuisines: str
    rating: float | None
    cost_for_two: float | None
    rest_type: str | None
    dish_liked: str | None
    online_order: str | None
    book_table: str | None
    address: str | None = None
    url: str | None = None


class RankedItem(BaseModel):
    rank: int
    name: str
    reason: str


class LLMRecommendationPayload(BaseModel):
    summary: str
    recommendations: list[RankedItem]


class RecommendationResult(BaseModel):
    status: RecommendStatus
    summary: str | None
    items: list[dict[str, Any]] = Field(default_factory=list)
    candidates: list[Candidate] = Field(default_factory=list)
    message: str | None = None
