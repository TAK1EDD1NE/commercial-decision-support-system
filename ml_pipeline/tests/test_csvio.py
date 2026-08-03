"""Tests for the CSV read/write helpers (no live DB)."""

import pandas as pd

from ml_pipeline.csvio import append_and_dedupe, watermark_from_csv, write_csv
from ml_pipeline.preprocessing.loader import load_csv


def test_watermark_from_csv(tmp_path):
    p = tmp_path / "factures.csv"
    p.write_text(
        '"FACTURE_ID";"DATE_FACTURE"\n'
        "1;2026-05-01 00:00:00.000\n"
        "2;2026-06-15 00:00:00.000\n",
        encoding="utf-8",
    )
    assert watermark_from_csv(p, "DATE_FACTURE") == pd.Timestamp("2026-06-15")


def test_watermark_missing_file_is_none(tmp_path):
    assert watermark_from_csv(tmp_path / "nope.csv", "DATE_FACTURE") is None


def test_append_and_dedupe_keeps_latest():
    existing = pd.DataFrame({"FACTURE_ID": [1, 2], "MONTANT": [100.0, 200.0]})
    new = pd.DataFrame({"FACTURE_ID": [2, 3], "MONTANT": [999.0, 300.0]})
    out = append_and_dedupe(existing, new, "FACTURE_ID")
    assert len(out) == 3
    assert out.loc[out["FACTURE_ID"] == 2, "MONTANT"].iloc[0] == 999.0


def test_write_csv_roundtrips_through_loader(tmp_path):
    df = pd.DataFrame({
        "FACTURE_ID": [1],
        "DATE_FACTURE": pd.to_datetime(["2026-06-15"]),
        "MONTANT": [1234.5],
    })
    p = tmp_path / "factures.csv"
    write_csv(df, p, date_cols=["DATE_FACTURE"])
    loaded = load_csv(
        p,
        rename_map={"FACTURE_ID": "facture_id", "DATE_FACTURE": "date_facture", "MONTANT": "montant"},
        date_cols=["date_facture"],
    )
    assert loaded["date_facture"].iloc[0] == pd.Timestamp("2026-06-15")
    assert loaded["montant"].iloc[0] == 1234.5
