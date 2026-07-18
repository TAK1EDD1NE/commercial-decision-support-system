"""Evaluation metrics for all models."""

import numpy as np


def mae(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Mean Absolute Error."""
    return float(np.mean(np.abs(y_true - y_pred)))


def mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Mean Absolute Percentage Error. Returns percentage (e.g. 12.5 for 12.5%)."""
    mask = y_true != 0
    if not mask.any():
        return 0.0
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100)


def rmse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Root Mean Squared Error."""
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2)))


def all_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    """Return all metrics as a dict."""
    return {
        "mae": mae(y_true, y_pred),
        "mape": mape(y_true, y_pred),
        "rmse": rmse(y_true, y_pred),
    }
