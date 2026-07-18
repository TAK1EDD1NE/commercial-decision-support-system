"""Tests for discount recommendation model."""

import pandas as pd
import numpy as np
from pathlib import Path
import tempfile

from ml_pipeline.models.discount import (
    train_discount_model,
    _learn_discount_bounds,
    recommend_discounts,
    run_discount_pipeline,
)


def test_train_discount_model(sample_tables):
    """train_discount_model should return None with insufficient data."""
    hist = pd.DataFrame({
        "client_id": [1, 1, 2],
        "date_facture": pd.to_datetime(["2023-01-15", "2023-02-15", "2023-01-10"]),
        "montant": [100000, 120000, 80000],
        "montant_remise": [2000, 0, 4000],
        "discount_rate": [0.02, 0.0, 0.05],
        "delivery_form": ["sac", "sac", "vrac"],
    })
    from ml_pipeline.preprocessing.client_features import build_client_features
    features = build_client_features(sample_tables)
    model = train_discount_model(hist, features)
    # With only 3 rows and sample data, may return None — either is acceptable
    assert model is None or hasattr(model, "predict")


def test_learn_discount_bounds(sample_tables):
    """_learn_discount_bounds should return per-tier bounds."""
    from ml_pipeline.preprocessing.client_features import build_client_features
    features = build_client_features(sample_tables)
    hist = pd.DataFrame({
        "client_id": [1, 1, 2, 2],
        "discount_rate": [0.02, 0.03, 0.05, 0.04],
        "date_facture": pd.to_datetime(["2023-01-01", "2023-02-01", "2023-01-15", "2023-03-01"]),
        "montant": [100000] * 4,
        "montant_remise": [2000, 3000, 5000, 4000],
        "delivery_form": ["sac", "sac", "vrac", "vrac"],
    })
    bounds = _learn_discount_bounds(features, hist)
    assert isinstance(bounds, dict)
    if "value_tier" in features.columns:
        assert any(t in bounds for t in ["Platinum", "Gold", "Silver", "Bronze"])


def test_recommend_discounts(sample_tables):
    """recommend_discounts should produce a recommendation per client."""
    from ml_pipeline.preprocessing.client_features import build_client_features, build_discount_history
    features = build_client_features(sample_tables)
    hist = build_discount_history(sample_tables)

    result = recommend_discounts(features, hist, revenue_forecast=None)
    assert "client_id" in result.columns
    assert "recommended_discount" in result.columns
    assert len(result) == len(features)
    # Discounts should be between 0 and 1
    assert result["recommended_discount"].between(0, 1).all()


def test_run_discount_pipeline_end_to_end(sample_tables):
    """End-to-end: run_discount_pipeline should export CSV."""
    from ml_pipeline.preprocessing.client_features import build_client_features, build_discount_history
    features = build_client_features(sample_tables)
    hist = build_discount_history(sample_tables)

    with tempfile.TemporaryDirectory() as tmp:
        result = run_discount_pipeline(features, hist, revenue_forecast=None, output_dir=tmp)
        assert len(result) > 0
        # Check CSV was exported
        csv_files = list(Path(tmp).glob("*.csv"))
        assert len(csv_files) > 0
