"""Home dashboard: dataset statistics, model status and the current session summary."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
import streamlit as st

from app.components import charts, metrics, sidebar
from app.services import model_service

sidebar.inject_theme()
sidebar.render_sidebar()

st.title("Dashboard")
st.caption("Everything below is read from the project's own artifacts. Nothing is simulated.")

stats = model_service.dataset_stats()
bundle = None
try:
    bundle = model_service.load_bundle()
except model_service.ModelNotAvailable:
    bundle = None

predictions = st.session_state.get("last_results")

# ---------------------------------------------------------------- KPI row
if stats:
    metrics.stat_row(
        [
            ("Compounds in dataset", f"{stats['n_compounds']:,}", "unique structures after cleaning"),
            ("Active", f"{stats['n_active']:,}", f"{stats['active_fraction']:.1%} of the dataset"),
            ("Inactive", f"{stats['n_inactive']:,}", f"{1 - stats['active_fraction']:.1%} of the dataset"),
            ("Model", bundle.info.algorithm if bundle else "not trained",
             bundle.info.target_chembl_id if bundle else "run training first"),
        ]
    )
else:
    metrics.stat_row(
        [
            ("Compounds in dataset", "—", "dataset not built"),
            ("Active", "—", "dataset not built"),
            ("Inactive", "—", "dataset not built"),
            ("Model", bundle.info.algorithm if bundle else "not trained",
             bundle.info.target_chembl_id if bundle else "run training first"),
        ]
    )

st.write("")

left, right = st.columns([1, 1])

with left:
    if stats:
        st.plotly_chart(
            charts.class_distribution(stats["n_active"], stats["n_inactive"]),
            width="stretch",
        )
    else:
        metrics.empty_state(
            "No cleaned dataset found",
            "The dashboard reads `data/processed/chembl_egfr_clean.csv`. It is not on disk yet, so "
            "there are no real statistics to show. Build it with the commands below.",
            "python -m src.data_collection.download_data\npython -m src.preprocessing.clean_data",
        )

with right:
    if bundle:
        info = bundle.info
        st.subheader("Current model")
        st.markdown(
            f"""
            - **Algorithm:** {info.algorithm}
            - **Target:** {info.target_name} (`{info.target_chembl_id}`)
            - **Fingerprint:** {info.fingerprint}, radius {info.radius}, {info.n_bits} bits
            - **Decision threshold:** {info.decision_threshold:.2f}
            - **Trained:** {info.trained_at or "not recorded"}
            """
        )
        if bundle.metrics:
            test = bundle.metrics["test_metrics"]
            metrics.stat_row(
                [
                    ("ROC-AUC", f"{test['roc_auc']:.3f}", "test set"),
                    ("PR-AUC", f"{test['pr_auc']:.3f}", "test set"),
                    ("F1", f"{test['f1']:.3f}", "test set"),
                ]
            )
        else:
            st.info("No evaluation metrics on disk yet. Run the training phase to produce them.")
    else:
        metrics.empty_state(
            "No trained model",
            "Prediction pages stay disabled until a model artifact exists. Create one with:",
            "python -m src.training.train_model",
        )

st.divider()

# ------------------------------------------------------- session summary
st.subheader("This session")
if predictions is None or predictions.empty:
    st.info(
        "Nothing screened yet in this session. Run a prediction from **Single Prediction** or "
        "**Batch Screening** and the summary appears here."
    )
else:
    valid = predictions[predictions["validation_status"] == "valid"]
    n_active = int((valid["predicted_class"] == "Active").sum())
    n_inactive = int((valid["predicted_class"] == "Inactive").sum())
    metrics.stat_row(
        [
            ("Compounds screened", f"{len(predictions):,}", "in this session"),
            ("Predicted active", f"{n_active:,}", "above the decision threshold"),
            ("Predicted inactive", f"{n_inactive:,}", "below the decision threshold"),
            ("Invalid structures", f"{len(predictions) - len(valid):,}", "rejected by RDKit"),
        ]
    )
    st.write("")
    if len(valid) > 1:
        chart_left, chart_right = st.columns(2)
        with chart_left:
            st.plotly_chart(
                charts.probability_histogram(
                    valid["activity_probability"].dropna().tolist(),
                    bundle.info.decision_threshold if bundle else 0.5,
                ),
                width="stretch",
            )
        with chart_right:
            st.plotly_chart(charts.top_ranked(predictions, top_n=8), width="stretch")

metrics.disclaimer()
