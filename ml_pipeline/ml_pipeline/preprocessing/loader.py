"""Load and clean all CSV data files."""

from pathlib import Path

import pandas as pd

from ml_pipeline.config import (
    CSV_FILES,
    ALL_COLUMN_MAPS,
    DATE_COLUMNS,
    DATE_FORMAT,
)


def load_csv(path: Path, rename_map: dict | None = None, date_cols: list[str] | None = None) -> pd.DataFrame:
    """Load a single semicolon-delimited CSV, rename columns, parse dates."""
    df = pd.read_csv(path, sep=";", dtype=str)
    df.columns = [c.strip() for c in df.columns]
    if rename_map:
        df = df.rename(columns=rename_map)
        df = df[[c for c in rename_map.values() if c in df.columns]]
    if date_cols:
        for col in date_cols:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], format=DATE_FORMAT, errors="coerce")
    # Convert numeric columns. pandas removed errors="ignore" from to_numeric in
    # 2.3, so reproduce it: only coerce the column if every value converts,
    # otherwise leave the original string column untouched.
    for col in df.columns:
        if col not in (date_cols or []):
            try:
                df[col] = pd.to_numeric(df[col])
            except (ValueError, TypeError):
                pass
    return df


def load_all_csvs(data_dir: str | Path) -> dict[str, pd.DataFrame]:
    """Load all known CSVs from data_dir. Returns dict of table_name -> DataFrame."""
    data_dir = Path(data_dir)
    tables = {}
    for name, filename in CSV_FILES.items():
        path = data_dir / filename
        if not path.exists():
            print(f"[WARN] Missing file: {path}")
            tables[name] = pd.DataFrame()
            continue
        rename_map = ALL_COLUMN_MAPS.get(name)
        date_cols = DATE_COLUMNS.get(name)
        tables[name] = load_csv(path, rename_map, date_cols)
        print(f"[OK] Loaded {name}: {len(tables[name])} rows, {len(tables[name].columns)} cols")
    return tables


def filter_invoices(df_factures: pd.DataFrame, keep_cancelled: bool = False) -> pd.DataFrame:
    """Filter invoices. If keep_cancelled=False, drop rows with annulle==1."""
    if not keep_cancelled and "annulle" in df_factures.columns:
        return df_factures[df_factures["annulle"] != 1].copy()
    return df_factures.copy()
