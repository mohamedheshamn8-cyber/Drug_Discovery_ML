"""Single compound prediction with live structure rendering."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
import streamlit as st

from app.components import metrics, molecule_viewer, sidebar
from app.services import prediction_service
from app.services.model_service import ModelNotAvailable

sidebar.inject_theme()
sidebar.render_sidebar()

st.title("Single compound prediction")
st.caption("Enter a SMILES string. The structure is validated, rendered, and scored by the trained model.")

bundle = sidebar.require_model()

EXAMPLES = {
    "Gefitinib (known EGFR inhibitor)": "COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1OCCCN1CCOCC1",
    "Erlotinib (known EGFR inhibitor)": "C#Cc1cccc(Nc2ncnc3cc(OCCOC)c(OCCOC)cc23)c1",
    "Caffeine": "Cn1cnc2c1c(=O)n(C)c(=O)n2C",
    "Aspirin": "CC(=O)Oc1ccccc1C(=O)O",
}

with st.form("single_prediction_form"):
    smiles = st.text_input(
        "SMILES string",
        value=EXAMPLES["Gefitinib (known EGFR inhibitor)"],
        help="Standard SMILES notation, for example CCO for ethanol.",
    )
    example = st.selectbox("Or load an example", ["—"] + list(EXAMPLES.keys()))
    submitted = st.form_submit_button("Predict activity", type="primary")

if example != "—" and not submitted:
    smiles = EXAMPLES[example]

if submitted:
    if not smiles.strip():
        st.error("Enter a SMILES string first.")
        st.stop()

    with st.spinner("Validating structure and running the model..."):
        try:
            result = prediction_service.predict_one(smiles, bundle)
        except ValueError as exc:
            st.error(str(exc))
            st.stop()

    if not result.valid:
        st.error(f"Invalid structure: {result.error}. Check the SMILES syntax and try again.")
        st.stop()

    left, right = st.columns([1, 1])

    with left:
        st.subheader("2D structure")
        molecule_viewer.show_molecule(result.smiles, caption=result.canonical_smiles)

    with right:
        st.subheader("Prediction")
        probability = result.probability or 0.0
        if result.label == "Active":
            st.success(f"**Predicted class: Active** (probability {probability:.3f})", icon="✅")
        else:
            st.info(f"**Predicted class: Inactive** (probability {probability:.3f})", icon="ℹ️")

        st.progress(min(max(probability, 0.0), 1.0), text=f"P(active) = {probability:.3f}")
        st.caption(
            f"Decision threshold {bundle.info.decision_threshold:.2f}. "
            f"Confidence score {result.confidence:.3f} (0 = coin flip, 1 = certain)."
        )

        st.subheader("Molecular descriptors")
        molecule_viewer.descriptor_table(result.descriptors)

    st.divider()
    metrics.disclaimer()

    # keep the result for the ranking and visualisation pages
    table = pd.DataFrame(
        [
            {
                "rank": 1,
                "compound_id": "single",
                "smiles": result.smiles,
                "validation_status": result.status,
                "error": "",
                "predicted_class": result.label,
                "activity_probability": result.probability,
                "confidence": result.confidence,
                **result.descriptors,
            }
        ]
    )
    history = st.session_state.get("last_results")
    st.session_state["last_results"] = (
        table if history is None else pd.concat([table, history], ignore_index=True)
    )
    st.session_state["last_single"] = {
        "smiles": result.smiles,
        "canonical_smiles": result.canonical_smiles,
        "descriptors": result.descriptors,
        "probability": result.probability,
        "label": result.label,
    }
    st.caption("Saved to this session. See **Candidate Ranking** for the running shortlist.")
