"""About the project."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from app.components import sidebar

sidebar.inject_theme()
sidebar.render_sidebar()

st.title("About this project")
st.caption("Drug Discovery Using Machine Learning")

st.markdown(
    """
### What it does

Predicts whether a small molecule is likely to be **active** against a biological target, using
only its chemical structure. It ranks candidate compounds so the most promising ones can be
prioritised for laboratory testing.

### How it works

1. **Data** — IC50 measurements pulled from the ChEMBL REST API for one target.
2. **Cleaning** — censored values dropped, every SMILES validated with RDKit, replicates aggregated
   by median, IC50 converted to pIC50, labels assigned at pIC50 >= 6.0.
3. **Features** — Morgan fingerprints, radius 2, 2048 bits.
4. **Split** — Bemis-Murcko scaffold split, so whole chemical families stay in one subset and the
   test set measures generalisation to unseen chemistry.
5. **Model** — Random Forest, compared against a Logistic Regression baseline.
6. **Prediction** — score, rank, export.

### Architecture

```mermaid
flowchart LR
  A[ChEMBL API] --> B[Cleaning]
  B --> C[Featurization]
  C --> D[Scaffold Split]
  D --> E[Random Forest]
  E --> F[Model Artifact]
  F --> G[Prediction Service]
  G --> H[Streamlit GUI]
```

### Technology

| Layer | Tool |
|---|---|
| Interface | Streamlit |
| Charts | Plotly |
| Cheminformatics | RDKit |
| Machine learning | scikit-learn |
| Data | pandas, NumPy |

### What this application does not claim

A prediction is a prioritisation signal. It is not evidence of activity, safety, selectivity, or
clinical effectiveness. Only a wet-lab assay establishes activity, and only clinical trials
establish whether a compound is a usable drug.

### Source

Repository: `github.com/mohamedheshamn8-cyber/drug-discovery-ml`
"""
)
