"""Safe HTML UI fragments for Bangalore Bites."""

from __future__ import annotations

import base64
from html import escape
from pathlib import Path
from typing import Sequence

import streamlit as st

_ASSETS = Path(__file__).resolve().parent / "assets"
_BANNER_SVG = _ASSETS / "bangalore_bites_banner.svg"


def _banner_data_uri() -> str:
    """Wide doodle banner (variant 1b) as a data URI.

    Streamlit's ``st.html`` sanitizer strips raw ``<svg>`` trees, so we embed
    the banner as an ``<img>`` instead. Not cached so SVG asset edits hot-reload.
    """
    raw = _BANNER_SVG.read_bytes()
    return "data:image/svg+xml;base64," + base64.b64encode(raw).decode("ascii")


def _html(html: str) -> None:
    """Render trusted, pre-escaped HTML fragments (Streamlit 1.33+)."""
    st.html(html)


def hero(
    tagline: str = "Find your next favorite table in the city",
) -> None:
    _html(
        f'<header class="bb-hero bb-hero-logo">'
        f'<div class="bb-hero-logo-frame">'
        f'<img src="{_banner_data_uri()}" alt="Bangalore Bites" width="1200" height="400"/>'
        f"</div>"
        f"<p>{escape(tagline)}</p>"
        f"</header>"
    )


def info_banner(message: str) -> None:
    _html(
        f'<div class="bb-banner bb-banner-info" role="status">'
        f'<span class="bb-banner-icon" aria-hidden="true">ℹ</span>'
        f"<div>{escape(message)}</div>"
        f"</div>"
    )


def warning_banner(message: str) -> None:
    _html(
        f'<div class="bb-banner bb-banner-warning" role="alert">'
        f'<span class="bb-banner-icon" aria-hidden="true">⚠</span>'
        f"<div>{escape(message)}</div>"
        f"</div>"
    )


def filter_chip_strip(
    *,
    locations: Sequence[str],
    budget_label: str,
    cuisine: str,
    min_rating: float,
) -> None:
    chips: list[str] = [
        '<span class="bb-filter-brand">Bangalore Bites</span>',
    ]
    for loc in locations:
        chips.append(
            f'<span class="bb-chip bb-chip-primary">{escape(loc)}</span>'
        )
    chips.append(
        f'<span class="bb-chip bb-chip-peach">{escape(budget_label)}</span>'
    )
    chips.append(
        f'<span class="bb-chip bb-chip-mint">{escape(cuisine)}</span>'
    )
    chips.append(
        f'<span class="bb-chip bb-chip-sage">★ {escape(f"{min_rating:.1f}")}+</span>'
    )
    _html(f'<div class="bb-filter-strip">{"".join(chips)}</div>')


def summary_card(summary: str) -> None:
    _html(
        f'<article class="bb-summary">'
        f'<p class="bb-summary-title">✦ Summary</p>'
        f"<p>{escape(summary)}</p>"
        f"</article>"
    )


def _cuisine_chips(cuisines: str | None) -> str:
    if not cuisines or not str(cuisines).strip():
        return ""
    parts = [p.strip() for p in str(cuisines).split(",") if p.strip()]
    if not parts:
        return ""
    styles = ("bb-chip-mint", "bb-chip-primary", "bb-chip-peach")
    chips = []
    for i, part in enumerate(parts[:6]):
        style = styles[i % len(styles)]
        chips.append(f'<span class="bb-chip {style}">{escape(part)}</span>')
    return f'<div class="bb-cuisine-row">{"".join(chips)}</div>'


def _format_cost(value: float | None) -> str:
    if value is None:
        return "—"
    return f"₹{value:,.0f} for two"


def _format_rating(value: float | None) -> str:
    if value is None:
        return "—"
    return f"{value:.1f}"


def restaurant_card(item: dict) -> None:
    rank = item.get("rank", "")
    name = item.get("name") or "Unknown"
    location = item.get("location") or ""
    cost = _format_cost(item.get("cost_for_two"))
    rating = _format_rating(item.get("rating"))
    reason = item.get("reason") or ""
    url = item.get("url")

    meta_bits = [b for b in (location, cost) if b and b != "—"]
    meta = " · ".join(meta_bits) if meta_bits else "—"

    rank_html = (
        f'<span class="bb-rank">{escape(str(rank))}</span>'
        if rank != "" and rank is not None
        else ""
    )

    safe_name = escape(str(name))
    # Card HTML via st.html — do not put <a> tags here; Streamlit sanitizes them away.
    # title= shows the full name on hover when CSS ellipsis truncates the visible text.
    _html(
        f'<article class="bb-card">'
        f'<header class="bb-card-header">'
        f'<div class="bb-card-title-row">'
        f"{rank_html}"
        f'<div class="bb-card-title-text">'
        f'<h3 class="bb-card-name" title="{safe_name}">{safe_name}</h3>'
        f'<p class="bb-card-meta" title="{escape(meta)}">{escape(meta)}</p>'
        f"</div></div>"
        f'<span class="bb-rating">★ {escape(rating)}</span>'
        f"</header>"
        f"{_cuisine_chips(item.get('cuisines'))}"
        f'<div class="bb-why">'
        f'<p class="bb-why-label">Why this fits</p>'
        f"<p>{escape(reason) if reason else '—'}</p>"
        f"</div>"
        f"</article>"
    )

    if url and str(url).strip():
        st.link_button(
            "View on Zomato ↗",
            str(url).strip(),
            type="secondary",
            use_container_width=False,
        )


def empty_state(
    title: str = "No restaurants matched.",
    body: str = (
        "Try loosening filters—such as lowering the minimum rating "
        "or adding a nearby locality."
    ),
) -> None:
    svg = (
        '<svg width="96" height="96" viewBox="0 0 120 120" fill="none" aria-hidden="true">'
        '<circle cx="60" cy="60" r="44" fill="#FFFAF8" stroke="#EDE4E1" stroke-width="2"/>'
        '<circle cx="60" cy="60" r="30" fill="none" stroke="#F7A8A0" stroke-width="2" '
        'stroke-dasharray="5 5"/>'
        '<path d="M46 72C46 54 60 40 78 40C78 58 64 72 46 72Z" '
        'fill="#EFF9F5" stroke="#294D43" stroke-width="1.75" stroke-linejoin="round"/>'
        '<path d="M46 72L68 50" stroke="#294D43" stroke-width="1.5" stroke-linecap="round"/>'
        "</svg>"
    )
    _html(
        f'<section class="bb-empty">'
        f'<div class="bb-empty-illu">{svg}</div>'
        f"<h2>{escape(title)}</h2>"
        f"<p>{escape(body)}</p>"
        f"</section>"
    )


def section_title(text: str) -> None:
    _html(f'<h2 class="bb-section-title">{escape(text)}</h2>')
