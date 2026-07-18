"""Pipeline orchestrator -- runs full ML pipeline: preprocessing -> all 3 models."""

import time
import json
from pathlib import Path
from datetime import datetime

import pandas as pd

from ml_pipeline.config import DATA_DIR, FEATURE_STORE_DIR, OUTPUTS_DIR
from ml_pipeline.preprocessing.loader import load_all_csvs
from ml_pipeline.preprocessing.client_features import build_client_features, build_discount_history
from ml_pipeline.preprocessing.timeseries_features import build_monthly_totals
from ml_pipeline.models.revenue import run_revenue_pipeline
from ml_pipeline.models.segmentation import run_segmentation
from ml_pipeline.models.discount import run_discount_pipeline


def run_full_pipeline(data_dir: str | Path = None) -> dict:
    """Run end-to-end pipeline. Returns dict of model results."""
    start_time = time.time()
    data_dir = Path(data_dir) if data_dir else DATA_DIR
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    print(f"=== GICA ML Pipeline v1 -- Run {run_id} ===")

    # -- Step 1: Load & preprocess --
    print("\n[1/5] Loading data...")
    tables = load_all_csvs(data_dir)
    if not any(not v.empty for v in tables.values()):
        print("[ERROR] No data loaded. Aborting.")
        return {"status": "failed", "error": "no_data"}

    # -- Step 2: Clean data --
    print("\n[2/5] Cleaning data (missing values, outliers)...")
    from ml_pipeline.preprocessing.cleaning import clean_and_report
    tables, cleaning_report = clean_and_report(tables)
    n_filled = sum(
        sum(c.get("filled", 0) or 0 for c in t.get("columns", {}).values())
        for t in cleaning_report.get("tables", {}).values()
    )
    print(f"  => Filled {n_filled} missing values across all tables")

    # -- Step 3: Feature engineering --
    print("\n[3/6] Engineering client features...")
    FEATURE_STORE_DIR.mkdir(parents=True, exist_ok=True)
    client_features = build_client_features(tables)
    client_features.to_parquet(FEATURE_STORE_DIR / "client_features.parquet", index=False)
    print(f"  => {len(client_features)} client records saved")

    discount_history = build_discount_history(tables)
    if not discount_history.empty:
        discount_history.to_parquet(FEATURE_STORE_DIR / "discount_history.parquet", index=False)
        print(f"  => {len(discount_history)} discount records saved")

    print("\n[3/6] Engineering time-series features...")
    monthly_totals = build_monthly_totals(tables)
    if not monthly_totals.empty:
        monthly_totals.to_parquet(FEATURE_STORE_DIR / "monthly_totals.parquet", index=False)
        print(f"  => {len(monthly_totals)} monthly records from {monthly_totals['month'].min().date()} to {monthly_totals['month'].max().date()}")

    # -- Step 4: Revenue forecast Model --
    print("\n[4/6] Training revenue forecast model...")
    revenue_results = {}
    if not monthly_totals.empty:
        revenue_results = run_revenue_pipeline(monthly_totals, output_dir=OUTPUTS_DIR / "forecasts")

    # -- Step 5: Client segmentation Model --
    print("\n[5/6] Running client segmentation...")
    segment_results = pd.DataFrame()
    if not client_features.empty:
        segment_results = run_segmentation(client_features, output_dir=OUTPUTS_DIR / "segments")
        print(f"  => {len(segment_results)} clients segmented")

    # -- Step 6: Discount recommendation Model --
    print("\n[6/6] Generating discount recommendations...")
    discount_results = pd.DataFrame()
    if not client_features.empty:
        discount_results = run_discount_pipeline(
            client_features, discount_history,
            revenue_forecast=revenue_results,
            output_dir=OUTPUTS_DIR / "discounts",
        )
        print(f"  => {len(discount_results)} discount recommendations")

    elapsed = time.time() - start_time
    print(f"\n=== Pipeline complete in {elapsed:.1f}s ===")

    return {
        "status": "success",
        "run_id": run_id,
        "elapsed_seconds": elapsed,
        "n_clients": len(client_features),
        "n_invoices": len(tables.get("factures", [])),
        "revenue_results": {k: {"metrics": v.get("metrics", {})} for k, v in revenue_results.items()},
        "segment_count": len(segment_results),
        "discount_count": len(discount_results),
    }


if __name__ == "__main__":
    run_full_pipeline()
