"""Shared sidebar: brand block and live model status."""
from __future__ import annotations

import streamlit as st

from app.services import model_service

BRAND_CSS = """
<style>
:root {
  --dd-navy: #0b1f33;
  --dd-navy-soft: #14304d;
  --dd-teal: #14b8a6;
  --dd-blue: #7dd3fc;
  --dd-muted: #94a3b8;
}
.dd-brand { padding: 0.4rem 0 0.9rem 0; }
.dd-brand-title {
  font-size: 1.28rem; font-weight: 800; letter-spacing: .06em;
  color: var(--dd-navy); margin: 0;
}
.dd-brand-sub {
  font-size: .74rem; color: var(--dd-muted); margin-top: .2rem; line-height: 1.35;
}
.dd-badge {
  display: inline-block; padding: .18rem .55rem; border-radius: 999px;
  font-size: .7rem; font-weight: 600; letter-spacing: .02em;
}
.dd-badge-ok { background: rgba(20,184,166,.14); color: #0f766e; }
.dd-badge-warn { background: rgba(220,38,38,.12); color: #b91c1c; }
.dd-card {
  border: 1px solid rgba(148,163,184,.28); border-radius: 12px;
  padding: .9rem 1rem; background: #ffffff;
}
.dd-metric-label { font-size: .74rem; color: var(--dd-muted); text-transform: uppercase; letter-spacing: .06em; }
.dd-metric-value { font-size: 1.6rem; font-weight: 700; color: var(--dd-navy); line-height: 1.1; }
.dd-note { font-size: .78rem; color: #64748b; line-height: 1.5; }
.dd-disclaimer {
  border-left: 3px solid var(--dd-teal); background: rgba(20,184,166,.07);
  padding: .65rem .85rem; border-radius: 6px; font-size: .82rem; color: #0f172a;
}
</style>
"""


def inject_theme() -> None:
    """Apply the shared stylesheet once per page."""
    st.markdown(BRAND_CSS, unsafe_allow_html=True)


def render_sidebar() -> None:
    """Draw the sidebar brand block and the current model status."""
    with st.sidebar:
        st.markdown(
            """
            <div class="dd-brand">
              <p class="dd-brand-title">DRUG DISCOVERY AI</p>
              <p class="dd-brand-sub">Machine Learning-Based Compound Bioactivity Prediction Platform</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.divider()

        if model_service.is_available():
            st.markdown(
                '<span class="dd-badge dd-badge-ok">Model loaded</span>',
                unsafe_allow_html=True,
            )
            try:
                info = model_service.load_bundle().info
                st.caption(f"{info.algorithm} · {info.target_chembl_id}")
                st.caption(f"Morgan r={info.radius}, {info.n_bits} bits")
            except model_service.ModelNotAvailable as exc:
                st.warning(exc.message, icon="⚠️")
        else:
            st.markdown(
                '<span class="dd-badge dd-badge-warn">No model artifact</span>',
                unsafe_allow_html=True,
            )
            st.caption("Train the model to enable predictions.")

        st.divider()
        st.markdown(
            '<p class="dd-note">Predictions are research prioritisation signals, not experimental '
            'measurements. Only a wet-lab assay establishes activity.</p>',
            unsafe_allow_html=True,
        )


def require_model():
    """Load the model or stop the page with an actionable message.

    Returns:
        The loaded ModelBundle.
    """
    try:
        return model_service.load_bundle()
    except model_service.ModelNotAvailable as exc:
        st.error(exc.message, icon="🚫")
        st.info(f"**How to fix it:** {exc.remedy}")
        st.code("python -m src.training.train_model", language="bash")
        st.stop()
