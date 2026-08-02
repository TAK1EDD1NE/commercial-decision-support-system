"""Revenue prediction model — Prophet + XGBoost ensemble."""

import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from prophet import Prophet
from prophet.serialize import model_to_json
import xgboost as xgb
import joblib

from ml_pipeline.config import MODELS_DIR, FORECAST_HORIZON
from ml_pipeline.utils.metrics import all_metrics, mape
from ml_pipeline.models.base import save_run_summary

warnings.filterwarnings("ignore", category=FutureWarning)


def train_prophet(
    monthly_df: pd.DataFrame,
    target_col: str = "total_revenue",
    forecast_months: int = FORECAST_HORIZON,
) -> tuple[Prophet, pd.DataFrame]:
    """Train a Prophet model on one revenue time series.

    Returns (model, forecast_df_with_actuals).
    """
    # Prophet requires columns 'ds' (date) and 'y' (value)
    prophet_df = monthly_df[["month", target_col]].rename(
        columns={"month": "ds", target_col: "y"}
    ).dropna().copy()

    model = Prophet(
        yearly_seasonality=True,
        weekly_seasonality=False,
        daily_seasonality=False,
        seasonality_mode="multiplicative",
        changepoint_prior_scale=0.05,
    )
    model.add_seasonality(name="quarterly", period=91.25, fourier_order=5)
    model.fit(prophet_df)

    future = model.make_future_dataframe(periods=forecast_months, freq="MS")
    forecast = model.predict(future)

    # Merge with actuals
    forecast = forecast.merge(
        prophet_df, on="ds", how="left"
    ).rename(columns={"y": "actual"})

    return model, forecast


def train_xgboost(
    monthly_df: pd.DataFrame,
    target_col: str = "total_revenue",
) -> tuple[xgb.XGBRegressor | None, pd.DataFrame, pd.DataFrame]:
    """Train an XGBoost regressor using lag/rolling features.

    Returns (model, train_df, test_df).
    """
    # Features that require knowing the predicted month's data — exclude them
    # from XGBoost since they won't be available for true future forecasts.
    _leaky = {"invoice_count", "active_clients", "avg_discount_rate", "avg_invoice_amount"}

    feature_cols = [
        c for c in monthly_df.columns
        if c not in ("month", "total_revenue", "sac_revenue", "vrac_revenue", "clinker_revenue")
        and not c.startswith("total_volume")
        and c not in _leaky
    ]
    # Only keep feature columns that have at least some non-NaN values
    feature_cols = [c for c in feature_cols if monthly_df[c].notna().sum() > 3]

    df = monthly_df.dropna(subset=feature_cols + [target_col]).copy()
    # Use time-ordered split
    split = int(len(df) * 0.8)
    train_df = df.iloc[:split]
    test_df = df.iloc[split:]

    if len(train_df) < 10:
        # Not enough data — return dummy
        return None, train_df, test_df

    X_train = train_df[feature_cols].values
    y_train = train_df[target_col].values
    X_test = test_df[feature_cols].values
    y_test = test_df[target_col].values

    model = xgb.XGBRegressor(
        n_estimators=200,
        max_depth=4,
        learning_rate=0.1,
        subsample=0.8,
        random_state=42,
    )
    model.fit(X_train, y_train)

    train_df = train_df.assign(predicted=model.predict(X_train))
    test_df = test_df.assign(predicted=model.predict(X_test))

    return model, train_df, test_df


def _compute_future_features(
    future_months: pd.Series,
    hist_df: pd.DataFrame,
    feature_cols: list[str],
) -> pd.DataFrame:
    """Build feature vectors for future months from known historical data.

    Extends the historical df with future months (revenue = NaN), then applies
    the same lag/rolling/calendar logic as timeseries_features.  The shift()
    and rolling() calls naturally reference the known historical rows.
    """
    hist = hist_df.copy()

    # Build a skeleton future df — only the columns needed for feature computation
    future = pd.DataFrame({"month": pd.to_datetime(list(future_months))})
    skeleton_cols = [
        "total_revenue", "sac_revenue", "vrac_revenue", "clinker_revenue",
        "total_volume_sac", "total_volume_vrac", "total_volume_clinker",
        "invoice_count", "active_clients", "avg_discount_rate", "avg_invoice_amount",
    ]
    for col in skeleton_cols:
        if col in hist.columns:
            future[col] = np.nan

    combined = (
        pd.concat([hist, future], ignore_index=True)
        .sort_values("month")
        .reset_index(drop=True)
    )

    # Same logic as _add_lag_features in timeseries_features.py
    for lag in (1, 3, 6, 12):
        combined[f"revenue_lag_{lag}m"] = combined["total_revenue"].shift(lag)
        combined[f"sac_lag_{lag}m"] = combined["sac_revenue"].shift(lag)
        combined[f"vrac_lag_{lag}m"] = combined["vrac_revenue"].shift(lag)
        combined[f"clinker_lag_{lag}m"] = combined["clinker_revenue"].shift(lag)

    # Same logic as _add_rolling_features — BUT shift by 1 so the window
    # looks at known historical rows only (the future month's own revenue is NaN).
    for w in (3, 6):
        combined[f"revenue_ma_{w}m"] = combined["total_revenue"].shift(1).rolling(w).mean()
        combined[f"revenue_std_{w}m"] = combined["total_revenue"].shift(1).rolling(w).std()

    combined["month_num"] = combined["month"].dt.month
    combined["quarter"] = combined["month"].dt.quarter
    combined["year"] = combined["month"].dt.year

    result = combined.iloc[len(hist):]
    keep = {"month"} | {c for c in feature_cols if c in result.columns}
    return result[sorted(keep)]


def ensemble_forecast(
    prophet_forecast: pd.DataFrame,
    xgb_model: xgb.XGBRegressor | None,
    monthly_df: pd.DataFrame,
    target_col: str = "total_revenue",
    prophet_weight: float = 0.5,
) -> pd.DataFrame:
    """Combine Prophet and XGBoost forecasts via weighted average.

    Prophet gives future predictions; XGBoost predicts wherever it has features.
    Where both exist, blend. Where only one exists, use that.
    """
    result = prophet_forecast[["ds", "yhat", "yhat_lower", "yhat_upper", "actual"]].copy()
    result.rename(columns={"ds": "month"}, inplace=True)

    if xgb_model is not None:
        _leaky = {"invoice_count", "active_clients", "avg_discount_rate", "avg_invoice_amount"}
        feature_cols = [c for c in monthly_df.columns
                        if c not in ("month", "total_revenue", "sac_revenue", "vrac_revenue", "clinker_revenue")
                        and not c.startswith("total_volume")
                        and c not in _leaky]
        feature_cols = [c for c in feature_cols if monthly_df[c].notna().sum() > 3]

        # Build features for future months that aren't in the historical df
        future_months = result[~result["month"].isin(monthly_df["month"])]["month"]
        if len(future_months) > 0:
            future_df = _compute_future_features(future_months, monthly_df, feature_cols)
            if not future_df.empty:
                monthly_df = pd.concat(
                    [monthly_df, future_df], ignore_index=True
                ).drop_duplicates(subset="month")

        # Align monthly_df rows with result rows by month
        merged = result.merge(
            monthly_df[["month"] + feature_cols], on="month", how="left"
        )
        has_features = merged[feature_cols].notna().all(axis=1)
        xgb_features = merged[feature_cols].values
        xgb_pred = xgb_model.predict(xgb_features)

        # Fall back to Prophet-only for dates without features
        result["xgb_pred"] = np.where(has_features, xgb_pred, result["yhat"])

        # Blend
        result["ensemble"] = (
            prophet_weight * result["yhat"].values
            + (1 - prophet_weight) * result["xgb_pred"].values
        )
    else:
        result["ensemble"] = result["yhat"].values

    return result


def compute_adaptive_weight(
    prophet_forecast: pd.DataFrame,
    xgb_model: xgb.XGBRegressor | None,
    monthly_df: pd.DataFrame,
    target_col: str = "total_revenue",
    eval_months: int = 12,
    power: float = 1.5,
) -> float:
    """Compute Prophet weight from recent relative model performance.

    Returns weight clamped to [0.25, 0.75] — higher means more trust in Prophet.
    Compares both models' MAPE on periods where XGBoost has its own
    features (not just a Prophet fallback), then inversely weights.
    *power* controls sharpness (1.5 = moderate; higher = more winner-take-all).
    The [0.25, 0.75] clamp ensures both models always contribute to the ensemble.
    """
    if xgb_model is None:
        return 1.0

    # Run ensemble at neutral weight to get both model columns
    result = ensemble_forecast(
        prophet_forecast, xgb_model, monthly_df,
        target_col=target_col, prophet_weight=0.5,
    )
    merged = result.merge(monthly_df[["month", target_col]], on="month", how="left")
    hist = merged[merged["actual"].notna()].tail(eval_months)

    if len(hist) < 2:
        return 0.5

    y_true = hist["actual"].values
    p_preds = hist["yhat"].values
    x_preds = hist["xgb_pred"].values

    # Periods where XGBoost has its own prediction (not a Prophet fallback)
    both = ~np.isnan(x_preds) & (x_preds != p_preds)
    if both.sum() < 2:
        return 0.75  # XGBoost rarely has features here — lean on Prophet (capped)

    p_mape_shared = mape(y_true[both], p_preds[both])
    x_mape_shared = mape(y_true[both], x_preds[both])

    inv_p = 1.0 / (max(p_mape_shared, 0.01) ** power)
    inv_x = 1.0 / (max(x_mape_shared, 0.01) ** power)
    raw = inv_p / (inv_p + inv_x)
    return float(max(0.25, min(0.75, raw)))


def train_and_forecast(monthly_df: pd.DataFrame) -> dict:
    """Full training pipeline for all 4 targets. Returns results dict."""
    targets = ["total_revenue", "sac_revenue", "vrac_revenue", "clinker_revenue"]
    # Two-pass: train models first, then compute adaptive weights per form
    models = {}
    results = {}

    for target in targets:
        if target not in monthly_df.columns or monthly_df[target].sum() == 0:
            continue

        # Prophet
        prophet_model, prophet_fc = train_prophet(monthly_df, target_col=target)
        prophet_model_path = MODELS_DIR / f"prophet_{target}.json"
        with open(prophet_model_path, "w") as f:
            f.write(model_to_json(prophet_model))

        # XGBoost
        xgb_model, xgb_train, xgb_test = train_xgboost(monthly_df, target_col=target)
        xgb_model_path = None
        if xgb_model is not None:
            xgb_model_path = MODELS_DIR / f"xgb_{target}.json"
            joblib.dump(xgb_model, xgb_model_path)

        models[target] = (prophet_fc, xgb_model)
        results[target] = {
            "prophet_model_path": str(prophet_model_path),
            "xgb_model_path": str(xgb_model_path) if xgb_model_path else None,
        }

    # Second pass: adaptive weighting per target
    weights = {}
    for target, (prophet_fc, xgb_model) in models.items():
        weight = compute_adaptive_weight(
            prophet_fc, xgb_model, monthly_df, target_col=target,
        )
        weights[target] = weight

        ensemble = ensemble_forecast(
            prophet_fc, xgb_model, monthly_df,
            target_col=target, prophet_weight=weight,
        )

        # Metrics on validation (test) period
        merged = ensemble.merge(
            monthly_df[["month", target]], on="month", how="left"
        )
        hist = merged[merged["actual"].notna()]
        test_actuals = hist["actual"].values[-6:]
        test_preds = hist["ensemble"].values[-6:]
        metrics = all_metrics(test_actuals, test_preds) if len(test_actuals) > 1 else {}

        results[target].update({
            "forecast": ensemble,
            "metrics": metrics,
            "prophet_weight": weight,
        })

    return results


def run_revenue_pipeline(monthly_df: pd.DataFrame, output_dir: str | Path = None) -> dict:
    """Run full revenue forecast and export outputs."""
    output_dir = Path(output_dir) if output_dir else MODELS_DIR.parent / "outputs" / "forecasts"
    output_dir.mkdir(parents=True, exist_ok=True)

    results = train_and_forecast(monthly_df)

    if "total_revenue" in results:
        # Export main forecast CSV
        forecast_df = results["total_revenue"]["forecast"][
            ["month", "yhat", "yhat_lower", "yhat_upper", "ensemble", "actual"]
        ].copy()
        forecast_df.columns = [
            "month", "prophet_forecast", "lower_bound", "upper_bound",
            "ensemble_forecast", "actual_revenue",
        ]
        forecast_path = output_dir / "revenue_forecast_latest.csv"
        forecast_df.to_csv(forecast_path, index=False)

        # Per-form forecasts
        for form in ["sac_revenue", "vrac_revenue", "clinker_revenue"]:
            if form in results:
                form_df = results[form]["forecast"][["month", "yhat", "yhat_lower", "yhat_upper", "ensemble"]].copy()
                form_df.columns = ["month", "prophet_forecast", "lower_bound", "upper_bound", "ensemble_forecast"]
                form_df.to_csv(output_dir / f"forecast_{form}.csv", index=False)

        # Run summary
        summary = {
            "model": "revenue_forecast",
            "targets": list(results.keys()),
            "metrics": {t: results[t]["metrics"] for t in results if results[t]["metrics"]},
            "prophet_weights": {
                t: round(results[t].get("prophet_weight", 0.5), 3)
                for t in results
            },
        }
        save_run_summary(output_dir, summary)

    return results
