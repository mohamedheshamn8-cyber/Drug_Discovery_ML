"""Model performance: metrics, split summary and saved diagnostic figures."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from app.components import metrics, sidebar
from app.services import model_service
from src.config import resolve

sidebar.inject_theme()
sidebar.render_sidebar()

st.title("Model performance")
st.caption("Metrics and figures are read from the artifacts produced by the training run.")

bundle = None
try:
    bundle = model_service.load_bundle()
except model_service.ModelNotAvailable:
    pass

if bundle is None:
    metrics.empty_state(
        "No trained model",
        "There is no artifact to report on. Train the model first:",
        "python -m src.training.train_model",
    )
    st.stop()

info = bundle.info
st.subheader("Model information")
st.markdown(
    f"""
    | Field | Value |
    |---|---|
    | Algorithm | {info.algorithm} |
    | Target | {info.target_name} (`{info.target_chembl_id}`) |
    | Assay type | {info.standard_type} |
    | Active threshold | pIC50 >= {info.active_threshold} |
    | Fingerprint | {info.fingerprint}, radius {info.radius}, {info.n_bits} bits |
    | Features the model expects | {info.n_features} |
    | Decision threshold | {info.decision_threshold} |
    | Trained at | {info.trained_at or "not recorded"} |
    """
)

metrics_payload = bundle.metrics
if not metrics_payload:
    st.divider()
    metrics.empty_state(
        "No evaluation results found",
        "The model exists but has not been evaluated on this machine. Produce the metrics with:",
        "python -m src.training.train_model",
    )
    st.stop()

st.divider()
st.subheader("Evaluation")
dataset = metrics_payload.get("dataset", {})
test = metrics_payload.get("test_metrics", {})

st.markdown(
    f"**Dataset:** {dataset.get('n_compounds', '?'):,} compounds "
    f"({dataset.get('n_active', '?')} active, {dataset.get('n_inactive', '?')} inactive) · "
    f"split strategy: `{dataset.get('split_strategy', '?')}` · "
    f"features: `{dataset.get('fingerprint', '?')}`"
)

metrics.stat_row(
    [
        ("ROC-AUC", f"{test.get('roc_auc', 0):.3f}", "test set"),
        ("PR-AUC", f"{test.get('pr_auc', 0):.3f}", "test set"),
        ("F1", f"{test.get('f1', 0):.3f}", "test set"),
        ("MCC", f"{test.get('matthews_corrcoef', 0):.3f}", "test set"),
    ]
)
st.write("")
metrics.stat_row(
    [
        ("Accuracy", f"{test.get('accuracy', 0):.3f}", "test set"),
        ("Precision", f"{test.get('precision', 0):.3f}", "test set"),
        ("Recall", f"{test.get('recall', 0):.3f}", "test set"),
        ("Samples", f"{test.get('n_samples', 0):,}", "held-out compounds"),
    ]
)

splits = metrics_payload.get("splits") or []
if splits:
    st.subheader("Data splits")
    st.dataframe(
        [
            {
                "Split": entry["name"],
                "Compounds": entry["n"],
                "Active": entry["n_active"],
                "Active fraction": f"{entry['active_fraction']:.1%}",
            }
            for entry in splits
        ],
        width="stretch",
        hide_index=True,
    )

baselines = metrics_payload.get("baselines") or {}
if baselines:
    st.subheader("Baseline comparison")
    rows = []
    for name, values in baselines.items():
        rows.append(
            {
                "Model": name.replace("_", " "),
                "ROC-AUC": values.get("roc_auc"),
                "F1": values.get("f1"),
                "MCC": values.get("matthews_corrcoef"),
            }
        )
    rows.append(
        {
            "Model": f"{info.algorithm} (deployed)",
            "ROC-AUC": test.get("roc_auc"),
            "F1": test.get("f1"),
            "MCC": test.get("matthews_corrcoef"),
        }
    )
    st.dataframe(rows, width="stretch", hide_index=True)

confusion = test.get("confusion_matrix")
if confusion:
    st.subheader("Confusion matrix")
    st.dataframe(
        [
            {"": "Actual inactive", "Predicted inactive": confusion["tn"], "Predicted active": confusion["fp"]},
            {"": "Actual active", "Predicted inactive": confusion["fn"], "Predicted active": confusion["tp"]},
        ],
        width="stretch",
        hide_index=True,
    )

figures_dir = resolve(metrics_payload.get("figures_dir", "reports/figures")) if "figures_dir" in metrics_payload else resolve("reports/figures")
available = sorted(figures_dir.glob("*.png")) if figures_dir.exists() else []
if available:
    st.subheader("Diagnostic figures")
    columns = st.columns(2)
    for index, figure_path in enumerate(available):
        with columns[index % 2]:
            st.image(str(figure_path), caption=figure_path.stem.replace("_", " ").title(),
                     width="stretch")
else:
    st.info("No diagnostic figures on disk. Re-run training to regenerate them.")

st.divider()
st.subheader("Known limitations")
st.markdown(
    """
    - Trained on one target only. It is not transferable to another protein without retraining.
    - No applicability-domain check: it will score compounds unlike anything in its training set.
    - Probabilities rank compounds; they are not calibrated frequencies.
    - The binary label discards the continuous potency gradient.
    - These figures describe this dataset and this split, not drug discovery in general.
    """
)
