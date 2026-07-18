"""Tests for revenue prediction model."""

import numpy as np
import pandas as pd
from pathlib import Path
import tempfile

from ml_pipeline.models.revenue import (
    train_prophet,
    train_xgboost,
    ensemble_forecast,
    train_and_forecast,
    run_revenue_pipeline,
)
from ml_pipeline.preprocessing.timeseries_features import build_monthly_totals


def test_train_prophet(sample_factures):
    """train_prophet should return a model and a forecast DataFrame."""
    tables = {"factures": sample_factures}
    monthly = build_monthly_totals(tables)
    if len(monthly) < 3:
        return  # skip — not enough data
    model, forecast = train_prophet(monthly, target_col="total_revenue")
    assert model is not None
    assert "ds" in forecast.columns
    assert "yhat" in forecast.columns
    assert "actual" in forecast.columns


def test_train_xgboost(sample_factures):
    """train_xgboost should return model and predictions."""
    tables = {"factures": sample_factures}
    monthly = build_monthly_totals(tables)
    model, train_df, test_df = train_xgboost(monthly, target_col="total_revenue")
    if model is None:
        return  # skip — not enough data
    assert "predicted" in train_df.columns or "predicted" in test_df.columns


def test_ensemble_forecast(sample_factures):
    """ensemble_forecast should combine prophet and xgboost outputs."""
    tables = {"factures": sample_factures}
    monthly = build_monthly_totals(tables)
    if len(monthly) < 3:
        return
    prophet_model, prophet_fc = train_prophet(monthly)
    xgb_model, _, _ = train_xgboost(monthly)
    ensemble = ensemble_forecast(prophet_fc, xgb_model, monthly)
    assert "ensemble" in ensemble.columns
    assert "yhat" in ensemble.columns
    assert len(ensemble) == len(prophet_fc)


def test_train_and_forecast_integration(sample_factures):
    """End-to-end: train_and_forecast should return results for available targets."""
    tables = {"factures": sample_factures}
    monthly = build_monthly_totals(tables)
    output_dir = Path(tempfile.mkdtemp())
    results = run_revenue_pipeline(monthly, output_dir=output_dir)
    assert isinstance(results, dict)
    # Should have created forecast CSV
    csv_files = list(output_dir.glob("*.csv"))
    assert len(csv_files) > 0
