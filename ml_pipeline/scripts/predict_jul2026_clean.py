"""Pure prediction for July 2026 — all July 2026 data removed from stores."""
import sys; sys.path.insert(0, 'ml_pipeline')
import json, warnings
import pandas as pd, numpy as np
warnings.filterwarnings('ignore')
from prophet import Prophet
import xgboost as xgb
from pathlib import Path

# Load cleaned monthly_totals (July 2026 removed)
df = pd.read_parquet('ml_pipeline/feature_store/monthly_totals.parquet')
print(f"Loaded {len(df)} months ({str(df['month'].min().date())} to {str(df['month'].max().date())})")
print(f"July 2026 present: {(df['month'] == pd.Timestamp('2026-07-01')).any()}")

target = 'total_revenue'
jul_month = pd.Timestamp('2026-07-01')

# ── Prophet ──
pdf = df[['month', target]].rename(columns={'month':'ds', target:'y'}).dropna()
m = Prophet(yearly_seasonality=True, weekly_seasonality=False, daily_seasonality=False,
            seasonality_mode='multiplicative', changepoint_prior_scale=0.05)
m.add_seasonality('quarterly', 91.25, 5)
m.fit(pdf)
future = m.make_future_dataframe(1, freq='MS')
fc = m.predict(future)
fc = fc.merge(pdf, on='ds', how='left').rename(columns={'y':'actual'})

prophet_jul = float(fc[fc['ds'] == jul_month]['yhat'].values[0])
prophet_lower = float(fc[fc['ds'] == jul_month]['yhat_lower'].values[0])
prophet_upper = float(fc[fc['ds'] == jul_month]['yhat_upper'].values[0])

# ── XGBoost (no leaky features) ──
_leaky = {"invoice_count", "active_clients", "avg_discount_rate", "avg_invoice_amount"}
feat = [c for c in df.columns
        if c not in ('month','total_revenue','sac_revenue','vrac_revenue','clinker_revenue')
        and not c.startswith('total_volume')
        and c not in _leaky
        and df[c].notna().sum() > 3]

xd = df.dropna(subset=feat + [target]).copy()
xm = xgb.XGBRegressor(n_estimators=200, max_depth=4, learning_rate=0.1,
                      subsample=0.8, random_state=42)
xm.fit(xd[feat].values, xd[target].values)

# ── Build feature vector for July 2026 from KNOWN historical data only ──
hist = df.set_index('month').sort_values('month')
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

from ml_pipeline.models.revenue import compute_adaptive_weight
pw = float(compute_adaptive_weight(fc, xm, df, target_col=target))
ens_jul = pw * prophet_jul + (1 - pw) * xgb_jul

# ── Results ──
print(f"\n{'='*60}")
print(f"  JULY 2026 — PURE PREDICTION")
print(f"  (all July 2026 data removed from stores)")
print(f"{'='*60}")
print(f"\n  Prophet forecast:  {prophet_jul:>14,.0f} DA")
print(f"  95% CI:           [{prophet_lower:,.0f} — {prophet_upper:,.0f}] DA")
print(f"  XGBoost forecast:  {xgb_jul:>14,.0f} DA")
print(f"  Ensemble forecast: {ens_jul:>14,.0f} DA")
print(f"  Prophet weight:    {pw:.4f}")

print(f"\n  Features (from known historical data only):")
for c in feat:
    print(f"    {c:25s} = {jul_feats[c]:>14,.0f}")

# ── Save ──
result = {
    "training": {"months": len(df), "range": f"{str(df['month'].min().date())} to {str(df['month'].max().date())}"},
    "note": "All July 2026 data removed from feature stores. Pure prediction.",
    "features": feat,
    "feature_values_july": {c: round(float(jul_feats[c]), 2) for c in feat},
    "total_revenue": {
        "prophet": round(prophet_jul, 2),
        "prophet_ci_95": [round(prophet_lower, 2), round(prophet_upper, 2)],
        "xgboost": round(xgb_jul, 2),
        "ensemble": round(ens_jul, 2),
        "prophet_weight": round(pw, 4),
    }
}

p = Path('ml_pipeline/outputs/forecasts/pure_prediction_july_2026.json')
p.parent.mkdir(parents=True, exist_ok=True)
with open(p, 'w') as f:
    json.dump(result, f, indent=2)
print(f"\nSaved to {p}")
