"""Batch screening from an uploaded CSV."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from app.components import metrics, sidebar
from app.services import screening_service

sidebar.inject_theme()
sidebar.render_sidebar()

st.title("Batch compound screening")
st.caption("Upload a CSV with a SMILES column. Every structure is validated, scored and ranked.")

bundle = sidebar.require_model()

st.download_button(
    "Download a template CSV",
    data="compound_id,smiles\nC001,CCO\nC002,c1ccccc1\n",
    file_name="screening_template.csv",
    mime="text/csv",
)

uploaded = st.file_uploader("CSV file", type=["csv"], help="Must contain a column named SMILES.")

if uploaded is None:
    metrics.empty_state(
        "No file uploaded yet",
        "The file needs a `SMILES` column. A `compound_id` or `name` column is used as the "
        "identifier when present; otherwise rows are labelled C0001, C0002, and so on.",
    )
    st.stop()

raw = uploaded.getvalue()

try:
    frame = screening_service.read_upload(raw)
    smiles_column, id_column = screening_service.resolve_columns(frame)
except screening_service.ScreeningError as exc:
    st.error(str(exc))
    st.stop()

st.write(f"Loaded **{len(frame):,} rows**. SMILES column: `{smiles_column}`. "
         f"Identifier column: `{id_column or 'generated'}`.")
with st.expander("Preview the uploaded file"):
    st.dataframe(frame.head(20), width="stretch")

if st.button("Run screening", type="primary"):
    progress_bar = st.progress(0.0, text="Starting...")

    def update(fraction: float) -> None:
        progress_bar.progress(min(fraction, 1.0), text=f"Screening... {fraction:.0%}")

    try:
        with st.spinner("Validating structures and scoring compounds..."):
            outcome = screening_service.screen_dataframe(frame, bundle, progress=update)
    except ValueError as exc:
        st.error(str(exc))
        st.stop()

    progress_bar.empty()
    st.session_state["last_results"] = outcome.frame
    st.success(
        f"Screened {outcome.n_total:,} compounds: {outcome.n_valid:,} valid, "
        f"{outcome.n_invalid:,} invalid.",
        icon="✅",
    )

results = st.session_state.get("last_results")
if results is None:
    st.stop()

st.divider()
st.subheader("Results")

valid = results[results["validation_status"] == "valid"]
metrics.stat_row(
    [
        ("Compounds", f"{len(results):,}", "rows processed"),
        ("Predicted active", f"{int((valid['predicted_class'] == 'Active').sum()):,}", "above threshold"),
        ("Predicted inactive", f"{int((valid['predicted_class'] == 'Inactive').sum()):,}", "below threshold"),
        ("Invalid", f"{len(results) - len(valid):,}", "rejected by RDKit"),
    ]
)

st.write("")
left, right = st.columns([1, 2])
with left:
    only_active = st.checkbox("Show predicted active only", value=False)
with right:
    minimum = st.slider("Minimum predicted probability", 0.0, 1.0, 0.0, 0.05)

view = results.copy()
if only_active:
    view = view[view["predicted_class"] == "Active"]
view = view[view["activity_probability"].fillna(-1) >= minimum]

st.dataframe(view, width="stretch", hide_index=True)
st.download_button(
    "Export results as CSV",
    data=screening_service.to_csv_bytes(view),
    file_name="screening_results.csv",
    mime="text/csv",
)

invalid = results[results["validation_status"] == "invalid"]
if not invalid.empty:
    with st.expander(f"Invalid structures ({len(invalid)})"):
        st.dataframe(invalid[["compound_id", "smiles", "error"]], width="stretch", hide_index=True)

metrics.disclaimer()
