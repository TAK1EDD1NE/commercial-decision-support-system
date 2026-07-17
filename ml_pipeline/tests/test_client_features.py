"""Tests for client feature engineering."""

import pandas as pd
import numpy as np

from ml_pipeline.preprocessing.client_features import build_client_features, build_discount_history


def test_build_client_features_returns_expected_columns(sample_tables):
    """build_client_features should return clients with derived features."""
    features = build_client_features(sample_tables)
    assert "client_id" in features.columns
    assert "total_revenue" in features.columns
    assert "recency_months" in features.columns
    assert "value_tier" in features.columns
    assert "delivery_ratio" in features.columns
    assert "total_volume" in features.columns


def test_build_client_features_value_tiers(sample_tables):
    """Value tiers should be assigned based on total_revenue ranking."""
    features = build_client_features(sample_tables)
    # Client 2 has highest total_revenue (150000+80000=230000)
    client2_tier = features.loc[features["client_id"] == 2, "value_tier"].values[0]
    assert client2_tier in ("Platinum", "Gold")


def test_build_client_features_empty_tables():
    """Should return empty DataFrame when clients table is empty."""
    features = build_client_features({})
    assert features.empty


def test_build_discount_history(sample_factures):
    """build_discount_history should return rows where montant_remise > 0."""
    tables = {"factures": sample_factures}
    dh = build_discount_history(tables)
    assert all(dh["montant_remise"] > 0)
    assert "discount_rate" in dh.columns
    assert all(0 <= dh["discount_rate"].values)  # rates should be non-negative


def test_build_discount_history_no_discounts(sample_factures):
    """Should return empty DataFrame when no discounts exist."""
    no_disc = sample_factures.copy()
    no_disc["montant_remise"] = 0
    dh = build_discount_history({"factures": no_disc})
    assert dh.empty
