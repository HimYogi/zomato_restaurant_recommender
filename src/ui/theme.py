"""Pastel theme injection for Bangalore Bites Streamlit UI."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

_CSS_PATH = Path(__file__).resolve().parent / "bangalore_bites.css"


def apply_theme() -> None:
    """Inject Bangalore Bites fonts and pastel CSS into the Streamlit page.

    Streamlit 1.33+ prefers ``st.html(Path to .css)`` so styles land in the
    event container and are not rendered as visible markdown text.
    """
    st.html(_CSS_PATH)
