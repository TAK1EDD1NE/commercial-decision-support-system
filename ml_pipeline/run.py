#!/usr/bin/env python3
"""Docker entry point — runs the full ML pipeline."""

import sys
from pathlib import Path
from ml_pipeline.pipeline import run_full_pipeline

# Allow overriding data dir via CLI arg
DATA_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data")

if __name__ == "__main__":
    results = run_full_pipeline(data_dir=DATA_DIR)
    print(f"\nFinal status: {results['status']}")
    sys.exit(0 if results['status'] == 'success' else 1)
