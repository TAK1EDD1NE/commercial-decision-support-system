"""Discount recommendation model — XGBoost + optimization layer."""

import pandas as pd
import numpy as np
import xgboost as xgb
import joblib
from pathlib import Path

from ml_pipeline.config import MODELS_DIR, DEFAULT_MIN_DISCOUNT, DEFAULT_MAX_DISCOUNT
from ml_pipeline.models.base import save_run_summary


def train_discount_model(discount_history: pd.DataFrame, client_features: pd.DataFrame) -> xgb.XGBRegressor | None:
    """Train XGBoost to predict discount rate from client + context features.

    Returns trained model or None if insufficient data.
    """
    if discount_history.empty or client_features.empty:
        return None

    # Merge discount history with client features
    df = discount_history.merge(
        client_features[["client_id", "value_tier", "total_revenue", "total_volume"]],
        on="client_id", how="left"
    )
    df["month"] = df["date_facture"].dt.month
    df["quarter"] = df["date_facture"].dt.quarter

    # Encode value tier
    tier_map = {"Platinum": 4, "Gold": 3, "Silver": 2, "Bronze": 1}
    if "value_tier" in df.columns:
        df["tier_encoded"] = df["value_tier"].map(tier_map).fillna(1)

    # Feature engineering
    if "total_revenue" in df.columns:
        df["log_revenue"] = np.log1p(df["total_revenue"].fillna(0))
    if "total_volume" in df.columns:
        df["log_volume"] = np.log1p(df["total_volume"].fillna(0))

    # Target
    df = df.dropna(subset=["discount_rate"]).copy()
    if len(df) < 50:
        return None

    feature_cols = ["month", "quarter", "tier_encoded", "log_revenue", "log_volume"]
    feature_cols = [c for c in feature_cols if c in df.columns]

    X = df[feature_cols].values
    y = np.clip(df["discount_rate"].values, 0, 0.5)  # cap outliers at 50%

    model = xgb.XGBRegressor(
        n_estimators=150,
        max_depth=3,
        learning_rate=0.1,
        subsample=0.8,
        random_state=42,
    )
    model.fit(X, y)

    joblib.dump(model, MODELS_DIR / "discount_xgb.pkl")
    return model


def _learn_discount_bounds(client_features: pd.DataFrame, discount_history: pd.DataFrame) -> dict:
    """Learn min/max discount bounds per value tier from historical data.

    Returns dict: {tier: {"min": float, "max": float}}
    """
    if discount_history.empty or "value_tier" not in client_features.columns:
        return {}

    merged = discount_history.merge(
        client_features[["client_id", "value_tier"]], on="client_id", how="left"
    )
    bounds = {}
    for tier in ["Platinum", "Gold", "Silver", "Bronze"]:
        tier_data = merged[merged["value_tier"] == tier]["discount_rate"]
        if len(tier_data) > 5:
            bounds[tier] = {
                "min": float(tier_data.min()),
                "max": float(tier_data.quantile(0.95)),
            }
        else:
            bounds[tier] = {"min": DEFAULT_MIN_DISCOUNT, "max": DEFAULT_MAX_DISCOUNT}
    return bounds


def recommend_discounts(
    client_features: pd.DataFrame,
    discount_history: pd.DataFrame,
    revenue_forecast: dict | None = None,
) -> pd.DataFrame:
    """Generate discount recommendations for each client.

    Returns DataFrame with client_id, recommended_discount, min_bound, max_bound.
    """
    model = train_discount_model(discount_history, client_features)
    bounds = _learn_discount_bounds(client_features, discount_history)

    df = client_features.copy()
    df["month"] = pd.Timestamp.now().month
    df["quarter"] = pd.Timestamp.now().quarter

    tier_map = {"Platinum": 4, "Gold": 3, "Silver": 2, "Bronze": 1}
    if "value_tier" in df.columns:
        df["tier_encoded"] = df["value_tier"].map(tier_map).fillna(1)
    else:
        df["tier_encoded"] = 1
        df["value_tier"] = "Bronze"

    if "total_revenue" in df.columns:
        df["log_revenue"] = np.log1p(df["total_revenue"].fillna(0))
    else:
        df["log_revenue"] = 0
    if "total_volume" in df.columns:
        df["log_volume"] = np.log1p(df["total_volume"].fillna(0))
    else:
        df["log_volume"] = 0

    # Default recommendation if no model
    df["recommended_discount"] = 0.0

    if model is not None:
        feature_cols = ["month", "quarter", "tier_encoded", "log_revenue", "log_volume"]
        feature_cols = [c for c in feature_cols if c in df.columns]
        X = df[feature_cols].values
        df["model_prediction"] = model.predict(X)

        # Apply learned bounds per tier
        for tier in ["Platinum", "Gold", "Silver", "Bronze"]:
            mask = df["value_tier"] == tier
            tier_bounds = bounds.get(tier, {"min": 0.0, "max": 0.15})
            df.loc[mask, "recommended_discount"] = df.loc[mask, "model_prediction"].clip(
                tier_bounds["min"], tier_bounds["max"]
            )
    else:
        # Fallback: use historical averages per client
        avg_discounts = discount_history.groupby("client_id")["discount_rate"].mean().to_dict()
        df["recommended_discount"] = df["client_id"].map(avg_discounts).fillna(0.0)

    # Optional: revenue forecast adjustment
    if revenue_forecast and "total_revenue" in revenue_forecast:
        # Simple: if total forecast < rolling average, lean +0.5%
        forecast_total = revenue_forecast.get("total_revenue", {}).get("ensemble", 0)
        if isinstance(forecast_total, pd.Series) and len(forecast_total) > 0:
            avg_forecast = forecast_total.mean()
            hist_avg = df["total_revenue"].mean() if "total_revenue" in df.columns else 1
            if avg_forecast < hist_avg * 0.9:  # 10% below historical
                df["recommended_discount"] = (df["recommended_discount"] + 0.005).clip(0, 0.5)

    df["min_discount"] = 0.0
    df["max_discount"] = df["value_tier"].map(
        {t: b["max"] for t, b in bounds.items()}
    ).fillna(DEFAULT_MAX_DISCOUNT)

    result = df[
        ["client_id", "value_tier", "recommended_discount", "min_discount", "max_discount"]
    ].copy()
    result["recommended_discount_pct"] = (result["recommended_discount"] * 100).round(1)

    return result


def run_discount_pipeline(
    client_features: pd.DataFrame,
    discount_history: pd.DataFrame,
    revenue_forecast: dict | None = None,
    output_dir: str | Path = None,
) -> pd.DataFrame:
    """Run full discount recommendation pipeline and export outputs."""
    output_dir = Path(output_dir) if output_dir else MODELS_DIR.parent / "outputs" / "discounts"
    output_dir.mkdir(parents=True, exist_ok=True)

    result = recommend_discounts(client_features, discount_history, revenue_forecast)
    result.to_csv(output_dir / "discount_recs_latest.csv", index=False)

    save_run_summary(output_dir, {
        "model": "discount_recommendation",
        "n_clients": len(result),
        "avg_recommended": float(result["recommended_discount"].mean()),
        "median_recommended": float(result["recommended_discount"].median()),
    })

    return result
