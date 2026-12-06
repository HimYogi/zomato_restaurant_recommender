"""Parse and align LLM recommendation JSON against candidates."""

from __future__ import annotations

import json

from src.models.schemas import Candidate, LLMRecommendationPayload


def parse_llm_payload(raw: str) -> LLMRecommendationPayload:
    data = json.loads(raw)
    return LLMRecommendationPayload.model_validate(data)


def align_recommendations(
    payload: LLMRecommendationPayload,
    candidates: list[Candidate],
    result_limit: int,
) -> tuple[str, list[dict]]:
    by_name = {c.name: c for c in candidates}
    ranked = sorted(payload.recommendations, key=lambda item: item.rank)

    items: list[dict] = []
    seen: set[str] = set()
    for item in ranked:
        if item.name not in by_name or item.name in seen:
            continue
        seen.add(item.name)
        candidate = by_name[item.name]
        merged = candidate.model_dump()
        merged["rank"] = item.rank
        merged["reason"] = item.reason
        items.append(merged)
        if len(items) >= result_limit:
            break

    return payload.summary, items
