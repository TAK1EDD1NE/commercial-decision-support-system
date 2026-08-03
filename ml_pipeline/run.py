#!/usr/bin/env python3
"""Entry point — runs the full ML pipeline, optionally after an Oracle extraction."""

import argparse
import sys
from pathlib import Path

from ml_pipeline.extraction import run_extraction
from ml_pipeline.pipeline import run_full_pipeline


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="GICA ML pipeline runner")
    parser.add_argument("--extract", action="store_true",
                        help="pull new rows from Oracle before running")
    parser.add_argument("--full", action="store_true",
                        help="full Oracle re-extract from EXTRACT_START_DATE (implies --extract)")
    parser.add_argument("--data-dir", default="data",
                        help="data directory (default: data)")
    args = parser.parse_args(argv)

    data_dir = Path(args.data_dir)
    if args.full or args.extract:
        run_extraction(full=args.full, data_dir=data_dir)

    results = run_full_pipeline(data_dir=data_dir)
    print(f"\nFinal status: {results['status']}")
    return 0 if results["status"] == "success" else 1


if __name__ == "__main__":
    sys.exit(main())