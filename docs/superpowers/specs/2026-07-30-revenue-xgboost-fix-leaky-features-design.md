# XGBoost Leaky Feature Fix — Revenue Prediction

**Date:** 2026-07-30
**Project:** GICA Internship — Commercial AI Pipeline
**Status:** Design (approved)

## Problem

XGBoost in the revenue ensemble uses features that cannot be known at prediction time:

| Leaky Feature | Why it's unknown for a future month |
|---|---|
| `invoice_count` | Requires counting invoices in the month itself |
| `active_clients` | Requires counting unique clients in the month itself |
| `avg_discount_rate` | Requires the month's discount data |
| `avg_invoice_amount` | Requires the month's total revenue / invoice count |

Additionally, Prophet generates future dates with `freq='ME'` (month-end), while training data uses first-of-month dates (`to_period("M").dt.to_timestamp()`). The `.merge()` in `ensemble_forecast()` therefore finds **zero matching rows** for future months, and even legitimate known features (lags, rolling stats) are lost.

**Consequence:** XGBoost contributes nothing to future-month predictions — it always falls back to Prophet's value. XGBoost's test-set metrics are artificially inflated because the leaky features happen to be available in the held-out portion of historical data.

## Fix

### 1. `revenue.py` — `train_xgboost()`

Add an explicit exclusion set for features that leak future information:

```python
_leaky = {"invoice_count", "active_clients", "avg_discount_rate", "avg_invoice_amount"}
```

Filter them out of `feature_cols` alongside targets and volume columns.

### 2. `revenue.py` — `train_prophet()`

Change `freq='ME'` to `freq='MS'` so that future forecast dates use first-of-month (matching the training data format), enabling the `.merge()` to find feature rows for future months.

### 3. `revenue.py` — `_compute_future_features()` (new helper)

Future months have no row in `monthly_df`, so `.merge()` gives NaN features. A new helper `_compute_future_features()` extends the historical dataframe with future months (revenue = NaN), then applies the same lag/rolling/calendar logic as `timeseries_features.py`. The `shift()` naturally references historical rows.

For rolling features, `.shift(1)` is applied so the window looks at the 3 or 6 months *before* the future month (the future month's own revenue is NaN and would break `.rolling().mean()`).

`ensemble_forecast()` calls this helper to extend `monthly_df` before the merge.

### Resulting XGBoost feature set (23 features)

| Category | Features | Status |
|---|---|---|
| Revenue lags | `revenue_lag_{1,3,6,12}m` | ✅ |
| Per-form lags | `sac_lag_{1,3,6,12}m`, `vrac_lag_*`, `clinker_lag_*` | ✅ |
| Rolling means | `revenue_ma_{3,6}m` | ✅ (shifted by 1 for future) |
| Rolling stds | `revenue_std_{3,6}m` | ✅ (shifted by 1 for future) |
| Calendar | `month_num`, `quarter`, `year` | ✅ |
| ~~Invoice count~~ | ~~`invoice_count`~~ | ❌ removed |
| ~~Active clients~~ | ~~`active_clients`~~ | ❌ removed |
| ~~Avg discount rate~~ | ~~`avg_discount_rate`~~ | ❌ removed |
| ~~Avg invoice amount~~ | ~~`avg_invoice_amount`~~ | ❌ removed |

### No changes to `timeseries_features.py`

The four features are still computed and stored in the feature store — the dashboard and other models (segmentation, discount) still use them. Only the XGBoost revenue model stops consuming them.

## Files Changed

| File | Change |
|---|---|
| `ml_pipeline/ml_pipeline/models/revenue.py` | Add `_leaky` exclusion in `train_xgboost()` + `ensemble_forecast()`; add `_compute_future_features()` helper; change `freq='ME'` to `freq='MS'` in `train_prophet()`; shift rolling by 1 in `_compute_future_features()` |
| `docs/superpowers/specs/2026-07-30-revenue-xgboost-fix-leaky-features-design.md` | This document |

## Verification

1. Run `pytest tests/test_revenue.py` — **4 passed**
2. Run `pytest tests/` (all 38 tests) — **38 passed**
3. Run `run_full_pipeline()` — **status: success**, all 3 models train
4. XGBoost feature columns confirmed: 23 features, no leaky columns
5. July 2026 forecast with training through June 2026:
   - Prophet: 420,916,424 DA
   - XGBoost: 528,695,680 DA (own prediction, NOT Prophet fallback)
   - Ensemble: 471,306,333 DA (adaptive weight: 0.53)
