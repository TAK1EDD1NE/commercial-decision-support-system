"""Tests for client segmentation model."""

import pandas as pd
import numpy as np
from pathlib import Path
import tempfile

from ml_pipeline.models.segmentation import (
    compute_rfm_scores,
    compute_revenue_level,
    compute_behavioral_clusters,
    run_segmentation,
)


def test_compute_rfm_scores(sample_tables):
    """RFM scores should be between 0 and 100."""
    from ml_pipeline.preprocessing.client_features import build_client_features
    features = build_client_features(sample_tables)
    result = compute_rfm_scores(features)
    assert "rfm_score" in result.columns
    assert result["rfm_score"].between(0, 100).all()


def test_compute_revenue_level(sample_tables):
    """Revenue level should classify each client."""
    from ml_pipeline.preprocessing.client_features import build_client_features
    features = build_client_features(sample_tables)
    result = compute_revenue_level(features)
    assert "revenue_level" in result.columns
    assert result["revenue_level"].isin(["high", "medium", "low", "unknown"]).all()


def test_compute_behavioral_clusters(sample_tables):
    """Behavioral clusters should assign each client to a cluster."""
    from ml_pipeline.preprocessing.client_features import build_client_features
    features = build_client_features(sample_tables)
    result = compute_behavioral_clusters(features, n_clusters=3)
    assert "behavioral_cluster" in result.columns
    # All clients should be assigned a cluster label
    assert result["behavioral_cluster"].notna().all()


def test_run_segmentation_end_to_end(sample_tables):
    """run_segmentation should produce a complete output with all columns."""
    from ml_pipeline.preprocessing.client_features import build_client_features
    features = build_client_features(sample_tables)
    with tempfile.TemporaryDirectory() as tmp:
        result = run_segmentation(features, output_dir=tmp)
        assert len(result) == len(features)
        for col in ["value_tier", "behavioral_cluster", "rfm_score", "revenue_level"]:
            assert col in result.columns
