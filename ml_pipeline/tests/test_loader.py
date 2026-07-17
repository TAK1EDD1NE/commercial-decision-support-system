"""Tests for the CSV loader module."""

import pandas as pd
from pathlib import Path
import tempfile

from ml_pipeline.preprocessing.loader import load_csv, load_all_csvs, filter_invoices


def test_load_csv_renames_columns(tmp_path):
    """load_csv should rename columns using the rename_map."""
    csv_content = '"CLIENT_ID";"CODE"\n1;A001\n2;A002\n'
    csv_path = tmp_path / "test.csv"
    csv_path.write_text(csv_content, encoding="utf-8")
    rename_map = {"CLIENT_ID": "client_id", "CODE": "code"}
    df = load_csv(csv_path, rename_map=rename_map)
    assert list(df.columns) == ["client_id", "code"]
    assert len(df) == 2


def test_load_csv_date_parsing(tmp_path):
    """load_csv should parse date columns."""
    csv_content = '"FACTURE_ID";"DATE_FACTURE"\n1;2023-01-15 00:00:00.000\n'
    csv_path = tmp_path / "test.csv"
    csv_path.write_text(csv_content, encoding="utf-8")
    rename_map = {"FACTURE_ID": "facture_id", "DATE_FACTURE": "date_facture"}
    df = load_csv(csv_path, rename_map=rename_map, date_cols=["date_facture"])
    assert df["date_facture"].dtype == "datetime64[ns]"


def test_filter_invoices_removes_cancelled(sample_factures):
    """filter_invoices should drop rows where annulle == 1."""
    df_with_cancelled = sample_factures.copy()
    df_with_cancelled.loc[0, "annulle"] = 1
    result = filter_invoices(df_with_cancelled, keep_cancelled=False)
    assert len(result) == len(sample_factures) - 1
    assert 1 not in result["annulle"].values


def test_filter_invoices_keeps_cancelled(sample_factures):
    """filter_invoices with keep_cancelled=True should keep all rows."""
    df_with_cancelled = sample_factures.copy()
    df_with_cancelled.loc[0, "annulle"] = 1
    result = filter_invoices(df_with_cancelled, keep_cancelled=True)
    assert len(result) == len(sample_factures)


def test_load_all_csvs_handles_missing(tmp_path):
    """load_all_csvs should return empty DataFrame for missing files."""
    tables = load_all_csvs(tmp_path)
    assert isinstance(tables, dict)
    assert all(isinstance(v, pd.DataFrame) for v in tables.values())
