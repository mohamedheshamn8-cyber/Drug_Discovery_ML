# Drug Discovery Using Machine Learning

A Machine Learning-based drug discovery system for predicting chemical compound bioactivity using
RDKit molecular fingerprints and Scikit-learn.

[![tests](https://github.com/mohamedheshamn8-cyber/drug-discovery-ml/actions/workflows/tests.yml/badge.svg)](https://github.com/mohamedheshamn8-cyber/drug-discovery-ml/actions/workflows/tests.yml)

---

## Introduction

Developing a drug takes years and costs an enormous amount of money, and most candidate compounds
fail. Computational screening reduces how many compounds ever reach a wet lab by predicting, from
structure alone, which ones are worth testing.

This project builds that screening step end to end: it pulls real bioactivity measurements from
ChEMBL, cleans and validates them, turns molecules into Morgan fingerprints, trains a classifier
with an honest scaffold-based split, and ranks new compounds by predicted activity.

## Problem statement

> Given only a molecular structure, can compounds be ordered so that genuinely active ones rank
> above inactive ones more often than chance?

## Objectives

1. Acquire real bioactivity data from a public source.
2. Select and document one biological target.
3. Clean, validate, and label the data reproducibly.
4. Represent molecules numerically.
5. Train a classifier evaluated on chemistry it has never seen.
6. Predict activity probabilities for new compounds and rank them.
7. Ship a usable interface and an honest account of the model's limits.

## System architecture

```mermaid
flowchart LR
  A[ChEMBL REST API] --> B[Data Collection]
  B --> C[Cleaning and Labelling]
  C --> D[Featurization]
  D --> E[Scaffold Split]
  E --> F[Model Training]
  F --> G[Evaluation]
  F --> H[Model Artifact]
  H --> I[Prediction and Ranking]
  I --> J[Ranked CSV]
  H --> K[Streamlit Dashboard]
```

## ML workflow

1. **Collect** — page through the ChEMBL API for one target and one assay type.
2. **Clean** — keep IC50 in nM only, drop censored values, validate every SMILES with RDKit,
   aggregate replicates by median, convert to pIC50.
3. **Label** — active if `pIC50 >= 6.0` (IC50 <= 1 µM), the conventional hit threshold.
4. **Featurize** — Morgan fingerprints, radius 2, 2048 bits.
5. **Split** — Bemis-Murcko scaffold split, so whole chemical families stay in one subset.
6. **Train** — Random Forest, with a Logistic Regression baseline on the same split.
7. **Evaluate** — accuracy, precision, recall, F1, ROC-AUC, PR-AUC, MCC, confusion matrix.
8. **Predict** — score, rank, export CSV.

## Technology stack

| Layer | Tool | Role |
|---|---|---|
| Language | Python 3.10+ | everything |
| Cheminformatics | RDKit | SMILES validation, fingerprints, scaffolds |
| Data | pandas, NumPy | loading, cleaning, matrices |
| ML | scikit-learn | Random Forest, Logistic Regression, metrics |
| Persistence | joblib | model artifact |
| Visualisation | matplotlib | evaluation figures |
| Interface | Streamlit, Plotly | interactive scoring and charts |
| Testing | pytest | unit and integration tests |
| CI | GitHub Actions | tests on every push and pull request |

## Dataset

| Item | Value |
|---|---|
| Source | ChEMBL REST API (`https://www.ebi.ac.uk/chembl/api/data/activity.json`) |
| Target | Epidermal Growth Factor Receptor, `CHEMBL203` |
| Assay type | IC50, nM |
| Raw records retrieved | 13,000 |
| Unique compounds after cleaning | 5,911 |
| Active / inactive | 3,854 (65.2%) / 2,057 (34.8%) |

Full detail in [`docs/DATASET_DOCUMENTATION.md`](docs/DATASET_DOCUMENTATION.md).

## Installation

```bash
git clone https://github.com/mohamedheshamn8-cyber/drug-discovery-ml.git
cd drug-discovery-ml

python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

If `pip install rdkit` fails on your platform:

```bash
conda install -c conda-forge rdkit
```

## Execution

Run the whole pipeline:

```bash
python run_pipeline.py
```

Run a single phase:

```bash
python -m src.data_collection.download_data
python -m src.preprocessing.clean_data
python -m src.featurization.molecular_features
python -m src.training.train_model
python -m src.evaluation.evaluate_model
python -m src.prediction.predict --smiles "CCO,Cc1ccccc1"
```

The download is the slow phase (roughly five seconds per 1,000 records). It writes each page to disk
as it arrives, so an interrupted run resumes where it stopped. `data.max_records` in
`configs/config.yaml` caps the pull; set it to `null` to fetch all ~26,600 EGFR IC50 records.

## Prediction examples

```bash
# a few structures directly
python -m src.prediction.predict --smiles "Cn1cnc2c1c(=O)n(C)c(=O)n2C,CC(=O)Oc1ccccc1C(=O)O"

# a CSV of candidates
python -m src.prediction.predict --input-csv my_compounds.csv --column smiles --top-n 25
```

Output columns: `rank`, `smiles`, `activity_probability`, `predicted_label`, `confidence`.
Invalid structures are reported separately rather than silently dropped.

## Evaluation metrics

Held-out test set, scaffold split (chemical series the model has never seen):

| Model | ROC-AUC | PR-AUC | F1 | MCC |
|---|---|---|---|---|
| Majority class | — | — | 0.000 | 0.000 |
| Logistic Regression | 0.914 | — | — | — |
| **Random Forest** | **0.928** | **0.962** | **0.896** | **0.630** |

Random Forest, full panel: accuracy 0.848 · precision 0.848 · recall 0.950 · F1 0.896 · ROC-AUC
0.928 · PR-AUC 0.962 · MCC 0.630. These numbers were produced by running this code, not estimated.
See [`docs/MODEL_EVALUATION.md`](docs/MODEL_EVALUATION.md).

## Project structure

```
drug-discovery-ml/
├── README.md
├── requirements.txt
├── .gitignore
├── .env.example
├── run_pipeline.py
├── configs/
│   └── config.yaml
├── data/
│   ├── raw/            downloaded records (gitignored)
│   ├── processed/      cleaned data and features (gitignored)
│   └── external/
├── notebooks/
│   ├── 01_data_exploration.ipynb
│   ├── 02_preprocessing.ipynb
│   └── 03_model_experiments.ipynb
├── src/
│   ├── config.py
│   ├── data_collection/download_data.py
│   ├── preprocessing/clean_data.py
│   ├── featurization/molecular_features.py
│   ├── training/{split.py, train_model.py}
│   ├── evaluation/{metrics.py, plots.py, evaluate_model.py}
│   ├── prediction/predict.py
│   └── utils/helpers.py
├── models/             saved artifacts (gitignored)
├── app/
│   ├── streamlit_app.py
│   ├── pages/          seven pages
│   ├── components/     sidebar, metrics, charts, molecule viewer
│   └── services/       model, prediction, screening
├── tests/
├── docs/
├── reports/{figures,results}
└── .github/workflows/tests.yml
```

## Graphical interface

```bash
streamlit run app/streamlit_app.py
```

Seven pages, all driven by the same model artifact and the same `src/` modules:

| Page | What it does |
|---|---|
| Dashboard | Dataset statistics, model metadata, session summary |
| Single Prediction | One SMILES in, structure + descriptors + probability out |
| Batch Screening | CSV upload, validation, ranking, CSV export |
| Molecular Visualization | 2D structure, InChIKey, formula, descriptors |
| Candidate Ranking | Filter, shortlist, compare, export |
| Model Performance | Metrics, splits, baselines, confusion matrix, figures |
| About | Method, stack, and the limits of the method |

The interface contains no second copy of the ML pipeline. `app/services/` wraps the existing
modules; `app/components/` holds the visual blocks. Full detail in
[`docs/GUI_DOCUMENTATION.md`](docs/GUI_DOCUMENTATION.md).

If no trained model exists, every prediction page stops and tells you the exact command that
creates one. Nothing is simulated.

### Screenshots

Captured from a real local run with a trained model.

| Dashboard | Single prediction |
|---|---|
| ![Dashboard](docs/images/dashboard.png) | ![Single prediction](docs/images/single_prediction.png) |

| Molecular visualization | Model performance |
|---|---|
| ![Molecular visualization](docs/images/molecular_visualization.png) | ![Model performance](docs/images/model_performance.png) |

| Batch screening | Candidate ranking | About |
|---|---|---|
| ![Batch screening](docs/images/batch_screening.png) | ![Candidate ranking](docs/images/candidate_ranking.png) | ![About](docs/images/about.png) |

## Testing

```bash
pytest tests -q      # 23 tests
```

## Limitations

- **EGFR only.** The model is not transferable to another target without retraining.
- **No applicability domain.** It will confidently score compounds unlike anything in its training
  set. A Tanimoto similarity guard is the recommended next step.
- **No calibration or uncertainty.** Probabilities are for ranking, not as calibrated frequencies.
- **Binary label.** The continuous potency gradient is discarded.
- **2D representation only.** Morgan fingerprints ignore 3D conformation.
- **A prediction is a research prioritisation signal**, not evidence of activity, safety,
  selectivity, or clinical value. Only a wet-lab assay establishes activity.

## Future improvements

1. Applicability-domain check using maximum Tanimoto similarity to the training set.
2. Hyperparameter search validated on the scaffold split.
3. Graph neural network baseline (GIN/GCN) compared on the identical split.
4. Model interpretability: which fingerprint bits drive each prediction.
5. A REST API around the predictor.

## License

Not yet chosen. Add a license file only after the intended licensing decision is made.

## References

- ChEMBL — https://www.ebi.ac.uk/chembl/
- ChEMBL REST API — https://www.ebi.ac.uk/chembl/api/data/docs
- RDKit — https://www.rdkit.org/docs/
- scikit-learn — https://scikit-learn.org/stable/user_guide.html
