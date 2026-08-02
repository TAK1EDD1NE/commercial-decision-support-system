"""Two predictions for July 2026:
1) Trained on 80% of data, tested on 20%
2) Trained on full data (100%)
Both with July 2026 removed from stores.
"""
import sys; sys.path.insert(0, 'ml_pipeline')
import json, warnings
from pathlib import Path
import pandas as pd, numpy as np
warnings.filterwarnings('ignore')
from prophet import Prophet
import xgboost as xgb
from ml_pipeline.utils.metrics import mape

# Load data (July 2026 already removed from stores)
df = pd.read_parquet('ml_pipeline/feature_store/monthly_totals.parquet')
print(f"Data: {len(df)} months ({str(df['month'].min().date())} to {str(df['month'].max().date())})")

target = 'total_revenue'
jul_month = pd.Timestamp('2026-07-01')

# Features (no leaky)
_leaky = {"invoice_count", "active_clients", "avg_discount_rate", "avg_invoice_amount"}
feat = [c for c in df.columns
        if c not in ('month','total_revenue','sac_revenue','vrac_revenue','clinker_revenue')
        and not c.startswith('total_volume')
        and c not in _leaky
        and df[c].notna().sum() > 3]

# ──────────────────────────────────────────────
# HELPER: compute feature vector for July 2026
# ──────────────────────────────────────────────
def compute_july_features(hist_df):
    """Compute lag/rolling/calendar features for July 2026 from known history."""
    hist = hist_df.set_index('month').sort_index()
    past = hist[hist.index < jul_month]
    jf = {}
    for lag in (1, 3, 6, 12):
        if len(past) >= lag:
            jf[f'revenue_lag_{lag}m'] = past['total_revenue'].iloc[-lag]
            jf[f'sac_lag_{lag}m'] = past['sac_revenue'].iloc[-lag]
            jf[f'vrac_lag_{lag}m'] = past['vrac_revenue'].iloc[-lag]
            jf[f'clinker_lag_{lag}m'] = past['clinker_revenue'].iloc[-lag]
    for w in (3, 6):
        if len(past) >= w:
            jf[f'revenue_ma_{w}m'] = past['total_revenue'].iloc[-w:].mean()
            jf[f'revenue_std_{w}m'] = past['total_revenue'].iloc[-w:].std()
    jf['month_num'] = 7
    jf['quarter'] = 3
    jf['year'] = 2026
    return jf

# Full historical data for feature computation (all months up to June 2026)
full_history = df.copy()
full_july_feats = compute_july_features(full_history)
full_jul_vector = np.array([[full_july_feats[c] for c in feat]], dtype=float)


# ════════════════════════════════════════════
# CASE 1: 80/20 SPLIT
# ════════════════════════════════════════════
print("\n" + "="*70)
print("  CASE 1: TRAIN ON 80% OF DATA")
print("="*70)

split = int(len(df) * 0.8)
train_80 = df.iloc[:split]
test_20 = df.iloc[split:]
print(f"  Train: {len(train_80)} months ({str(train_80['month'].min().date())} to {str(train_80['month'].max().date())})")
print(f"  Test:  {len(test_20)} months ({str(test_20['month'].min().date())} to {str(test_20['month'].max().date())})")

# ── Prophet on 80% ──
pdf80 = train_80[['month', target]].rename(columns={'month':'ds', target:'y'}).dropna()
m80 = Prophet(yearly_seasonality=True, weekly_seasonality=False, daily_seasonality=False,
              seasonality_mode='multiplicative', changepoint_prior_scale=0.05)
m80.add_seasonality('quarterly', 91.25, 5)
m80.fit(pdf80)
future80 = m80.make_future_dataframe(periods=len(test_20) + 1, freq='MS')  # test + july
fc80 = m80.predict(future80)

prophet_jul_80 = float(fc80[fc80['ds'] == jul_month]['yhat'].values[0])
prophet_lower_80 = float(fc80[fc80['ds'] == jul_month]['yhat_lower'].values[0])
prophet_upper_80 = float(fc80[fc80['ds'] == jul_month]['yhat_upper'].values[0])

# ── XGBoost on 80% ──
xd80 = train_80.dropna(subset=feat + [target]).copy()
xm80 = xgb.XGBRegressor(n_estimators=200, max_depth=4, learning_rate=0.1,
                        subsample=0.8, random_state=42)
xm80.fit(xd80[feat].values, xd80[target].values)

# Predict July 2026 using full history for features (legitimate: model trained on 80%, features from known data)
xgb_jul_80 = float(xm80.predict(full_jul_vector)[0])

# Compute adaptive weight using only the 80% training data
from ml_pipeline.models.revenue import compute_adaptive_weight
try:
    pw80 = float(compute_adaptive_weight(fc80, xm80, train_80, target_col=target))
except Exception as e:
    pw80 = 0.5
    print(f"  Weight computation warning: {e}")

ens_jul_80 = pw80 * prophet_jul_80 + (1 - pw80) * xgb_jul_80

# Test set metrics
test_prophet_80 = fc80[fc80['ds'].isin(test_20['month'])]['yhat'].values
test_actuals_80 = test_20[target].values
test_map_80 = mape(test_actuals_80, test_prophet_80)

# XGB on test set
test_xgb_preds_80 = xm80.predict(test_20[feat].values)
test_xgb_map_80 = mape(test_actuals_80, test_xgb_preds_80)

print(f"\n  Test set metrics:")
print(f"    Prophet MAPE:  {test_map_80:.2f}%")
print(f"    XGBoost MAPE:  {test_xgb_map_80:.2f}%")
print(f"    Prophet weight: {pw80:.4f}")

print(f"\n  July 2026 prediction:")
print(f"    Prophet:  {prophet_jul_80:>14,.0f} DA  [{prophet_lower_80:,.0f} — {prophet_upper_80:,.0f}]")
print(f"    XGBoost:  {xgb_jul_80:>14,.0f} DA")
print(f"    Ensemble: {ens_jul_80:>14,.0f} DA")
print(f"    Blend:    {pw80*100:.1f}% Prophet / {(1-pw80)*100:.1f}% XGBoost")


# ════════════════════════════════════════════
# CASE 2: FULL DATA (100%)
# ════════════════════════════════════════════
print("\n" + "="*70)
print("  CASE 2: TRAIN ON FULL DATA (100%)")
print("="*70)
print(f"  Train: {len(df)} months ({str(df['month'].min().date())} to {str(df['month'].max().date())})")

# ── Prophet on full data ──
pdf100 = df[['month', target]].rename(columns={'month':'ds', target:'y'}).dropna()
m100 = Prophet(yearly_seasonality=True, weekly_seasonality=False, daily_seasonality=False,
               seasonality_mode='multiplicative', changepoint_prior_scale=0.05)
m100.add_seasonality('quarterly', 91.25, 5)
m100.fit(pdf100)
future100 = m100.make_future_dataframe(1, freq='MS')
fc100 = m100.predict(future100)

prophet_jul_100 = float(fc100[fc100['ds'] == jul_month]['yhat'].values[0])
prophet_lower_100 = float(fc100[fc100['ds'] == jul_month]['yhat_lower'].values[0])
prophet_upper_100 = float(fc100[fc100['ds'] == jul_month]['yhat_upper'].values[0])

# ── XGBoost on full data ──
xd100 = df.dropna(subset=feat + [target]).copy()
xm100 = xgb.XGBRegressor(n_estimators=200, max_depth=4, learning_rate=0.1,
                         subsample=0.8, random_state=42)
xm100.fit(xd100[feat].values, xd100[target].values)

xgb_jul_100 = float(xm100.predict(full_jul_vector)[0])

pw100 = float(compute_adaptive_weight(fc100, xm100, df, target_col=target))
ens_jul_100 = pw100 * prophet_jul_100 + (1 - pw100) * xgb_jul_100

print(f"\n  July 2026 prediction:")
print(f"    Prophet:  {prophet_jul_100:>14,.0f} DA  [{prophet_lower_100:,.0f} — {prophet_upper_100:,.0f}]")
print(f"    XGBoost:  {xgb_jul_100:>14,.0f} DA")
print(f"    Ensemble: {ens_jul_100:>14,.0f} DA")
print(f"    Blend:    {pw100*100:.1f}% Prophet / {(1-pw100)*100:.1f}% XGBoost")


# ════════════════════════════════════════════
# COMPARISON TABLE
# ════════════════════════════════════════════
print("\n" + "="*70)
print("  COMPARISON — JULY 2026 FORECAST")
print("="*70)
print(f"  {'Model':<25s} {'80% training':>20s} {'100% training':>20s}")
print(f"  {'-'*25} {'-'*20} {'-'*20}")
print(f"  {'Prophet':<25s} {prophet_jul_80:>20,.0f} DA {prophet_jul_100:>20,.0f} DA")
print(f"  {'XGBoost':<25s} {xgb_jul_80:>20,.0f} DA {xgb_jul_100:>20,.0f} DA")
print(f"  {'Ensemble':<25s} {ens_jul_80:>20,.0f} DA {ens_jul_100:>20,.0f} DA")
print(f"  {'Prophet weight':<25s} {pw80:>20.4f} {pw100:>20.4f}")

# Features used
print(f"\n  Features for July 2026 (same for both):")
for c in feat:
    print(f"    {c:25s} = {full_july_feats[c]:>14,.0f}")

# Save to JSON
result = {
    "note": "July 2026 pure prediction — data removed from stores",
    "features": feat,
    "feature_values_july": {c: round(float(full_july_feats[c]), 2) for c in feat},
    "case_1_80_percent_training": {
        "train_range": f"{str(train_80['month'].min().date())} to {str(train_80['month'].max().date())}",
        "test_range": f"{str(test_20['month'].min().date())} to {str(test_20['month'].max().date())}",
        "test_prophet_mape": round(float(test_map_80), 2),
        "test_xgboost_mape": round(float(test_xgb_map_80), 2),
        "prophet_weight": round(float(pw80), 4),
        "july_2026": {
            "prophet": round(float(prophet_jul_80), 2),
            "prophet_ci_95": [round(float(prophet_lower_80), 2), round(float(prophet_upper_80), 2)],
            "xgboost": round(float(xgb_jul_80), 2),
            "ensemble": round(float(ens_jul_80), 2),
        }
    },
    "case_2_full_training": {
        "train_range": f"{str(df['month'].min().date())} to {str(df['month'].max().date())}",
        "prophet_weight": round(float(pw100), 4),
        "july_2026": {
            "prophet": round(float(prophet_jul_100), 2),
            "prophet_ci_95": [round(float(prophet_lower_100), 2), round(float(prophet_upper_100), 2)],
            "xgboost": round(float(xgb_jul_100), 2),
            "ensemble": round(float(ens_jul_100), 2),
        }
    }
}

out = Path('ml_pipeline/outputs/forecasts/comparison_80pct_vs_full_july2026.json')
out.parent.mkdir(parents=True, exist_ok=True)
with open(out, 'w') as f:
    json.dump(result, f, indent=2)
print(f"\n  Saved to {out}")
