"""Filter cleaned restaurants by preferences and trim LLM candidates."""

from __future__ import annotations

import math
from typing import Any

import pandas as pd

from src.models.schemas import BudgetBand, Candidate, Preferences


def budget_cost_range(
    band: BudgetBand,
    low_max: int = 400,
    medium_max: int = 800,
) -> tuple[float | None, float | None]:
    if band == "low":
        return (None, float(low_max))
    if band == "medium":
        return (float(low_max) + 1, float(medium_max))
    return (float(medium_max) + 1, None)


def filter_restaurants(
    df: pd.DataFrame,
    prefs: Preferences,
    *,
    low_max: int = 400,
    medium_max: int = 800,
) -> pd.DataFrame:
    if df.empty:
        return df.copy()

    out = df.copy()
    locs = {loc.strip().lower() for loc in prefs.locations if loc and str(loc).strip()}
    if not locs:
        return out.iloc[0:0].copy()
    location_col = out["location"].fillna("").astype(str).str.strip().str.lower()
    out = out[location_col.isin(locs)]

    cuisine = prefs.cuisine.strip().lower()
    if cuisine:
        out = out[out["cuisines"].fillna("").astype(str).str.lower().str.contains(cuisine, regex=False)]

    out = out[out["rating_num"].notna() & (out["rating_num"] >= prefs.min_rating)]

    low, high = budget_cost_range(prefs.budget, low_max=low_max, medium_max=medium_max)
    out = out[out["cost_for_two"].notna()]
    if low is not None:
        out = out[out["cost_for_two"] >= low]
    if high is not None:
        out = out[out["cost_for_two"] <= high]

    return out.reset_index(drop=True)


def _optional_str(value: Any) -> str | None:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    text = str(value).strip()
    return text or None


def to_candidates(df: pd.DataFrame, limit: int) -> list[Candidate]:
    if df.empty or limit <= 0:
        return []

    ranked = df.copy()
    ranked["_rating_sort"] = ranked["rating_num"].fillna(-1.0)
    ranked["_votes_sort"] = ranked["votes"].fillna(0) if "votes" in ranked.columns else 0
    ranked = ranked.sort_values(
        by=["_rating_sort", "_votes_sort"],
        ascending=[False, False],
    ).head(limit)

    candidates: list[Candidate] = []
    for _, row in ranked.iterrows():
        candidates.append(
            Candidate(
                name=str(row["name"]).strip(),
                location=str(row.get("location") or "").strip(),
                cuisines=str(row.get("cuisines") or "").strip(),
                rating=None if pd.isna(row.get("rating_num")) else float(row["rating_num"]),
                cost_for_two=None
                if pd.isna(row.get("cost_for_two"))
                else float(row["cost_for_two"]),
                rest_type=_optional_str(row.get("rest_type")),
                dish_liked=_optional_str(row.get("dish_liked")),
                online_order=_optional_str(row.get("online_order")),
                book_table=_optional_str(row.get("book_table")),
                address=_optional_str(row.get("address")),
                url=_optional_str(row.get("url")),
            )
        )
    return candidates


def unique_locations(df: pd.DataFrame) -> list[str]:
    if df.empty or "location" not in df.columns:
        return []
    locs = (
        df["location"]
        .dropna()
        .astype(str)
        .str.strip()
        .loc[lambda s: s != ""]
        .drop_duplicates()
        .sort_values()
    )
    return locs.tolist()


def top_cuisines(df: pd.DataFrame, n: int = 30) -> list[str]:
    if df.empty or "cuisines" not in df.columns or n <= 0:
        return []
    counts: dict[str, int] = {}
    for raw in df["cuisines"].dropna().astype(str):
        for part in raw.split(","):
            cuisine = part.strip()
            if cuisine:
                counts[cuisine] = counts.get(cuisine, 0) + 1
    ordered = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0].lower()))
    return [name for name, _ in ordered[:n]]
