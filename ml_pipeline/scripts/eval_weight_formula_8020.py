"""Compare old (power=3) vs new (power=1.5 + clamp) adaptive weights on 80/20 split."""
import sys; sys.path.insert(0, 'ml_pipeline')
import json, warnings
import pandas as pd, numpy as np
warnings.filterwarnings('ignore')
from prophet import Prophet
import xgboost as xgb
from ml_pipeline.utils.metrics import mape

# Load data (July 2026 already removed)
df = pd.read_parquet('ml_pipeline/feature_store/monthly_totals.parquet')
print(f"Data: {len(df)} months ({str(df['month'].min().date())} to {str(df['month'].max().date())})")

target = 'total_revenue'
split_idx = int(len(df) * 0.8)
train = df.iloc[:split_idx]
test = df.iloc[split_idx:]
print(f"Train: {len(train)} months, Test: {len(test)} months")
print(f"Test range: {str(test['month'].min().date())} to {str(test['month'].max().date())}")

# ── Train Prophet on train set ──
pdf = train[['month', target]].rename(columns={'month':'ds', target:'y'}).dropna()
m = Prophet(yearly_seasonality=True, weekly_seasonality=False, daily_seasonality=False,
            seasonality_mode='multiplicative', changepoint_prior_scale=0.05)
m.add_seasonality('quarterly', 91.25, 5)
m.fit(pdf)

# Forecast over full period (train + future)
future = m.make_future_dataframe(periods=len(test), freq='MS')
fc = m.predict(future)

# ── Train XGBoost on train set ──
_leaky = {"invoice_count", "active_clients", "avg_discount_rate", "avg_invoice_amount"}
feat = [c for c in df.columns
        if c not in ('month','total_revenue','sac_revenue','vrac_revenue','clinker_revenue')
        and not c.startswith('total_volume')
        and c not in _leaky
        and df[c].notna().sum() > 3]

xd = train.dropna(subset=feat + [target]).copy()
xm = xgb.XGBRegressor(n_estimators=200, max_depth=4, learning_rate=0.1,
                      subsample=0.8, random_state=42)
xm.fit(xd[feat].values, xd[target].values)

# ── Build XGBoost predictions for all months (train + test) ──
all_feature_rows = df[feat].notna().all(axis=1)
xgb_preds = np.full(len(df), np.nan)
xgb_preds[all_feature_rows] = xm.predict(df.loc[all_feature_rows, feat].values)

# ── Evaluate on test set ──
test_actuals = test[target].values
test_prophet = fc.loc[fc['ds'].isin(test['month']), 'yhat'].values

test_xgb_mask = ~np.isnan(xgb_preds[split_idx:])
test_xgb_preds = xgb_preds[split_idx:][test_xgb_mask]
test_xgb_actuals = test_actuals[test_xgb_mask]

print(f"\n{'='*60}")
print(f"  80/20 EVALUATION — INDIVIDUAL MODELS")
print(f"{'='*60}")
print(f"  Prophet MAPE on test:    {mape(test_actuals, test_prophet):.2f}%")

if len(test_xgb_preds) > 0:
    print(f"  XGBoost MAPE on test:   {mape(test_xgb_actuals, test_xgb_preds):.2f}%")
print(f"  (XGBoost evaluated on {len(test_xgb_preds)}/{len(test)} test months where features available)")

# ── Weight formulas comparison ──
# Old: power=3, no clamp
# New: power=1.5, clamp [0.25, 0.75]

# Compute MAPE on last 12 months of training for weight determination
eval_df = df.copy()  # use full df for weight computation (simulates the function)
hist = pd.DataFrame({'month': pdf['ds'], 'actual': pdf['y'], 'yhat': fc.loc[:len(pdf)-1, 'yhat'].values})
if len(fc) > len(pdf):
    hist = pd.concat([hist, pd.DataFrame({
        'month': fc.loc[len(pdf):, 'ds'],
        'yhat': fc.loc[len(pdf):, 'yhat'].values
    })], ignore_index=True)

hist['xgb_pred'] = xgb_preds
hist = hist.merge(df[['month', target]], on='month', how='left')
hist = hist.rename(columns={target: 'actual_full'})
hist['actual'] = hist['actual'].fillna(hist['actual_full'])
hist = hist.tail(12)

# Periods with both predictions
y_true = hist['actual'].values
p_preds = hist['yhat'].values
x_preds = hist['xgb_pred'].values
both = ~np.isnan(x_preds) & (x_preds != p_preds)

if both.sum() >= 2:
    p_mape = mape(y_true[both], p_preds[both])
    x_mape = mape(y_true[both], x_preds[both])

    print(f"\n{'='*60}")
    print(f"  WEIGHT FORMULA COMPARISON (last 12 months)")
    print(f"{'='*60}")
    print(f"  Prophet MAPE (shared period): {p_mape:.2f}%")
    print(f"  XGBoost MAPE (shared period):  {x_mape:.2f}%")

    # Old formula
    inv_p3 = 1.0 / (max(p_mape, 0.01) ** 3.0)
    inv_x3 = 1.0 / (max(x_mape, 0.01) ** 3.0)
    w_old = inv_p3 / (inv_p3 + inv_x3)

    # New formula (power=1.5 + clamp)
    inv_p15 = 1.0 / (max(p_mape, 0.01) ** 1.5)
    inv_x15 = 1.0 / (max(x_mape, 0.01) ** 1.5)
    w_new_raw = inv_p15 / (inv_p15 + inv_x15)
    w_new = max(0.25, min(0.75, w_new_raw))

    print(f"\n  Old formula (power=3, no clamp):   Prophet weight = {w_old:.4f}  (XGBoost = {1-w_old:.4f})")
    print(f"  New formula (power=1.5, [0.25,0.75]): Prophet weight = {w_new:.4f}  (XGBoost = {1-w_new:.4f})")

    # Ensemble errors on test set
    for label, pw in [('Old (power=3)', w_old), ('New (power=1.5)', w_new)]:
        if len(test_xgb_preds) > 0:
            # blend predictions
            blended = np.where(test_xgb_mask,
                               pw * test_prophet + (1-pw) * test_xgb_preds,
                               test_prophet)
            err = mape(test_actuals, blended)
            print(f"  {label:<20s} test MAPE: {err:.2f}%")

print(f"\n{'='*60}")
print(f"  TEST SET INDIVIDUAL MODEL ACCURACY")
print(f"{'='*60}")
for i in range(len(test)):
    row = test.iloc[i]
    p_val = fc[fc['ds'] == row['month']]['yhat'].values[0]
    x_val = xgb_preds[split_idx + i]
    x_str = f"{x_val:>14,.0f}" if not np.isnan(x_val) else "          N/A"
    print(f"  {str(row['month'].date()):12s}  actual={row[target]:>12,.0f}  prophet={p_val:>12,.0f}  xgb={x_str}")
