#!/usr/bin/env python3
"""Scheduler guard — runs extract + pipeline once per month, self-healing.

Cron calls this daily; it does nothing until a month's run is due (or --force).
On success it stamps outputs/.last_extract so the next month becomes due.
"""

import argparse
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ml_pipeline.config import OUTPUTS_DIR
from ml_pipeline.scheduler import is_job_due, parse_marker

RUN_CMD = [sys.executable,
           str(Path(__file__).resolve().parents[1] / "run.py"),
           "--extract"]


def _now() -> datetime:
    return datetime.now()


def marker_path() -> Path:
    return OUTPUTS_DIR / ".last_extract"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Monthly GICA extract+pipeline guard")
    parser.add_argument("--force", action="store_true",
                        help="run now regardless of the marker")
    args = parser.parse_args(argv)

    today = _now()
    marker = parse_marker(marker_path())
    if not args.force and not is_job_due(marker, today):
        print(f"[guard] Not due (marker={marker}). Skipping.")
        return 0

    print(f"[guard] Due (marker={marker}). Running extract + pipeline...")
    result = subprocess.run(RUN_CMD)
    if result.returncode != 0:
        print("[guard] FAILED — marker not updated, will retry.", file=sys.stderr)
        return result.returncode

    marker_path().parent.mkdir(parents=True, exist_ok=True)
    marker_path().write_text(_now().isoformat())
    print("[guard] Success — marker updated.")
    return 0


if __name__ == "__main__":
    sys.exit(main())