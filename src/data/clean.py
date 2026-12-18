"""Normalize and deduplicate raw Zomato restaurant rows."""

from __future__ import annotations

import math
import re
from typing import Any

import pandas as pd

_KEEP_COLUMNS = [
    "name",
    "address",
    "location",
    "listed_in(city)",
    "cuisines",
    "rate",
    "votes",
    "approx_cost(for two people)",
    "rest_type",
    "listed_in(type)",
    "dish_liked",
    "online_order",
    "book_table",
    "url",
    "rating_num",
    "cost_for_two",
]

_RATING_RE = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*/\s*5\s*$")


def parse_rating(value: object) -> float | None:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    text = str(value).strip()
    if not text or text.upper() == "NEW" or text == "-":
        return None
    match = _RATING_RE.match(text)
    if not match:
        return None
    return float(match.group(1))


def parse_cost(value: object) -> float | None:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    text = str(value).strip().replace(",", "")
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def _as_optional_str(value: Any) -> str | None:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    text = str(value).strip()
    return text or None


def fix_mojibake(text: str) -> str:
    """Repair common UTF-8→Latin-1 mojibake (e.g. ``CafÃ©`` → ``Café``).

    Applies the latin-1/utf-8 round-trip repeatedly for multiply-encoded strings
    (some Zomato names are nested 5+ layers deep). Stops when markers are gone,
    repair no longer changes the text, or a round-trip is not valid.
    """
    if not text:
        return text
    current = text
    # Deep nests in this dataset need more than 4 passes (e.g. Sector 7 Café).
    for _ in range(16):
        if "Ã" not in current and "Â" not in current:
            break
        try:
            repaired = current.encode("latin-1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            break
        if repaired == current:
            break
        current = repaired
    return current


def clean_restaurants(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df.copy()

    out = df.copy()
    out["rating_num"] = out["rate"].map(parse_rating) if "rate" in out.columns else None
    cost_col = "approx_cost(for two people)"
    out["cost_for_two"] = out[cost_col].map(parse_cost) if cost_col in out.columns else None

    if "name" in out.columns:
        out = out[out["name"].notna()]
        out = out[out["name"].astype(str).str.strip() != ""]
        out["name"] = out["name"].astype(str).map(lambda v: fix_mojibake(v.strip()))
    else:
        return out.iloc[0:0].copy()

    if "cuisines" in out.columns:
        out["cuisines"] = out["cuisines"].fillna("").map(lambda v: str(v).strip())

    if "address" not in out.columns:
        out["address"] = None

    # Prefer name+address; if address missing, fall back to url for identity.
    out["_dedupe_key"] = out.apply(
        lambda row: (
            str(row.get("name") or "").strip().lower(),
            str(row.get("address") or "").strip().lower()
            or str(row.get("url") or "").strip().lower(),
        ),
        axis=1,
    )
    out = out.drop_duplicates(subset=["_dedupe_key"], keep="first")
    out = out.drop(columns=["_dedupe_key"])

    keep = [c for c in _KEEP_COLUMNS if c in out.columns]
    return out.loc[:, keep].reset_index(drop=True)
