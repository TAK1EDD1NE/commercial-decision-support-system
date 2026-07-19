"""Quick test: run the full pipeline and print adaptive weights + metrics."""
import json
from pathlib import Path
from ml_pipeline.preprocessing.loader import load_all_csvs
from ml_pipeline.preprocessing.cleaning import clean_and_report
from ml_pipeline.preprocessing.timeseries_features import build_monthly_totals
from ml_pipeline.models.revenue import run_revenue_pipeline

tables = load_all_csvs("data")
tables, _ = clean_and_report(tables)
monthly = build_monthly_totals(tables)
print(f"Loaded {len(monthly)} months\n")

results = run_revenue_pipeline(monthly, "outputs/forecasts")

print("Adaptive Prophet Weights:")
for t in results:
    w = results[t].get("prophet_weight", "N/A")
    m = results[t].get("metrics", {})
    mape_val = m.get("mape", "N/A")
    print(f"  {t:<22s}  Prophet weight={w:<.3f}  MAPE={mape_val}")

# Print the run summary JSON
summary_path = list(sorted(Path("outputs/forecasts").glob("run_summary_*.json")))[-1]
print(f"\nRun summary written to: {summary_path}")
