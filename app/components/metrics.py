"""Reusable metric and empty-state blocks."""
from __future__ import annotations

from typing import Optional

import streamlit as st


def stat_card(label: str, value: str, help_text: Optional[str] = None) -> None:
    """Render one KPI card."""
    st.markdown(
        f"""
        <div class="dd-card">
          <div class="dd-metric-label">{label}</div>
          <div class="dd-metric-value">{value}</div>
          <div class="dd-note">{help_text or ""}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def stat_row(cards: list) -> None:
    """Render a row of KPI cards. Each entry is (label, value, help_text)."""
    columns = st.columns(len(cards))
    for column, (label, value, help_text) in zip(columns, cards):
        with column:
            stat_card(label, value, help_text)


def empty_state(title: str, body: str, command: Optional[str] = None) -> None:
    """Explain what is missing and how to produce it."""
    st.markdown(f"#### {title}")
    st.markdown(body)
    if command:
        st.code(command, language="bash")


def disclaimer(text: Optional[str] = None) -> None:
    """Standard scientific disclaimer block."""
    st.markdown(
        f"""
        <div class="dd-disclaimer">
          {text or "Model output is a prediction, not an experimentally measured value. "
                    "High predicted activity does not establish safety, selectivity, or clinical "
                    "effectiveness."}
        </div>
        """,
        unsafe_allow_html=True,
    )
