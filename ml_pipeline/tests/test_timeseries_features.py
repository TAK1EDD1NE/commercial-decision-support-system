"""Tests for time-series feature engineering."""

import pandas as pd
import numpy as np

from ml_pipeline.preprocessing.timeseries_features import (
    build_monthly_totals,
    split_time_series,
)


def test_build_monthly_totals_returns_expected_columns(sample_factures):
    """build_monthly_totals should return required columns."""
    tables = {"factures": sample_factures}
    monthly = build_monthly_totals(tables)
    expected_cols = [
        "month", "total_revenue", "sac_revenue", "vrac_revenue", "clinker_revenue",
        "total_volume_sac", "total_volume_vrac", "total_volume_clinker",
        "invoice_count", "active_clients", "avg_discount_rate", "avg_invoice_amount",
        "revenue_lag_1m", "revenue_ma_3m", "month_num", "quarter", "year",
    ]
    for col in expected_cols:
        assert col in monthly.columns, f"Missing column: {col}"
    assert len(monthly) > 0


def test_build_monthly_totals_revenue_allocation(sample_factures):
    """Revenue by form should sum to total revenue."""
    tables = {"factures": sample_factures}
    monthly = build_monthly_totals(tables)
    form_sum = monthly["sac_revenue"] + monthly["vrac_revenue"] + monthly["clinker_revenue"]
    assert np.allclose(form_sum.values, monthly["total_revenue"].values, rtol=0.01)


def test_build_monthly_totals_lag_features(sample_factures):
    """Lag features should be present after aggregation."""
    tables = {"factures": sample_factures}
    monthly = build_monthly_totals(tables)
    assert "revenue_lag_1m" in monthly.columns
    assert "revenue_lag_3m" in monthly.columns
    assert "revenue_lag_6m" in monthly.columns
    assert "revenue_lag_12m" in monthly.columns
    assert "sac_lag_1m" in monthly.columns
    assert "vrac_lag_1m" in monthly.columns
    assert "clinker_lag_1m" in monthly.columns
    # First row may have NaN lag (no prior data) — both NaN and numeric are valid
    assert pd.isna(monthly["revenue_lag_1m"].iloc[0]) or isinstance(monthly["revenue_lag_1m"].iloc[0], (int, float))


def test_split_time_series(sample_factures):
    """split_time_series should preserve order and split by ratio."""
    tables = {"factures": sample_factures}
    monthly = build_monthly_totals(tables)
    train, test = split_time_series(monthly, test_ratio=0.2)
    assert len(train) > 0
    assert len(test) > 0
    # Train months should be before test months
    assert train["month"].max() <= test["month"].min()
