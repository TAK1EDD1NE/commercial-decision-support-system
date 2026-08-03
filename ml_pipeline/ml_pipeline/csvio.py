"""CSV read/write helpers for the Oracle extraction layer.

Formats are chosen to round-trip through the pipeline loader
(ml_pipeline.preprocessing.loader): semicolon-separated, quoted fields,
dates rendered as 'YYYY-MM-DD HH:MM:SS.ssssss'.
"""

import csv
from pathlib import Path

import pandas as pd

from ml_pipeline.config import DATE_FORMAT

CSV_SEP = ";"


def watermark_from_csv(path: Path, date_col: str) -> pd.Timestamp | None:
    """Return the max parsed date in a CSV column, or None if absent/unparseable."""
    if not path.exists():
        return None
    df = pd.read_csv(path, sep=CSV_SEP)
    if date_col not in df.columns:
        return None
    parsed = pd.to_datetime(df[date_col], format=DATE_FORMAT, errors="coerce").dropna()
    return parsed.max() if not parsed.empty else None


def append_and_dedupe(existing: pd.DataFrame, new: pd.DataFrame, pk: str | None) -> pd.DataFrame:
    """Concatenate existing + new rows, dropping duplicates on the PK (keep latest)."""
    combined = pd.concat([existing, new], ignore_index=True)
    if pk and pk in combined.columns:
        combined = combined.drop_duplicates(subset=[pk], keep="last")
    return combined


def format_date_cols(df: pd.DataFrame, date_cols: list[str]) -> pd.DataFrame:
    """Render date columns as 'YYYY-MM-DD HH:MM:SS.ssssss' (empty for missing)."""
    out = df.copy()
    for col in date_cols:
        if col not in out.columns:
            continue
        parsed = pd.to_datetime(out[col], errors="coerce")
        rendered = parsed.dt.strftime("%Y-%m-%d %H:%M:%S.%f")
        out[col] = rendered.where(pd.notna(parsed), "")
    return out


def write_csv(df: pd.DataFrame, path: Path, date_cols: list[str] | None = None) -> None:
    """Write a semicolon-delimited CSV that round-trips through loader.load_csv."""
    out = format_date_cols(df, date_cols or [])
    out.to_csv(path, sep=CSV_SEP, index=False, quoting=csv.QUOTE_NONNUMERIC)
