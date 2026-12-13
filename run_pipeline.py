"""Run the whole MVP pipeline end to end.

    python run_pipeline.py

Each phase runs in its own process so a failure stops the pipeline at the
phase that broke instead of leaving a half-written model behind.
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent

PHASES = [
    ("Phase 2a  download data", ["-m", "src.data_collection.download_data"]),
    ("Phase 2b  clean data", ["-m", "src.preprocessing.clean_data"]),
    ("Phase 3   featurize", ["-m", "src.featurization.molecular_features"]),
    ("Phase 4   train + evaluate", ["-m", "src.training.train_model"]),
    ("Phase 4b  re-evaluate saved model", ["-m", "src.evaluation.evaluate_model"]),
    ("Phase 5   predict + rank", ["-m", "src.prediction.predict", "--smiles",
                                  "CCO,Cc1ccccc1,O=C(O)c1ccccc1O,CC(=O)Oc1ccccc1C(=O)O"]),
]


def run(command: list[str]) -> None:
    print(f"\n$ python {' '.join(command)}")
    result = subprocess.run([sys.executable, *command], cwd=PROJECT_ROOT)
    if result.returncode != 0:
        raise SystemExit(f"FAILED: python {' '.join(command)}")


def main() -> int:
    started = time.time()
    for label, command in PHASES:
        print(f"\n{'=' * 70}\n{label}\n{'=' * 70}")
        run(command)
    print(f"\nPipeline finished in {time.time() - started:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
