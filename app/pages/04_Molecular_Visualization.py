"""Structure inspection: 2D rendering, identifiers and descriptors."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st
from rdkit import Chem

from app.components import molecule_viewer, sidebar
from app.services import prediction_service

sidebar.inject_theme()
sidebar.render_sidebar()

st.title("Molecular visualization")
st.caption("Inspect a structure on its own, or open one from the current screening results.")

last = st.session_state.get("last_single")
default = last["smiles"] if last else "COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1OCCCN1CCOCC1"

source = st.radio("Structure source", ["Enter a SMILES", "Use the last prediction"], horizontal=True)
if source == "Use the last prediction" and last:
    smiles = last["smiles"]
    st.code(smiles, language=None)
else:
    smiles = st.text_input("SMILES string", value=default)

molecule = Chem.MolFromSmiles(smiles) if smiles.strip() else None
if molecule is None:
    st.warning("RDKit cannot parse this string. Check the SMILES syntax.")
    st.stop()

left, right = st.columns([1, 1])
with left:
    molecule_viewer.show_molecule(smiles)
with right:
    st.subheader("Structure information")
    st.markdown(
        f"""
        - **Canonical SMILES:** `{Chem.MolToSmiles(molecule)}`
        - **Molecular formula:** {Chem.rdMolDescriptors.CalcMolFormula(molecule)}
        - **InChIKey:** `{Chem.MolToInchiKey(molecule)}`
        - **Heavy atoms:** {molecule.GetNumHeavyAtoms()}
        - **Chiral centres:** {len(Chem.FindMolChiralCenters(molecule, includeUnassigned=True))}
        """
    )

st.subheader("Molecular descriptors")
molecule_viewer.descriptor_table(prediction_service.compute_descriptors(smiles))

st.info(
    "Descriptors are calculated by RDKit from the structure you entered. They are computed "
    "properties, not laboratory measurements.",
    icon="ℹ️",
)

results = st.session_state.get("last_results")
if results is not None and not results.empty:
    st.divider()
    st.subheader("Browse the current screening results")
    options = results.head(50).apply(
        lambda row: f"{row['compound_id']} — {str(row['smiles'])[:40]}", axis=1
    ).tolist()
    choice = st.selectbox("Select a compound", options)
    index = options.index(choice)
    selected = results.head(50).iloc[index]
    left, right = st.columns([1, 1])
    with left:
        molecule_viewer.show_molecule(selected["smiles"], caption=str(selected["compound_id"]))
    with right:
        st.metric("Predicted probability", f"{selected['activity_probability']:.3f}"
                  if selected["activity_probability"] == selected["activity_probability"] else "n/a")
        st.write(f"**Predicted class:** {selected['predicted_class'] or 'invalid'}")
        st.write(f"**Validation:** {selected['validation_status']}")
        if selected["error"]:
            st.warning(selected["error"])
        molecule_viewer.descriptor_table(
            {
                key: selected[column]
                for key, column in [
                    ("molecular_weight", "molecular_weight"),
                    ("logp", "logp"),
                    ("h_bond_donors", "h_bond_donors"),
                    ("h_bond_acceptors", "h_bond_acceptors"),
                    ("ring_count", "ring_count"),
                    ("tpsa", "tpsa"),
                ]
                if column in selected and selected[column] == selected[column]
            }
        )
