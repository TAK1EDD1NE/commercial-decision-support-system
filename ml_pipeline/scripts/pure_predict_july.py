"""Pure prediction for July 2026 — trained only through June 2026, no July data."""
import sys; sys.path.insert(0, 'ml_pipeline')
import json, warnings
import pandas as pd, numpy as np
warnings.filterwarnings('ignore')
from prophet import Prophet
import xgboost as xgb

df = pd.read_parquet('ml_pipeline/feature_store/monthly_totals.parquet')
train = df[df['month'] <= '2026-06-01'].copy()
print(f"Train: {len(train)} months ({str(train['month'].min().date())} to {str(train['month'].max().date())})")

target = 'total_revenue'

# ── Prophet ──
pdf = train[['month', target]].rename(columns={'month':'ds', target:'y'}).dropna()
m = Prophet(yearly_seasonality=True, weekly_seasonality=False, daily_seasonality=False,
            seasonality_mode='multiplicative', changepoint_prior_scale=0.05)
m.add_seasonality('quarterly', 91.25, 5)
m.fit(pdf)
future = m.make_future_dataframe(1, freq='MS')
fc = m.predict(future)
fc = fc.merge(pdf, on='ds', how='left').rename(columns={'y':'actual'})

# ── XGBoost (no leaky features) ──
_leaky = {"invoice_count", "active_clients", "avg_discount_rate", "avg_invoice_amount"}
feat = [c for c in train.columns
        if c not in ('month','total_revenue','sac_revenue','vrac_revenue','clinker_revenue')
        and not c.startswith('total_volume')
        and c not in _leaky
        and train[c].notna().sum() > 3]

xd = train.dropna(subset=feat + [target]).copy()
xm = xgb.XGBRegressor(n_estimators=200, max_depth=4, learning_rate=0.1,
                      subsample=0.8, random_state=42)
xm.fit(xd[feat].values, xd[target].values)

# ── Build feature vector for July 2026 from KNOWN historical data only ──
jul_month = pd.Timestamp('2026-07-01')
hist = train.set_index('month').sort_values('month')
past = hist[hist.index < jul_month]
jul_feats = {}
for lag in (1, 3, 6, 12):
    if len(past) >= lag:
        jul_feats[f'revenue_lag_{lag}m'] = past['total_revenue'].iloc[-lag]
        jul_feats[f'sac_lag_{lag}m'] = past['sac_revenue'].iloc[-lag]
        jul_feats[f'vrac_lag_{lag}m'] = past['vrac_revenue'].iloc[-lag]
        jul_feats[f'clinker_lag_{lag}m'] = past['clinker_revenue'].iloc[-lag]
for w in (3, 6):
    if len(past) >= w:
        jul_feats[f'revenue_ma_{w}m'] = past['total_revenue'].iloc[-w:].mean()
        jul_feats[f'revenue_std_{w}m'] = past['total_revenue'].iloc[-w:].std()
jul_feats['month_num'] = 7
jul_feats['quarter'] = 3
jul_feats['year'] = 2026

jul_vector = np.array([[jul_feats[c] for c in feat]], dtype=float)

# ── Predict ──
xgb_jul = float(xm.predict(jul_vector)[0])
prophet_jul = float(fc[fc['ds'] == jul_month]['yhat'].values[0])
prophet_lower = float(fc[fc['ds'] == jul_month]['yhat_lower'].values[0])
prophet_upper = float(fc[fc['ds'] == jul_month]['yhat_upper'].values[0])

from ml_pipeline.models.revenue import compute_adaptive_weight
pw = float(compute_adaptive_weight(fc, xm, train, target_col=target))
ens_jul = pw * prophet_jul + (1 - pw) * xgb_jul

actual = df[df['month'] == '2026-07-01']['total_revenue'].values[0]

print(f"\n{'='*60}")
print(f"  JULY 2026 PURE PREDICTION")
print(f"  (trained on data through June 2026)")
print(f"{'='*60}")
print(f"\n  Prophet forecast:  {prophet_jul:>14,.0f} DA")
print(f"  95% CI:           [{prophet_lower:,.0f} — {prophet_upper:,.0f}] DA")
print(f"  XGBoost forecast:  {xgb_jul:>14,.0f} DA")
print(f"  Ensemble forecast: {ens_jul:>14,.0f} DA")
print(f"  Prophet weight:    {pw:.4f}")
print(f"\n  Actual July 2026:  {actual:>14,.0f} DA")
print(f"  Ensemble error:    {abs(ens_jul - actual):>14,.0f} DA ({abs(ens_jul - actual)/actual*100:.1f}%)")
print(f"  XGBoost error:     {abs(xgb_jul - actual):>14,.0f} DA ({abs(xgb_jul - actual)/actual*100:.1f}%)")
print(f"  Prophet error:     {abs(prophet_jul - actual):>14,.0f} DA ({abs(prophet_jul - actual)/actual*100:.1f}%)")

print(f"\n{'='*60}")
print(f"  Per-feature values for July 2026 prediction")
print(f"{'='*60}")
for c in feat:
    print(f"  {c:25s} = {jul_feats[c]:>14,.0f}")

# ── Save results ──
result = {
    "training": {"months": len(train), "range": "2016-01-01 to 2026-06-01"},
    "note": "Pure prediction - no July 2026 data used",
    "features": feat,
    "feature_values": {c: round(float(jul_feats[c]), 2) for c in feat},
    "total_revenue": {
        "prophet": round(prophet_jul, 2),
        "prophet_ci_95": [round(prophet_lower, 2), round(prophet_upper, 2)],
        "xgboost": round(xgb_jul, 2),
        "ensemble": round(ens_jul, 2),
        "prophet_weight": round(pw, 4),
        "actual": round(float(actual), 2),
    }
}

Path = __import__('pathlib').Path
p = Path('ml_pipeline/outputs/forecasts/pure_prediction_july_2026.json')
p.parent.mkdir(parents=True, exist_ok=True)
with open(p, 'w') as f:
    json.dump(result, f, indent=2)
print(f"\nSaved to {p}")
