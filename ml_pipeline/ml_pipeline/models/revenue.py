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
from ml_pipeline.utils.metrics import all_metrics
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

    future = model.make_future_dataframe(periods=forecast_months, freq="ME")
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
    feature_cols = [
        c for c in monthly_df.columns
        if c not in ("month", "total_revenue", "sac_revenue", "vrac_revenue", "clinker_revenue")
        and not c.startswith("total_volume")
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
        feature_cols = [c for c in monthly_df.columns
                        if c not in ("month", "total_revenue", "sac_revenue", "vrac_revenue", "clinker_revenue")
                        and not c.startswith("total_volume")]
        feature_cols = [c for c in feature_cols if monthly_df[c].notna().sum() > 3]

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


def train_and_forecast(monthly_df: pd.DataFrame) -> dict:
    """Full training pipeline for all 4 targets. Returns results dict."""
    targets = ["total_revenue", "sac_revenue", "vrac_revenue", "clinker_revenue"]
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

        # Ensemble
        ensemble = ensemble_forecast(prophet_fc, xgb_model, monthly_df, target_col=target)

        # Metrics on validation (test) period — aligned on historical rows only
        merged = ensemble.merge(
            monthly_df[["month", target]], on="month", how="left"
        )
        hist = merged[merged["actual"].notna()]
        test_actuals = hist["actual"].values[-6:]
        test_preds = hist["ensemble"].values[-6:]
        metrics = all_metrics(test_actuals, test_preds) if len(test_actuals) > 1 else {}

        results[target] = {
            "forecast": ensemble,
            "metrics": metrics,
            "prophet_model_path": str(prophet_model_path),
            "xgb_model_path": str(xgb_model_path) if xgb_model_path else None,
        }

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
        }
        save_run_summary(output_dir, summary)

    return results
