"""RDKit rendering helpers for 2D structures and property tables."""
from __future__ import annotations

from typing import Dict, Optional

import streamlit as st
from rdkit import Chem, RDLogger
from rdkit.Chem import Draw
from rdkit.Chem.Draw import rdMolDraw2D

from app.services.prediction_service import DESCRIPTOR_LABELS

RDLogger.DisableLog("rdApp.*")


def molecule_png(smiles: str, width: int = 420, height: int = 320) -> Optional[bytes]:
    """Render a 2D structure to PNG bytes, or None if RDKit cannot parse it."""
    molecule = Chem.MolFromSmiles(smiles) if isinstance(smiles, str) else None
    if molecule is None:
        return None

    drawer = rdMolDraw2D.MolDraw2DCairo(width, height)
    options = drawer.drawOptions()
    options.bondLineWidth = 2
    options.padding = 0.08
    rdMolDraw2D.PrepareAndDrawMolecule(drawer, molecule)
    drawer.FinishDrawing()
    return drawer.GetDrawingText()


def show_molecule(smiles: str, caption: Optional[str] = None) -> bool:
    """Display a 2D structure. Returns False when the structure is invalid."""
    png = molecule_png(smiles)
    if png is None:
        st.warning("This structure could not be rendered - RDKit cannot parse it.")
        return False
    st.image(png, caption=caption, width="content")
    return True


def descriptor_table(descriptors: Dict[str, float]) -> None:
    """Show molecular descriptors as a readable two-column table."""
    if not descriptors:
        st.info("No descriptors available for this structure.")
        return
    rows = [
        {"Property": DESCRIPTOR_LABELS.get(key, key), "Value": value}
        for key, value in descriptors.items()
    ]
    st.dataframe(rows, width="stretch", hide_index=True)


def molecule_grid(smiles_list, legends=None, mols_per_row: int = 4):
    """Build a grid image for several molecules."""
    molecules = [Chem.MolFromSmiles(s) for s in smiles_list]
    molecules = [m for m in molecules if m is not None]
    if not molecules:
        return None
    image = Draw.MolsToGridImage(
        molecules,
        molsPerRow=mols_per_row,
        subImgSize=(240, 200),
        legends=legends[: len(molecules)] if legends else None,
    )
    try:
        return image.data  # newer RDKit returns an IPython image
    except AttributeError:
        import io

        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        return buffer.getvalue()
