"""Model artifact access for the GUI.

This module is the only place the interface touches the trained model. It loads
the artifact once per process, exposes its metadata, and raises an explicit,
actionable error when the artifact is missing instead of letting the interface
show invented numbers.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import joblib

from src.config import load_config, resolve
from src.utils.helpers import load_json

CONFIG = load_config()


class ModelNotAvailable(RuntimeError):
    """Raised when the trained model artifact is missing or unreadable."""

    def __init__(self, message: str, remedy: str) -> None:
        super().__init__(message)
        self.message = message
        self.remedy = remedy


@dataclass(frozen=True)
class ModelInfo:
    """Metadata describing the loaded model, sourced from the artifact itself."""

    algorithm: str
    target_name: str
    target_chembl_id: str
    standard_type: str
    active_threshold: float
    fingerprint: str
    radius: int
    n_bits: int
    decision_threshold: float
    trained_at: Optional[str]
    n_features: int


@dataclass
class ModelBundle:
    """The predictor plus everything the interface needs to describe it."""

    predictor: Any
    info: ModelInfo
    metrics: Optional[Dict[str, Any]]


def artifact_path() -> Path:
    """Absolute path to the saved model artifact."""
    return resolve(CONFIG["paths"]["model_path"])


def is_available() -> bool:
    """True when a trained artifact exists on disk."""
    return artifact_path().exists()


def metrics_path() -> Path:
    return resolve(CONFIG["paths"]["metrics_path"])


def load_metrics() -> Optional[Dict[str, Any]]:
    """Evaluation metrics, or None when no evaluation has been run yet."""
    path = metrics_path()
    if not path.exists():
        return None
    try:
        return load_json(path)
    except (ValueError, OSError):
        return None


def load_bundle() -> ModelBundle:
    """Load the trained model and its metadata.

    Raises:
        ModelNotAvailable: when the artifact does not exist or cannot be read.
    """
    path = artifact_path()
    if not path.exists():
        raise ModelNotAvailable(
            "No trained model found at models/random_forest_egfr.joblib.",
            "Run `python -m src.training.train_model` from the project root to create it.",
        )

    try:
        artifact = joblib.load(path)
    except Exception as exc:  # joblib raises several unrelated types on corrupt files
        raise ModelNotAvailable(
            f"The model artifact could not be loaded: {exc}",
            "Re-run `python -m src.training.train_model` to regenerate it.",
        ) from exc

    required = {"model", "feature_params"}
    if not required.issubset(artifact):
        raise ModelNotAvailable(
            "The model artifact is missing required fields.",
            "Re-run `python -m src.training.train_model` to regenerate it.",
        )

    feature_params = artifact["feature_params"]
    target = artifact.get("target", {})
    model = artifact["model"]
    n_features = int(getattr(model, "n_features_in_", feature_params.get("n_bits", 0)))

    info = ModelInfo(
        algorithm=type(model).__name__,
        target_name=target.get("name", "unknown target"),
        target_chembl_id=target.get("chembl_id", "unknown"),
        standard_type=target.get("standard_type", "IC50"),
        active_threshold=float(target.get("active_pIC50_threshold", 6.0)),
        fingerprint=feature_params.get("fingerprint", "morgan"),
        radius=int(feature_params.get("radius", 2)),
        n_bits=int(feature_params.get("n_bits", 2048)),
        decision_threshold=float(artifact.get("decision_threshold", 0.5)),
        trained_at=artifact.get("trained_at"),
        n_features=n_features,
    )
    return ModelBundle(predictor=model, info=info, metrics=load_metrics())


def dataset_stats() -> Optional[Dict[str, Any]]:
    """Summary statistics of the cleaned dataset, or None when it is absent."""
    path = resolve(CONFIG["data"]["processed_path"])
    if not path.exists():
        return None

    import pandas as pd

    frame = pd.read_csv(path, usecols=["label", "pIC50"])
    if frame.empty:
        return None
    return {
        "n_compounds": int(len(frame)),
        "n_active": int(frame["label"].sum()),
        "n_inactive": int(len(frame) - frame["label"].sum()),
        "active_fraction": float(frame["label"].mean()),
        "pIC50_mean": float(frame["pIC50"].mean()),
        "pIC50_min": float(frame["pIC50"].min()),
        "pIC50_max": float(frame["pIC50"].max()),
        "source": str(path),
    }
