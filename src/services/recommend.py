"""Orchestrate filter → Groq LLM → aligned recommendations."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pandas as pd

from src.config import Settings, get_settings
from src.data.filter import filter_restaurants, to_candidates
from src.llm.client import complete_json
from src.llm.parse import align_recommendations, parse_llm_payload
from src.llm.prompts import build_messages, with_strict_retry
from src.models.schemas import Preferences, RecommendationResult

LLMComplete = Callable[..., str]


def recommend(
    df: pd.DataFrame,
    prefs: Preferences,
    settings: Settings | None = None,
    *,
    llm_complete: LLMComplete | None = None,
) -> RecommendationResult:
    settings = settings or get_settings()
    result_limit = prefs.result_limit or settings.result_limit

    if not settings.llm_api_key:
        return RecommendationResult(
            status="missing_api_key",
            summary=None,
            items=[],
            candidates=[],
            message=(
                "Missing Groq API key. Set LLM_API_KEY or GROQ_API_KEY in .env "
                "(see .env.example)."
            ),
        )

    filtered = filter_restaurants(
        df,
        prefs,
        low_max=settings.budget_low_max,
        medium_max=settings.budget_medium_max,
    )
    if filtered.empty:
        return RecommendationResult(
            status="no_matches",
            summary=None,
            items=[],
            candidates=[],
            message="No restaurants matched those filters. Try loosening location, cuisine, budget, or rating.",
        )

    candidates = to_candidates(filtered, settings.candidate_limit)
    messages = build_messages(prefs, candidates, result_limit)
    complete = llm_complete or _default_complete

    raw, err = _call_and_parse(complete, messages, settings)
    if err is not None:
        retry_messages = with_strict_retry(messages)
        raw, err = _call_and_parse(complete, retry_messages, settings)

    if err is not None or raw is None:
        return RecommendationResult(
            status="llm_error",
            summary=None,
            items=[],
            candidates=candidates,
            message=(
                "Could not get ranked explanations from the LLM. "
                "Showing filtered candidates without AI ranking."
            ),
        )

    summary, items = align_recommendations(raw, candidates, result_limit)
    if not items:
        return RecommendationResult(
            status="llm_error",
            summary=summary or None,
            items=[],
            candidates=candidates,
            message=(
                "The LLM response did not match any candidate restaurants. "
                "Showing filtered candidates without AI ranking."
            ),
        )

    return RecommendationResult(
        status="ok",
        summary=summary,
        items=items,
        candidates=candidates,
        message=None,
    )


def _default_complete(messages: list[dict], **kwargs: Any) -> str:
    settings: Settings = kwargs["settings"]
    assert settings.llm_api_key
    return complete_json(
        messages,
        api_key=settings.llm_api_key,
        model=settings.llm_model,
        base_url=settings.llm_base_url,
    )


def _call_and_parse(
    complete: LLMComplete,
    messages: list[dict],
    settings: Settings,
):
    try:
        raw_text = complete(messages, settings=settings)
        return parse_llm_payload(raw_text), None
    except Exception as exc:  # noqa: BLE001 — convert to orchestrator fallback
        return None, exc
