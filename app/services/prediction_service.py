"""Prediction service: a thin, well-typed layer over the existing pipeline.

No machine learning happens here. Validation comes from the preprocessing
module, featurization from the featurization module, and scoring from the model
artifact. This module only arranges those pieces for the interface.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import numpy as np
from rdkit import Chem, RDLogger
from rdkit.Chem import Descriptors, Lipinski, rdMolDescriptors

from app.services.model_service import ModelBundle
from src.featurization.molecular_features import featurize_smiles
from src.preprocessing.clean_data import smiles_to_canonical

RDLogger.DisableLog("rdApp.*")

DESCRIPTOR_LABELS = {
    "molecular_weight": "Molecular weight (g/mol)",
    "logp": "LogP",
    "h_bond_donors": "H-bond donors",
    "h_bond_acceptors": "H-bond acceptors",
    "ring_count": "Ring count",
    "tpsa": "TPSA (A^2)",
}


@dataclass
class CompoundResult:
    """Everything the interface needs to show about one compound."""

    smiles: str
    valid: bool
    error: Optional[str] = None
    probability: Optional[float] = None
    label: Optional[str] = None
    confidence: Optional[float] = None
    canonical_smiles: Optional[str] = None
    descriptors: Dict[str, float] = field(default_factory=dict)

    @property
    def status(self) -> str:
        return "valid" if self.valid else "invalid"


def compute_descriptors(smiles: str) -> Dict[str, float]:
    """Calculate the six descriptors shown in the interface.

    Returns an empty dict for structures RDKit cannot parse.
    """
    molecule = Chem.MolFromSmiles(smiles) if isinstance(smiles, str) else None
    if molecule is None:
        return {}
    return {
        "molecular_weight": round(Descriptors.MolWt(molecule), 2),
        "logp": round(Descriptors.MolLogP(molecule), 2),
        "h_bond_donors": int(Lipinski.NumHDonors(molecule)),
        "h_bond_acceptors": int(Lipinski.NumHAcceptors(molecule)),
        "ring_count": int(rdMolDescriptors.CalcNumRings(molecule)),
        "tpsa": round(rdMolDescriptors.CalcTPSA(molecule), 2),
    }


def predict_compounds(
    smiles_list: Sequence[str],
    bundle: ModelBundle,
) -> List[CompoundResult]:
    """Validate, featurize and score a list of SMILES strings.

    The order of the returned results matches the input order, so the caller can
    line them up with compound IDs.
    """
    cleaned = [str(item).strip() if item is not None else "" for item in smiles_list]
    results: List[CompoundResult] = []

    valid_positions: List[int] = []
    valid_smiles: List[str] = []
    for position, smiles in enumerate(cleaned):
        canonical = smiles_to_canonical(smiles)
        if canonical is None:
            results.append(
                CompoundResult(smiles=smiles, valid=False, error="Not a parsable SMILES string")
            )
        else:
            results.append(CompoundResult(smiles=smiles, valid=True, canonical_smiles=canonical))
            valid_positions.append(position)
            valid_smiles.append(smiles)

    if not valid_smiles:
        return results

    info = bundle.info
    features, keep = featurize_smiles(valid_smiles, radius=info.radius, n_bits=info.n_bits)
    if features.shape[1] != info.n_features:
        raise ValueError(
            f"Feature dimension mismatch: fingerprints produce {features.shape[1]} columns "
            f"but the model expects {info.n_features}. Re-run training so the artifact and "
            "the featurization settings agree."
        )

    probabilities = bundle.predictor.predict_proba(features)[:, 1]
    kept_positions = [position for position, is_kept in zip(valid_positions, keep) if is_kept]

    for position, probability in zip(kept_positions, probabilities):
        result = results[position]
        result.probability = float(probability)
        result.label = "Active" if probability >= info.decision_threshold else "Inactive"
        result.confidence = float(abs(probability - 0.5) * 2.0)
        result.descriptors = compute_descriptors(result.smiles)

    return results


def predict_one(smiles: str, bundle: ModelBundle) -> CompoundResult:
    """Score a single SMILES string."""
    return predict_compounds([smiles], bundle)[0]
