"""Phase 6 - optional Streamlit dashboard.

    streamlit run app/app.py

Paste SMILES strings, get predicted activity probabilities, download the
ranked shortlist. The dashboard reads the same model artifact the CLI uses, so
there is only one source of truth.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# Make `src` importable when Streamlit is started from the project root.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import load_config, resolve  # noqa: E402
from src.prediction.predict import BioactivityPredictor  # noqa: E402


@st.cache_resource(show_spinner=False)
def load_predictor():
    return BioactivityPredictor()


@st.cache_data(show_spinner=False)
def load_metrics():
    path = resolve(load_config()["paths"]["metrics_path"])
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


st.set_page_config(page_title="Drug Discovery ML", page_icon="🧪", layout="wide")
st.title("🧪 Drug Discovery ML - Bioactivity Prediction")
st.caption(
    "Predicts the probability that a compound is active against EGFR (ChEMBL203). "
    "Research prioritisation only - never proof of safety or efficacy."
)

try:
    predictor = load_predictor()
except FileNotFoundError as error:
    st.error(str(error))
    st.stop()

metrics = load_metrics()
if metrics:
    test_metrics = metrics["test_metrics"]
    columns = st.columns(4)
    columns[0].metric("ROC-AUC", f"{test_metrics.get('roc_auc', 0):.3f}")
    columns[1].metric("PR-AUC", f"{test_metrics.get('pr_auc', 0):.3f}")
    columns[2].metric("F1", f"{test_metrics.get('f1', 0):.3f}")
    columns[3].metric("MCC", f"{test_metrics.get('matthews_corrcoef', 0):.3f}")

st.subheader("Score compounds")
default_smiles = "\n".join(
    [
        "CCO",
        "Cc1cc(C)c(/C=C2\\C(=O)Nc3ncnc(Nc4ccc(F)c(Cl)c4)c32)[nH]1",
        "O=C(O)c1ccccc1O",
    ]
)
text = st.text_area("SMILES, one per line", value=default_smiles, height=180)

top_n = st.slider("Candidates to show", min_value=5, max_value=100, value=20, step=5)

if st.button("Predict", type="primary"):
    smiles = [line.strip() for line in text.splitlines() if line.strip()]
    if not smiles:
        st.warning("Paste at least one SMILES string.")
        st.stop()

    ranked, invalid = predictor.predict(smiles)
    st.success(f"Scored {len(ranked)} compounds. {len(invalid)} invalid structures skipped.")
    if invalid:
        st.warning("Invalid SMILES: " + ", ".join(invalid[:5]))

    st.dataframe(ranked.head(top_n), use_container_width=True)
    st.download_button(
        "Download ranked CSV",
        data=ranked.to_csv(index=False).encode("utf-8"),
        file_name="ranked_candidates.csv",
        mime="text/csv",
    )

    chart = ranked.head(top_n).set_index("smiles")["activity_probability"]
    st.bar_chart(chart)
