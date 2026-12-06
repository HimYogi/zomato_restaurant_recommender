"""Application settings loaded from environment / .env."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()

DEFAULT_LLM_MODEL = "llama-3.3-70b-versatile"
DEFAULT_LLM_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_HF_DATASET_ID = "ManikaSaini/zomato-restaurant-recommendation"


@dataclass(frozen=True)
class Settings:
    llm_api_key: str | None
    llm_model: str
    llm_base_url: str | None
    candidate_limit: int
    result_limit: int
    budget_low_max: int
    budget_medium_max: int
    hf_dataset_id: str


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return int(raw)


def _resolve_api_key() -> str | None:
    # Prefer project key names; also accept Groq's common env var.
    for name in ("LLM_API_KEY", "GROQ_API_KEY", "OPENAI_API_KEY"):
        value = os.getenv(name)
        if value is not None and value.strip():
            return value.strip()
    return None


def get_settings() -> Settings:
    base_url = os.getenv("LLM_BASE_URL")
    if base_url is None:
        base_url = DEFAULT_LLM_BASE_URL
    else:
        base_url = base_url.strip() or DEFAULT_LLM_BASE_URL

    model = os.getenv("LLM_MODEL")
    if model is None or not model.strip():
        model = DEFAULT_LLM_MODEL
    else:
        model = model.strip()

    dataset = os.getenv("HF_DATASET_ID")
    if dataset is None or not dataset.strip():
        dataset = DEFAULT_HF_DATASET_ID
    else:
        dataset = dataset.strip()

    return Settings(
        llm_api_key=_resolve_api_key(),
        llm_model=model,
        llm_base_url=base_url,
        candidate_limit=_env_int("CANDIDATE_LIMIT", 20),
        result_limit=_env_int("RESULT_LIMIT", 5),
        budget_low_max=_env_int("BUDGET_LOW_MAX", 400),
        budget_medium_max=_env_int("BUDGET_MEDIUM_MAX", 800),
        hf_dataset_id=dataset,
    )
