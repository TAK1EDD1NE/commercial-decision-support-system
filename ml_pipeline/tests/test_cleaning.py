"""Tests for data cleaning module."""

import pandas as pd
import numpy as np

from ml_pipeline.preprocessing.cleaning import (
    clean_all,
    cap_outliers,
    build_cleaning_report,
    clean_and_report,
)


def test_clean_all_fills_zero():
    """Numeric columns with missing values should be filled with 0."""
    df = pd.DataFrame({"montant_ttc": [100, None, 200], "qt_sac": [10.0, None, 0.0]})
    tables = {"factures": df}
    cleaned = clean_all(tables)
    assert cleaned["factures"]["montant_ttc"].isna().sum() == 0
    assert cleaned["factures"]["montant_ttc"].iloc[1] == 0.0
    assert cleaned["factures"]["qt_sac"].iloc[1] == 0.0


def test_clean_all_fills_median():
    """Columns with median strategy should be filled with column median."""
    df = pd.DataFrame({"pu": [100, 200, None, 300]})
    tables = {"factures": df}
    cleaned = clean_all(tables)
    assert cleaned["factures"]["pu"].isna().sum() == 0
    # Median of [100, 200, 300] = 200
    assert cleaned["factures"]["pu"].iloc[2] == 200.0


def test_clean_all_drops_column():
    """Columns with drop_column strategy should be removed."""
    df = pd.DataFrame({"produit_id": [None, None], "qt_sac": [10, 20]})
    tables = {"commandes": df}
    cleaned = clean_all(tables)
    assert "produit_id" not in cleaned["commandes"].columns


def test_clean_all_drops_row():
    """Rows with null in drop_row column should be removed."""
    df = pd.DataFrame({"nature": ["01", None, "02", None], "client_id": [1, 2, 3, 4]})
    tables = {"clients": df}
    cleaned = clean_all(tables)
    assert len(cleaned["clients"]) == 2
    assert cleaned["clients"]["nature"].isna().sum() == 0


def test_clean_all_projets_drops_extra_columns():
    """Projets cleaning should drop the clinker and date_debut columns."""
    df = pd.DataFrame({
        "projet_id": [1],
        "montant": [500000],
        "date_debut": [pd.NaT],
        "besoin_exprime_clinker": [None],
        "besoin_accorde_clinker": [None],
        "tot_qt_programmee_clinker": [None],
        "tot_qt_livree_clinker": [None],
    })
    tables = {"projets": df}
    cleaned = clean_all(tables)
    for col in ["date_debut", "besoin_exprime_clinker", "besoin_accorde_clinker",
                "tot_qt_programmee_clinker", "tot_qt_livree_clinker"]:
        assert col not in cleaned["projets"].columns, f"{col} should be dropped"
    assert "projet_id" in cleaned["projets"].columns
    assert "montant" in cleaned["projets"].columns


def test_cap_outliers():
    """cap_outliers should cap values above the upper quantile."""
    df = pd.DataFrame({"montant_ttc": [100, 200, 300, 100000]})
    capped = cap_outliers(df, ["montant_ttc"], upper_quantile=0.95)
    # 100000 should be capped to near 300 (the 3rd value is the 95th percentile of 4 values)
    assert capped["montant_ttc"].max() < 100000


def test_build_cleaning_report():
    """Cleaning report should document what was filled."""
    before = {"test": pd.DataFrame({"a": [1, None, 3]})}
    after = {"test": pd.DataFrame({"a": [1, 0, 3]})}
    report = build_cleaning_report(before, after)
    assert "test" in report["tables"]
    assert report["tables"]["test"]["columns"]["a"]["filled"] == 1


def test_clean_and_report_integration():
    """clean_and_report should return both cleaned data and a report dict."""
    tables = {
        "factures": pd.DataFrame({
            "montant_ttc": [100, None, 300, 999999],
            "qt_sac": [10.0, None, 30.0, 0.0],
            "pu": [100, 200, None, 400],
        }),
        "commandes": pd.DataFrame({
            "produit_id": [None, None],
            "qt_sac": [10, 20],
        }),
    }
    cleaned, report = clean_and_report(tables)
    assert "factures" in cleaned
    assert "commandes" in cleaned
    assert "produit_id" not in cleaned["commandes"].columns
    assert cleaned["factures"]["montant_ttc"].isna().sum() == 0
    # Report should exist
    assert "tables" in report
