"""Time-series feature engineering for revenue forecasting."""

import pandas as pd
import numpy as np

from ml_pipeline.config import FORECAST_HORIZON


def build_monthly_totals(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Aggregate invoice data by month and delivery form.

    Returns a DataFrame with columns:
        month (datetime, first of month)
        total_revenue, sac_revenue, vrac_revenue, clinker_revenue
        total_volume_sac, total_volume_vrac, total_volume_clinker
        active_clients, invoice_count
        avg_discount_rate, avg_invoice_amount
    """
    factures = tables.get("factures", pd.DataFrame()).copy()
    if factures.empty:
        return pd.DataFrame()

    factures = factures[factures["annulle"] != 1].copy()
    if factures.empty:
        return pd.DataFrame()

    factures["month"] = factures["date_facture"].dt.to_period("M").dt.to_timestamp()

    # Per-form revenues using proportional allocation
    factures["total_volume"] = (
        factures.get("qt_sac", 0).fillna(0)
        + factures.get("qt_vrac", 0).fillna(0)
        + factures.get("qt_clinker", 0).fillna(0)
    )

    def _alloc_form_rev(row: pd.Series, form_col: str) -> float:
        vol = row.get(form_col, 0) or 0
        total = row["total_volume"]
        if total > 0:
            return row["montant_ttc"] * (vol / total)
        # No volume data — distribute evenly across the three forms
        return row["montant_ttc"] / 3.0

    factures["sac_revenue"] = factures.apply(
        lambda r: _alloc_form_rev(r, "qt_sac"), axis=1
    )
    factures["vrac_revenue"] = factures.apply(
        lambda r: _alloc_form_rev(r, "qt_vrac"), axis=1
    )
    factures["clinker_revenue"] = factures.apply(
        lambda r: _alloc_form_rev(r, "qt_clinker"), axis=1
    )

    # Discount rate per invoice
    factures["discount_rate"] = np.where(
        factures["montant"] > 0,
        factures["montant_remise"].fillna(0) / factures["montant"],
        0.0,
    )

    # Aggregate by month
    monthly = factures.groupby("month").agg(
        total_revenue=("montant_ttc", "sum"),
        sac_revenue=("sac_revenue", "sum"),
        vrac_revenue=("vrac_revenue", "sum"),
        clinker_revenue=("clinker_revenue", "sum"),
        total_volume_sac=("qt_sac", "sum"),
        total_volume_vrac=("qt_vrac", "sum"),
        total_volume_clinker=("qt_clinker", "sum"),
        invoice_count=("facture_id", "nunique"),
        active_clients=("client_id", "nunique"),
        avg_discount_rate=("discount_rate", "mean"),
        avg_invoice_amount=("montant_ttc", "mean"),
    ).reset_index()

    monthly = monthly.sort_values("month").reset_index(drop=True)
    monthly = _add_lag_features(monthly)
    monthly = _add_rolling_features(monthly)
    return monthly


def _add_lag_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add lagged revenue features (t-1, t-3, t-6, t-12 months)."""
    for lag in [1, 3, 6, 12]:
        df[f"revenue_lag_{lag}m"] = df["total_revenue"].shift(lag)
        df[f"sac_lag_{lag}m"] = df["sac_revenue"].shift(lag)
        df[f"vrac_lag_{lag}m"] = df["vrac_revenue"].shift(lag)
        df[f"clinker_lag_{lag}m"] = df["clinker_revenue"].shift(lag)
    return df


def _add_rolling_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add rolling statistics: 3-month and 6-month moving averages."""
    for window in [3, 6]:
        df[f"revenue_ma_{window}m"] = df["total_revenue"].rolling(window).mean()
        df[f"revenue_std_{window}m"] = df["total_revenue"].rolling(window).std()
    # Calendar features
    df["month_num"] = df["month"].dt.month
    df["quarter"] = df["month"].dt.quarter
    df["year"] = df["month"].dt.year
    return df


def split_time_series(df: pd.DataFrame, test_ratio: float = 0.2) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split a time-ordered DataFrame into train/test by date."""
    df = df.sort_values("month").reset_index(drop=True)
    split_idx = int(len(df) * (1 - test_ratio))
    return df.iloc[:split_idx].copy(), df.iloc[split_idx:].copy()
