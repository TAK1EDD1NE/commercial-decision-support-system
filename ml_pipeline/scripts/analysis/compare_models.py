"""Compare Prophet solo vs XGBoost solo vs Ensemble on the same validation window."""

import numpy as np
import pandas as pd
import warnings
warnings.filterwarnings("ignore")

from ml_pipeline.preprocessing.loader import load_all_csvs
from ml_pipeline.preprocessing.cleaning import clean_and_report
from ml_pipeline.preprocessing.timeseries_features import build_monthly_totals
from ml_pipeline.models.revenue import train_prophet, train_xgboost, ensemble_forecast
from ml_pipeline.utils.metrics import mae, mape, rmse

# --- Load data ---
tables = load_all_csvs("data")
tables, _ = clean_and_report(tables)
monthly = build_monthly_totals(tables)
print(f"Loaded {len(monthly)} months of data")

# --- Train each model individually for total_revenue ---
target = "total_revenue"

prophet_model, prophet_fc = train_prophet(monthly, target_col=target)
xgb_model, xgb_train, xgb_test = train_xgboost(monthly, target_col=target)
ensemble = ensemble_forecast(prophet_fc, xgb_model, monthly, target_col=target)

# --- Align on validation window (last 12 months with actuals) ---
merged = ensemble.merge(monthly[["month", target]], on="month", how="left")
hist = merged[merged["actual"].notna()].tail(12)
test_actuals = hist["actual"].values
prophet_preds = hist["yhat"].values
xgb_preds = hist["xgb_pred"].values if "xgb_pred" in hist.columns else np.full_like(test_actuals, np.nan)
ensemble_preds = hist["ensemble"].values

print(f"\n{'='*72}")
print(f"  Individual Model Comparison -- {target}")
print(f"  Window: {hist['month'].iloc[0].date()} to {hist['month'].iloc[-1].date()} ({len(test_actuals)} months)")
print(f"{'='*72}")

results = {}
for name, preds in [("Prophet solo", prophet_preds), ("XGBoost solo", xgb_preds), ("Ensemble 50/50", ensemble_preds)]:
    mask = ~np.isnan(preds)
    if mask.sum() < 2:
        print(f"\n  {name}: only {mask.sum()} valid predictions -- skipping")
        results[name] = None
        continue
    y_true = test_actuals[mask]
    y_pred = preds[mask]
    results[name] = {
        "mae": mae(y_true, y_pred),
        "mape": mape(y_true, y_pred),
        "rmse": rmse(y_true, y_pred),
        "n_months": mask.sum(),
        "mean_actual": y_true.mean(),
        "mean_pred": y_pred.mean(),
    }
    print(f"\n  {name}")
    print(f"  {'-'*40}")
    print(f"    MAPE: {results[name]['mape']:>7.2f}%")
    print(f"    MAE : {results[name]['mae']:>12,.0f} DZD")
    print(f"    RMSE: {results[name]['rmse']:>12,.0f} DZD")
    print(f"    Mean actual  : {results[name]['mean_actual']:>12,.0f} DZD")
    print(f"    Mean predicted: {results[name]['mean_pred']:>12,.0f} DZD")

# --- Per-form breakdown ---
print(f"\n{'='*72}")
print(f"  Per-Form Breakdown")
print(f"{'='*72}")
header = f"  {'Form':<22s} {'Prophet':>10s} {'XGBoost':>10s} {'Ensemble':>10s} {'Best':>10s}"
print(header)
print(f"  {'-'*62}")
for target in ["sac_revenue", "vrac_revenue", "clinker_revenue"]:
    if target not in monthly.columns or monthly[target].sum() == 0:
        continue
    p_model, p_fc = train_prophet(monthly, target_col=target)
    x_model, _, _ = train_xgboost(monthly, target_col=target)
    ens = ensemble_forecast(p_fc, x_model, monthly, target_col=target)

    merged2 = ens.merge(monthly[["month", target]], on="month", how="left")
    hist2 = merged2[merged2["actual"].notna()].tail(12)
    actuals2 = hist2["actual"].values

    scores = {}
    for nm, col in [("Prophet", "yhat"), ("XGBoost", "xgb_pred"), ("Ensemble", "ensemble")]:
        if col in hist2.columns:
            ps = hist2[col].values
            mask2 = ~np.isnan(ps)
            if mask2.sum() >= 2:
                scores[nm] = mape(actuals2[mask2], ps[mask2])
            else:
                scores[nm] = float("nan")
        else:
            scores[nm] = float("nan")

    best = min(scores, key=lambda k: scores[k] if not np.isnan(scores[k]) else float("inf"))
    fmt = f"  {target:<22s} {scores.get('Prophet', float('nan')):>9.1f}% {scores.get('XGBoost', float('nan')):>9.1f}% {scores.get('Ensemble', float('nan')):>9.1f}% {best:>10s}"
    print(fmt)

print(f"\n{'='*72}")
print(f"  Observations:")
print(f"    - Prophet predicts all periods; XGBoost only where lag features exist")
print(f"    - Ensemble blends both; where XGBoost has no features, falls back to Prophet")
print(f"    - RMSE weights large errors more heavily (penalizes big misses)")
print(f"{'='*72}")
