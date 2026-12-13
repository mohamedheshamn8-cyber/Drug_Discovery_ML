"""Phase 2b - clean, validate and label the raw ChEMBL data.

Steps performed (in order):
    1. load the raw CSV
    2. keep one measurement type and one unit (nM)
    3. drop censored values ('>' / '<') because they are not exact measurements
    4. drop missing / non-numeric / implausible values
    5. validate every SMILES with RDKit and canonicalise it
    6. collapse duplicate measurements per compound (median pIC50)
    7. convert IC50 to pIC50 and assign the Active / Inactive label
    8. save the cleaned dataset

Usage:
    python -m src.preprocessing.clean_data
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from rdkit import Chem, RDLogger

from src.config import ensure_parent, load_config, resolve

# RDKit prints a warning for every unparsable SMILES; we count them ourselves.
RDLogger.DisableLog("rdApp.*")


def smiles_to_canonical(smiles: str) -> str | None:
    """Return the canonical SMILES, or None if RDKit cannot parse it."""
    if not isinstance(smiles, str) or not smiles.strip():
        return None
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None
    return Chem.MolToSmiles(mol)


def pIC50_from_nM(value_nM: float) -> float:
    """Convert an IC50 in nanomolar to pIC50 = -log10(IC50 in molar)."""
    return 9.0 - np.log10(float(value_nM))


def clean_activities(raw: pd.DataFrame, config: dict) -> pd.DataFrame:
    """Apply the full cleaning workflow and return the modelling table."""
    data_cfg = config["data"]
    label_cfg = config["labels"]

    required = {"canonical_smiles", "standard_value", "standard_units", "standard_relation"}
    missing = required - set(raw.columns)
    if missing:
        raise ValueError(f"Raw data is missing required columns: {sorted(missing)}")

    frame = raw.copy()
    print(f"  raw records: {len(frame)}")

    # 2. one measurement type, one unit ------------------------------------
    frame = frame[frame["standard_type"].astype(str).str.upper() == data_cfg["standard_type"].upper()]
    frame = frame[frame["standard_units"].astype(str) == data_cfg["standard_units"]]
    print(f"  after type/unit filter ({data_cfg['standard_type']}, {data_cfg['standard_units']}): {len(frame)}")

    # 3. exact measurements only -------------------------------------------
    relation = frame["standard_relation"].astype(str).str.strip()
    exact = relation.isin(["=", "=="])
    print(f"  dropped censored / unknown relations ('>', '<'): {int((~exact).sum())}")
    frame = frame[exact]

    # 4. numeric and physically plausible values ---------------------------
    frame["standard_value"] = pd.to_numeric(frame["standard_value"], errors="coerce")
    frame = frame[frame["standard_value"].notna()]
    frame = frame[frame["standard_value"] > 0]
    frame = frame[
        (frame["standard_value"] >= float(data_cfg["min_value_nM"]))
        & (frame["standard_value"] <= float(data_cfg["max_value_nM"]))
    ]
    print(f"  after value sanity filter: {len(frame)}")

    # 5. SMILES validation -------------------------------------------------
    unique_smiles = frame["canonical_smiles"].dropna().astype(str).unique()
    mapping = {smiles: smiles_to_canonical(smiles) for smiles in unique_smiles}
    invalid = sum(1 for value in mapping.values() if value is None)
    print(f"  invalid SMILES removed: {invalid} of {len(unique_smiles)} unique structures")

    frame["smiles"] = frame["canonical_smiles"].astype(str).map(mapping)
    frame = frame[frame["smiles"].notna()]
    print(f"  after SMILES validation: {len(frame)}")

    # 6. one row per compound ---------------------------------------------
    frame["pIC50"] = frame["standard_value"].map(pIC50_from_nM)
    grouped = (
        frame.groupby("smiles", as_index=False)
        .agg(
            pIC50=("pIC50", "median"),
            n_measurements=("pIC50", "size"),
            molecule_chembl_id=("molecule_chembl_id", "first"),
            assay_chembl_id=("assay_chembl_id", "first"),
        )
    )
    print(f"  unique compounds after aggregation: {len(grouped)}")

    # 7. label -------------------------------------------------------------
    threshold = float(label_cfg["active_pIC50_threshold"])
    grouped["label"] = (grouped["pIC50"] >= threshold).astype(int)

    grouped = grouped.sort_values("pIC50", ascending=False).reset_index(drop=True)

    n_active = int(grouped["label"].sum())
    n_inactive = int(len(grouped) - n_active)
    print(f"  active: {n_active} ({n_active / len(grouped):.1%}), inactive: {n_inactive}")
    return grouped


def main() -> int:
    parser = argparse.ArgumentParser(description="Clean raw ChEMBL activity data.")
    parser.add_argument("--config", default=None)
    args = parser.parse_args()

    config = load_config(args.config)
    raw_path = resolve(config["data"]["raw_path"])
    output_path = ensure_parent(resolve(config["data"]["processed_path"]))

    if not raw_path.exists():
        raise FileNotFoundError(
            f"Raw data not found at {raw_path}. Run `python -m src.data_collection.download_data` first."
        )

    raw = pd.read_csv(raw_path, low_memory=False)
    print(f"Cleaning {raw_path}")
    cleaned = clean_activities(raw, config)

    # Pipeline-level guard: a real dataset must support a usable classifier.
    n_active = int(cleaned["label"].sum())
    n_inactive = int(len(cleaned) - n_active)
    if n_active < 50 or n_inactive < 50:
        raise ValueError(
            f"Class balance is unusable for modelling (active={n_active}, inactive={n_inactive}). "
            "Adjust labels.active_pIC50_threshold, or download more records for this target."
        )

    cleaned.to_csv(output_path, index=False)
    print(f"Saved {len(cleaned)} clean compounds -> {output_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
