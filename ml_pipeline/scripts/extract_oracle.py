#!/usr/bin/env python3
"""CLI for the Oracle extraction layer."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ml_pipeline.config import DATA_DIR
from ml_pipeline.extraction import run_extraction


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Extract VENTEPROD data into data/ CSVs")
    parser.add_argument("--full", action="store_true",
                        help="full re-extract from EXTRACT_START_DATE")
    parser.add_argument("--dry-run", action="store_true",
                        help="report what would be pulled, write nothing")
    parser.add_argument("--data-dir", default=str(DATA_DIR),
                        help=f"data directory (default: {DATA_DIR})")
    args = parser.parse_args(argv)
    run_extraction(full=args.full, data_dir=args.data_dir, dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    sys.exit(main())