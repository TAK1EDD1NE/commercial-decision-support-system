"""Retrain on full data (no July 2026) with new weight formula, then predict July 2026."""
import sys; sys.path.insert(0, 'ml_pipeline')
import json, warnings
from pathlib import Path
import pandas as pd, numpy as np
warnings.filterwarnings('ignore')

from ml_pipeline.models.revenue import train_and_forecast, run_revenue_pipeline
from ml_pipeline.config import MODELS_DIR, OUTPUTS_DIR

# Load clean data (July 2026 removed from stores)
df = pd.read_parquet('ml_pipeline/feature_store/monthly_totals.parquet')
print(f"Data: {len(df)} months ({str(df['month'].min().date())} to {str(df['month'].max().date())})")
print(f"July 2026 present: {(df['month'] == pd.Timestamp('2026-07-01')).any()}")

# Run full training pipeline (uses updated compute_adaptive_weight inside)
results = train_and_forecast(df)

# Extract July 2026 prediction
if "total_revenue" in results:
    fc = results["total_revenue"]["forecast"]
    jul = fc[fc["month"] == pd.Timestamp("2026-07-01")]

    if len(jul) > 0:
        r = jul.iloc[0]
        print(f"\n{'='*60}")
        print(f"  JULY 2026 — NEW WEIGHT FORMULA")
        print(f"  (power=1.5 + clamp [0.25, 0.75])")
        print(f"{'='*60}")
        print(f"  Prophet forecast:  {r['yhat']:>14,.0f} DA")
        print(f"  XGBoost forecast:  {r['xgb_pred']:>14,.0f} DA")
        print(f"  Ensemble forecast: {r['ensemble']:>14,.0f} DA")
        print(f"  Prophet weight:    {results['total_revenue'].get('prophet_weight', 'N/A')}")
        print(f"  95% CI:           [{r['yhat_lower']:,.0f} — {r['yhat_upper']:,.0f}] DA")

    # Per-form forecasts
    print(f"\n  PER-FORM BREAKDOWN:")
    for form in ["sac_revenue", "vrac_revenue", "clinker_revenue"]:
        if form in results:
            f = results[form]["forecast"]
            j = f[f["month"] == pd.Timestamp("2026-07-01")]
            if len(j) > 0:
                r2 = j.iloc[0]
                pw = results[form].get("prophet_weight", "?")
                print(f"  {form:<20s} Prophet={r2['yhat']:>12,.0f}  XGB={r2['xgb_pred']:>12,.0f}  "
                      f"Ensemble={r2['ensemble']:>12,.0f}  (w={pw})")

    # Save full results
    out_dir = OUTPUTS_DIR / "forecasts"
    out_dir.mkdir(parents=True, exist_ok=True)

    summary = {
        "model": "Prophet + XGBoost ensemble",
        "weight_formula": "power=1.5 + clamp [0.25, 0.75]",
        "training": {"months": len(df), "range": f"{str(df['month'].min().date())} to {str(df['month'].max().date())}"},
        "prediction_month": "2026-07",
        "note": "All July 2026 data removed from stores. Pure prediction.",
    }
    for target in results:
        summary[target] = {
            "prophet": round(float(results[target]["forecast"].iloc[-1]["yhat"]), 2) if len(results[target]["forecast"]) > 0 else None,
            "xgboost": round(float(results[target]["forecast"].iloc[-1]["xgb_pred"]), 2) if "xgb_pred" in results[target]["forecast"].columns and len(results[target]["forecast"]) > 0 else None,
            "ensemble": round(float(results[target]["forecast"].iloc[-1]["ensemble"]), 2) if len(results[target]["forecast"]) > 0 else None,
            "prophet_weight": results[target].get("prophet_weight"),
            "metrics": {k: round(float(v), 2) for k, v in results[target].get("metrics", {}).items()},
        }

    with open(out_dir / "prediction_july_2026_new_formula.json", "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\n  Saved to {out_dir / 'prediction_july_2026_new_formula.json'}")
