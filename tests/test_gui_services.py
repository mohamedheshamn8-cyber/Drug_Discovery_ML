"""Tests for the GUI service layer.

These exercise the same code the Streamlit pages call, without a browser.
They require a trained model artifact; when it is missing the model-dependent
tests are skipped rather than faked.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from app.services import model_service, prediction_service, screening_service


pytestmark = pytest.mark.skipif(
    not model_service.is_available(),
    reason="no trained model artifact on disk; run src.training.train_model first",
)


@pytest.fixture(scope="module")
def bundle():
    return model_service.load_bundle()


# ------------------------------------------------------------------ model
def test_model_info_is_read_from_the_artifact(bundle):
    info = bundle.info
    assert info.algorithm in {"RandomForestClassifier", "RandomForestRegressor"}
    assert info.n_bits > 0
    assert info.n_features == info.n_bits
    assert 0.0 < info.decision_threshold <= 1.0


def test_metrics_are_available_after_training(bundle):
    assert bundle.metrics is not None
    assert "test_metrics" in bundle.metrics
    assert bundle.metrics["test_metrics"]["roc_auc"] is not None


def test_missing_artifact_raises_actionable_error(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(model_service, "artifact_path", lambda: tmp_path / "nope.joblib")
    with pytest.raises(model_service.ModelNotAvailable) as error:
        model_service.load_bundle()
    assert "train_model" in error.value.remedy


# ------------------------------------------------------------- prediction
def test_valid_smiles_returns_a_probability(bundle):
    result = prediction_service.predict_one("CCO", bundle)
    assert result.valid is True
    assert result.probability is not None
    assert 0.0 <= result.probability <= 1.0
    assert result.label in {"Active", "Inactive"}


def test_descriptors_are_computed(bundle):
    result = prediction_service.predict_one("CC(=O)Oc1ccccc1C(=O)O", bundle)
    expected = {"molecular_weight", "logp", "h_bond_donors", "h_bond_acceptors", "ring_count", "tpsa"}
    assert expected.issubset(result.descriptors)
    assert result.descriptors["molecular_weight"] > 0


def test_invalid_smiles_is_reported_not_scored(bundle):
    result = prediction_service.predict_one("this-is-not-a-molecule", bundle)
    assert result.valid is False
    assert result.probability is None
    assert result.error


def test_batch_preserves_input_order(bundle):
    smiles = ["CCO", "bad!!", "c1ccccc1"]
    results = prediction_service.predict_compounds(smiles, bundle)
    assert [item.smiles for item in results] == smiles
    assert results[1].valid is False


# -------------------------------------------------------------- screening
def test_csv_round_trip_and_ranking(bundle):
    raw = b"compound_id,smiles\nA,CCO\nB,not-a-molecule\nC,c1ccccc1\n"
    frame = screening_service.read_upload(raw)
    outcome = screening_service.screen_dataframe(frame, bundle)

    assert outcome.n_total == 3
    assert outcome.n_invalid == 1
    assert outcome.n_valid == 2
    assert list(outcome.frame["rank"]) == [1, 2, 3]
    scored = outcome.frame.dropna(subset=["activity_probability"])
    assert scored["activity_probability"].is_monotonic_decreasing
    assert screening_service.to_csv_bytes(outcome.frame)


def test_missing_smiles_column_raises():
    frame = pd.DataFrame({"name": ["x"], "value": [1]})
    with pytest.raises(screening_service.ScreeningError):
        screening_service.resolve_columns(frame)


def test_empty_upload_raises():
    with pytest.raises(screening_service.ScreeningError):
        screening_service.read_upload(b"")
