# GUI Documentation

## Overview

The application is a seven-page Streamlit interface embedded in the existing project. It does not
contain a second copy of the machine learning pipeline: validation, featurization and scoring all
call the modules under `src/`.

```
app/
├── streamlit_app.py          entry point; declares navigation with st.navigation
├── pages/
│   ├── 01_Dashboard.py
│   ├── 02_Single_Prediction.py
│   ├── 03_Batch_Screening.py
│   ├── 04_Molecular_Visualization.py
│   ├── 05_Candidate_Ranking.py
│   ├── 06_Model_Performance.py
│   └── 07_About.py
├── components/
│   ├── sidebar.py            brand block, model status badge, theme CSS
│   ├── metrics.py            KPI cards, empty states, disclaimer block
│   ├── charts.py             Plotly chart builders
│   └── molecule_viewer.py    RDKit 2D rendering and descriptor tables
└── services/
    ├── model_service.py      artifact loading, metadata, dataset statistics
    ├── prediction_service.py validation + scoring for one or many compounds
    └── screening_service.py  CSV parsing, batch prediction, ranking, export
```

## Layering

| Layer | Responsibility | Never does |
|---|---|---|
| Pages | Layout and user interaction | Load models or compute features directly |
| Components | Reusable visual blocks | Contain business logic |
| Services | Wrap the existing `src/` modules in a UI-friendly API | Reimplement the ML pipeline |

Every page obtains its model through `sidebar.require_model()`, which stops the page with an
actionable message when no artifact exists. No page can produce a prediction without a real model.

## Pages

**Dashboard** — dataset statistics read from `data/processed/chembl_egfr_clean.csv`, current model
metadata, and a live summary of compounds screened in this session.

**Single Prediction** — SMILES input, RDKit validation, 2D structure, six descriptors, probability
and class. Results are stored in `st.session_state["last_results"]`.

**Batch Screening** — CSV upload, column resolution (`SMILES` required, identifier optional),
progress bar, ranked table, filters, CSV export, and a separate listing of invalid structures.

**Molecular Visualization** — structure rendering, canonical SMILES, molecular formula, InChIKey,
heavy-atom count, chiral centres, descriptor table, and a browser for the current results.

**Candidate Ranking** — probability and property filters, shortlist export, and side-by-side
comparison of up to four compounds.

**Model Performance** — model metadata, evaluation metrics, split sizes, baseline comparison,
confusion matrix, and the diagnostic figures saved by the training run. Figures are shown only when
they exist on disk.

**About** — project description, architecture diagram, technology stack, and the scientific limits.

## Error handling

| Condition | Behaviour |
|---|---|
| Model artifact missing | Page stops with the exact command that creates it |
| Artifact corrupt or incomplete | `ModelNotAvailable` with a regeneration instruction |
| Invalid SMILES | Row flagged `invalid`, error text shown, no score produced |
| CSV without a SMILES column | `ScreeningError` listing the columns actually present |
| Empty CSV | `ScreeningError` |
| Feature dimension mismatch | `ValueError` naming both dimensions and the fix |

No path in the application returns a random or placeholder prediction.

## Testing

```bash
pytest tests -q
```

23 tests: 13 for the ML pipeline and 10 for the GUI service layer. The service tests skip
automatically when no model artifact exists rather than mocking one.

Every page was additionally rendered headlessly with Streamlit's `AppTest` harness and produced no
exceptions, and the single-prediction flow was driven end to end (input → submit → result).

## Running

```bash
streamlit run app/streamlit_app.py
```

The server was verified to start and serve HTTP 200 on both `/` and `/_stcore/health`.

## Deployment notes

For Streamlit Community Cloud: set the main file to `app/streamlit_app.py`, use
`requirements.txt` as-is, and either commit a small model artifact or run training as part of the
first deployment step. The current artifact is 16 MB after compression; if repository size matters,
train on deploy instead of committing it.

## Known limitations of the interface

- No authentication; it is a local or trusted-network tool.
- Batch uploads are processed in memory, so very large files (hundreds of thousands of rows) will
  exhaust the container.
- Screenshots under `docs/images/` were captured from a real local run (headless Chrome against the
  running server), with a trained model loaded. Re-capture them after a redesign.
