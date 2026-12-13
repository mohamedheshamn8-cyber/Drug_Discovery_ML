"""Batch screening: read a CSV, predict every compound, rank, export."""
from __future__ import annotations

import io
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List, Optional

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd

from app.services.model_service import ModelBundle
from app.services.prediction_service import CompoundResult, predict_compounds

SMILES_CANDIDATES = ("smiles", "SMILES", "Smiles", "canonical_smiles")
ID_CANDIDATES = ("compound_id", "Compound ID", "id", "ID", "name", "Name", "molecule_chembl_id")


class ScreeningError(ValueError):
    """Raised when an uploaded file cannot be screened."""


@dataclass
class ScreeningOutcome:
    frame: pd.DataFrame
    n_total: int
    n_valid: int
    n_invalid: int
    smiles_column: str
    id_column: Optional[str]


def _find_column(columns: List[str], candidates: tuple) -> Optional[str]:
    lookup = {column.strip().lower(): column for column in columns}
    for candidate in candidates:
        if candidate.lower() in lookup:
            return lookup[candidate.lower()]
    return None


def read_upload(file_bytes: bytes) -> pd.DataFrame:
    """Parse an uploaded CSV into a dataframe."""
    if not file_bytes:
        raise ScreeningError("The uploaded file is empty.")
    try:
        frame = pd.read_csv(io.BytesIO(file_bytes))
    except Exception as exc:
        raise ScreeningError(f"Could not read the CSV file: {exc}") from exc
    if frame.empty:
        raise ScreeningError("The CSV file contains no rows.")
    return frame


def resolve_columns(frame: pd.DataFrame) -> tuple:
    """Locate the SMILES column (required) and an identifier column (optional)."""
    smiles_column = _find_column(list(frame.columns), SMILES_CANDIDATES)
    if smiles_column is None:
        raise ScreeningError(
            "No SMILES column found. Expected a column named 'SMILES' (or 'smiles'). "
            f"Columns present: {', '.join(map(str, frame.columns))}."
        )
    id_column = _find_column(list(frame.columns), ID_CANDIDATES)
    return smiles_column, id_column


def results_to_frame(
    results: List[CompoundResult],
    identifiers: Optional[List[str]] = None,
) -> pd.DataFrame:
    """Convert prediction results into an ordered, exportable table."""
    rows = []
    for index, result in enumerate(results):
        identifier = identifiers[index] if identifiers and index < len(identifiers) else f"C{index + 1:04d}"
        rows.append(
            {
                "compound_id": identifier,
                "smiles": result.smiles,
                "validation_status": result.status,
                "error": result.error or "",
                "predicted_class": result.label or "",
                "activity_probability": result.probability,
                "confidence": result.confidence,
                "molecular_weight": result.descriptors.get("molecular_weight"),
                "logp": result.descriptors.get("logp"),
                "h_bond_donors": result.descriptors.get("h_bond_donors"),
                "h_bond_acceptors": result.descriptors.get("h_bond_acceptors"),
                "ring_count": result.descriptors.get("ring_count"),
                "tpsa": result.descriptors.get("tpsa"),
            }
        )
    return pd.DataFrame(rows)


def screen_dataframe(
    frame: pd.DataFrame,
    bundle: ModelBundle,
    progress: Optional[Callable[[float], None]] = None,
    chunk_size: int = 500,
) -> ScreeningOutcome:
    """Run predictions over every row, reporting progress between chunks."""
    smiles_column, id_column = resolve_columns(frame)
    smiles = frame[smiles_column].astype(str).tolist()
    identifiers = frame[id_column].astype(str).tolist() if id_column else None

    results: List[CompoundResult] = []
    total = len(smiles)
    for start in range(0, total, chunk_size):
        results.extend(predict_compounds(smiles[start : start + chunk_size], bundle))
        if progress is not None:
            progress(min(1.0, (start + chunk_size) / total))

    table = results_to_frame(results, identifiers)
    table = table.sort_values(
        "activity_probability", ascending=False, na_position="last", kind="mergesort"
    ).reset_index(drop=True)
    table.insert(0, "rank", range(1, len(table) + 1))

    n_valid = int((table["validation_status"] == "valid").sum())
    return ScreeningOutcome(
        frame=table,
        n_total=total,
        n_valid=n_valid,
        n_invalid=total - n_valid,
        smiles_column=smiles_column,
        id_column=id_column,
    )


def to_csv_bytes(frame: pd.DataFrame) -> bytes:
    """Serialise a results table for download."""
    return frame.to_csv(index=False).encode("utf-8")
