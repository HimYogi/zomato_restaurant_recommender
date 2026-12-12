"""Prompt builders for Groq / OpenAI-compatible recommendation calls."""

from __future__ import annotations

import json

from src.models.schemas import Candidate, Preferences

SYSTEM_PROMPT = """You are a restaurant recommendation assistant for Bangalore.
Rank and explain restaurants ONLY from the provided candidate list.
Use each restaurant's exact name string — do not invent, rename, or add venues.
Return valid JSON only with this schema:
{
  "summary": "string",
  "recommendations": [
    {"rank": 1, "name": "Exact candidate name", "reason": "Why this fits the preferences"}
  ]
}
Do not include markdown fences or any text outside the JSON object.
"""


def build_messages(
    prefs: Preferences,
    candidates: list[Candidate],
    result_limit: int,
) -> list[dict]:
    payload = {
        "preferences": {
            "locations": prefs.locations,
            "budget": prefs.budget,
            "cuisine": prefs.cuisine,
            "min_rating": prefs.min_rating,
            "notes": prefs.notes,
        },
        "result_limit": result_limit,
        "candidates": [
            c.model_dump(
                include={
                    "name",
                    "location",
                    "cuisines",
                    "rating",
                    "cost_for_two",
                    "rest_type",
                    "dish_liked",
                    "online_order",
                    "book_table",
                }
            )
            for c in candidates
        ],
    }
    user_content = (
        "Given these preferences and candidates, return JSON with a short summary "
        f"and up to {result_limit} ranked recommendations.\n"
        f"{json.dumps(payload, ensure_ascii=True)}"
    )
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]


STRICT_RETRY_NOTE = (
    "Your previous reply was not valid JSON matching the required schema. "
    "Reply again with ONLY a JSON object containing keys summary and recommendations. "
    "Each recommendation must use an exact candidate name."
)


def with_strict_retry(messages: list[dict]) -> list[dict]:
    return [*messages, {"role": "user", "content": STRICT_RETRY_NOTE}]
