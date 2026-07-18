"""Tests for evaluation metrics."""

import numpy as np
import pytest
from ml_pipeline.utils.metrics import mae, mape, rmse


def test_mae():
    assert mae(np.array([1, 2, 3]), np.array([1, 2, 3])) == 0.0
    assert mae(np.array([1, 2]), np.array([3, 4])) == 2.0


def test_mape():
    assert mape(np.array([100, 200]), np.array([100, 200])) == 0.0
    result = mape(np.array([100, 200]), np.array([110, 180]))
    assert 5.0 < result < 15.0  # roughly 10% + 10% / 2 = 10%


def test_mape_handles_zeros():
    assert mape(np.array([0, 100]), np.array([0, 110])) == 10.0  # only counts non-zero


def test_rmse():
    assert rmse(np.array([1, 2, 3]), np.array([1, 2, 3])) == 0.0
    assert rmse(np.array([0, 0]), np.array([3, 4])) == pytest.approx(3.5355, rel=1e-3)
