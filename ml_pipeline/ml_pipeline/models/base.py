"""Shared model utilities: train/load/save."""

from pathlib import Path
import joblib
import json
from datetime import datetime


def save_model(estimator, path: str | Path) -> str:
    """Save a trained model to disk. Returns the path."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(estimator, path)
    return str(path)


def load_model(path: str | Path):
    """Load a trained model from disk."""
    return joblib.load(path)


def save_run_summary(output_dir: str | Path, summary: dict) -> str:
    """Save a JSON run summary. Returns the file path."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    summary["run_timestamp"] = datetime.now().isoformat()
    path = output_dir / f"run_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(path, "w") as f:
        json.dump(summary, f, indent=2, default=str)
    return str(path)
