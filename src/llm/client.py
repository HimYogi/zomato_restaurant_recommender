"""OpenAI-compatible chat client (Groq by default)."""

from __future__ import annotations

from openai import OpenAI

DEFAULT_GROQ_BASE_URL = "https://api.groq.com/openai/v1"


def complete_json(
    messages: list[dict],
    *,
    api_key: str,
    model: str,
    base_url: str | None = None,
) -> str:
    client = OpenAI(
        api_key=api_key,
        base_url=base_url or DEFAULT_GROQ_BASE_URL,
    )
    response = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=0.2,
        response_format={"type": "json_object"},
    )
    content = response.choices[0].message.content
    if not content:
        raise ValueError("LLM returned empty content")
    return content
