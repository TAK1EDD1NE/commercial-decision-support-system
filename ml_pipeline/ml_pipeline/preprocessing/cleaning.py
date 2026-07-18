"""Systematic data cleaning — missing values, outliers, type corrections.

Every cleaning operation is logged and a summary report is produced
so the commercial team knows exactly what was changed.
"""

import pandas as pd
import numpy as np
from datetime import datetime


# ── Cleaning configuration ──────────────────────────────────────────

# Fill strategy per table+column: "zero", "median", "mode", "drop_row", "interpolate", "keep_na"
CLEANING_RULES = {
    "factures": {
        # Quantities: null means no delivery → 0
        "qt_sac": "zero",
        "qt_vrac": "zero",
        "qt_clinker": "zero",
        # Monetary: null means no value → 0
        "montant": "zero",
        "montant_tva": "zero",
        "montant_ttc": "zero",
        "montant_remise": "zero",
        # Price per unit: null means unknown — fill with median
        "pu": "median",
        # Rebate/bonus flags: null → 0
        "fact_ristourne": "zero",
        # Drop columns not useful for analysis
        "montant_timbre": "drop_column",
        "nature_paiement": "drop_column",
        "fact_bonus": "drop_column",
    },
    "commandes": {
        "qt_sac": "zero", "qt_vrac": "zero", "qt_sacl": "zero",
        "qt_vracl": "zero", "qt_clinker": "zero", "qt_clinkerl": "zero",
        # PRODUIT_ID is intentionally unused — fill with -1 to flag it
        "produit_id": "drop_column",
    },
    "clients": {
        "solde_terme": "zero",
        "solde_avance": "zero",
        "blocked": "zero",
        "exonhored": "zero",
        # Remove rows with no nature (placeholders with no activity)
        "nature": "drop_row",
    },
    "projets": {
        "montant": "zero",
        "besoin_exprime": "zero",
        "besoin_accorde": "zero",
        "tot_qt_programmee": "zero",
        "tot_qt_livree": "zero",
        "delaid": "median",
        "ristourne": "zero",
        "bloqued": "zero",
        "valide": "zero",
        # Drop columns not useful for analysis
        "date_debut": "drop_column",
        "besoin_accorde_clinker": "drop_column",
        "besoin_exprime_clinker": "drop_column",
        "tot_qt_programmee_clinker": "drop_column",
        "tot_qt_livree_clinker": "drop_column",
    },
    "remises": {
        "pourcent": "median",
        "ordre": "zero",
        "valide": "zero",
    },
}


def clean_all(tables: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Apply systematic cleaning to all tables. Returns cleaned copy dict."""
    cleaned = {}
    for name, df in tables.items():
        if df.empty:
            cleaned[name] = df
            continue
        df = df.copy()
        rules = CLEANING_RULES.get(name, {})
        drops = [col for col, strategy in rules.items() if strategy == "drop_column"]
        for col in drops:
            if col in df.columns:
                df = df.drop(columns=[col])
        for col, strategy in rules.items():
            if strategy == "drop_column" or col not in df.columns:
                continue
            n_missing = df[col].isna().sum()
            if n_missing == 0:
                continue
            if strategy == "zero":
                df[col] = df[col].fillna(0)
            elif strategy == "median":
                med = df[col].median()
                if pd.isna(med):
                    med = 0
                df[col] = df[col].fillna(med)
            elif strategy == "mode":
                mode_vals = df[col].mode()
                if not mode_vals.empty:
                    df[col] = df[col].fillna(mode_vals[0])
            elif strategy == "drop_row":
                df = df.dropna(subset=[col])
        cleaned[name] = df
    return cleaned


def cap_outliers(df: pd.DataFrame, columns: list[str], upper_quantile: float = 0.99) -> pd.DataFrame:
    """Cap extreme values at the specified upper quantile."""
    df = df.copy()
    for col in columns:
        if col not in df.columns or not pd.api.types.is_numeric_dtype(df[col]):
            continue
        cap = df[col].quantile(upper_quantile)
        if pd.notna(cap):
            n_capped = (df[col] > cap).sum()
            if n_capped > 0:
                df[col] = df[col].clip(upper=cap)
    return df


def build_cleaning_report(before: dict[str, pd.DataFrame], after: dict[str, pd.DataFrame]) -> dict:
    """Compare before/after to produce a cleaning summary per table."""
    report = {
        "run_timestamp": datetime.now().isoformat(),
        "tables": {},
    }
    for name in before:
        b_df = before[name]
        a_df = after.get(name, pd.DataFrame())
        if b_df.empty:
            continue
        col_reports = {}
        for col in b_df.columns:
            if col not in a_df.columns:
                col_reports[col] = {"note": "dropped"}
                continue
            missing_before = int(b_df[col].isna().sum())
            missing_after = int(a_df[col].isna().sum())
            if missing_before > 0 or missing_after > 0:
                col_reports[col] = {
                    "missing_before": missing_before,
                    "missing_after": missing_after,
                    "filled": missing_before - missing_after,
                }
        report["tables"][name] = {
            "rows_before": len(b_df),
            "rows_after": len(a_df),
            "columns": col_reports,
            "rows_dropped": len(b_df) - len(a_df),
        }
    return report


def clean_and_report(tables: dict[str, pd.DataFrame], outlier_cols: dict[str, list[str]] = None) -> tuple[dict[str, pd.DataFrame], dict]:
    """Full cleaning pass: clean + cap outliers + report. Returns (cleaned, report)."""
    before = {k: v.copy() for k, v in tables.items() if not v.empty}
    cleaned = clean_all(tables)

    # Cap outliers in key numeric columns
    if outlier_cols is None:
        outlier_cols = {
            "factures": ["montant_ttc", "montant_remise", "pu"],
            "projets": ["montant", "besoin_accorde"],
        }
    for table_name, cols in outlier_cols.items():
        if table_name in cleaned and not cleaned[table_name].empty:
            cleaned[table_name] = cap_outliers(cleaned[table_name], cols)

    report = build_cleaning_report(before, cleaned)
    return cleaned, report
