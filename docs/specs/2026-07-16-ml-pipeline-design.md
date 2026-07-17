# ML Pipeline Design — Revenue Prediction, Client Segmentation & Discount Recommendation

**Date:** 2026-07-16  
**Project:** GICA Internship — Commercial AI Pipeline  
**Status:** Design (draft)

---

## 1. Overview

A modular ML pipeline that powers three models for the commercial team of a cement company (GICA). The pipeline produces actionable outputs for both strategic planning (quarterly forecasts, client portfolio analysis) and operational decisions (per-client discount recommendations).

### The Three Models

| # | Model | Type | Output |
|---|-------|------|--------|
| 1 | **Revenue Prediction** | Time-series forecasting | Next 3 months revenue by delivery form (SAC, VRAC, CLINKER) + total with confidence intervals |
| 2 | **Client Segmentation** | Hybrid (value tiers + behavioral clusters) | Per-client: value tier (Platinum→Bronze) + behavioral cluster + growth trend |
| 3 | **Discount Recommendation** | Regression + decision optimization | Per-client recommended discount %, range, and confidence |

### Architecture Principle: Modular Pipeline with Shared Layer

```
                        ┌─────────────────────────┐
                        │  1. Shared Preprocessing │
                        │  (feature store)         │
                        └────┬──────┬──────┬───────┘
                             │      │      │
                   ┌─────────┘      │      └─────────────┐
                   ▼                ▼                    ▼
           ┌──────────────┐ ┌──────────────┐ ┌────────────────────┐
           │ Revenue      │ │ Client       │ │ Discount           │
           │ Forecast     │ │ Segmentation │ │ Recommendation     │
           │ (Prophet +   │ │ (RFM +       │ │ (XGBoost + opt     │
           │  XGBoost)    │ │  K-Means)    │ │  layer)            │
           └──────┬───────┘ └──────────────┘ └────────┬───────────┘
                  │                                    │
                  └──────────── feedback ──────────────┘
                        (revenue forecast feeds
                         discount recommendation)
```

---

## 2. Data Model & Entity Relationships

### Source Tables

```
clients ──────┬──── projets ──────┬──── commandes ──────┐
              │   (per client,     │                     │
              │    multiple)       │                     │
              │                    │                     │
              │                    └── factures          │
              │                    (invoices, one per    │
              │                     order)               │
              │                                         │
              ├── nature_client (reference table)        │
              ├── secterus (activity sector reference)   │
              ├── segments (activity segment reference)  │
              ├── remises (historical discount rules)    │
              ├── ristournes* (rebate calculations)      │
              └── bonus* (bonus calculations)            │
                                                        │
              programmes ────────────────────────────────┘
                 (monthly production plans)
```

### Key Relationships

- A **client** has many **projects** (projets)
- A **project** has many **orders** (commandes)
- An **order** results in one **invoice** (facture) — the revenue record
- **Products** exist implicitly through quantity columns (`QT_SAC`, `QT_VRAC`, `QT_CLINKER`), not through foreign keys (PRODUIT_ID is unused in transactional tables)
- **Remises** define discount percentages (by sector × date range × optionally product form)
- **Ristournes / Bonus** are periodic rebates calculated per client

### Feature Store Levels

| Level | Granularity | Used By |
|-------|-------------|---------|
| Client features | One row per client | Segmentation, Discount |
| Client-monthly | One row per client-month | Revenue (client-level features) |
| Monthly totals | One row per month | Revenue (time-series target) |
| Project features | One row per project | Discount |
| Discount history | One row per historical discount | Discount |

---

## 3. Shared Preprocessing Pipeline

### 3.1 Raw Data Loading & Cleaning

| Action | Detail |
|--------|--------|
| Load CSVs | Standardize column names (snake_case), parse date columns |
| Handle invalid records | Keep ALL records (blocked clients, cancelled invoices) for segmentation; flag them for revenue/discount models |
| Handle nulls | Quantity columns → 0 (null = no delivery), amount columns → 0, dates → NaT |
| Type casting | Quantities → float, monetary amounts → float, dates → datetime |
| Encode delivery form | Infer from quantity columns: which form has value > 0 per row |

### 3.2 Feature Engineering — Client Level

- **Recency**: Months since last invoice
- **Frequency**: Number of invoices / orders per period
- **Monetary**: Total revenue (MONTANT_TTC), avg invoice amount
- **Volume by form**: Total QT_SAC, QT_VRAC, QT_CLINKER over history
- **Payment behavior**: % cash vs credit, avg payment delay
- **Demographics**: Sector, nature (Public/Private/Foreign), segment, wilaya
- **Status flags**: BLOCKED, EXONHORED, VALIDE, BLOQUED
- **Balance indicators**: SOLDE_TERME, SOLDE_AVANCE

### 3.3 Feature Engineering — Time-Series Level

- Monthly/quarterly aggregation of MONTANT_TTC by delivery form and total
- Monthly counts of active clients, invoices, projects
- Lag features: t-1, t-3, t-6, t-12 months values
- Rolling statistics: 3-month and 6-month moving averages, trend slopes
- Calendar features: month, quarter, year

### 3.4 Feature Engineering — Project Level

- Budget vs actual: BESOIN_ACCORDE vs TOT_QT_LIVREE
- Completion ratio: delivered / programmed quantities
- Project duration (months), delay status
- Segment, wilaya

### 3.5 Feature Store Output

```
feature_store/
├── client_features.parquet
├── client_monthly.parquet
├── monthly_totals.parquet
├── project_features.parquet
├── discount_history.parquet
└── scalers/
    ├── client_scaler.pkl
    └── rev_scaler.pkl
```

---

## 4. Model 1 — Revenue Prediction

### Approach: Prophet + XGBoost Ensemble

Separate **Prophet** models per delivery form (SAC, VRAC, CLINKER) to capture distinct seasonality patterns, plus a **shared XGBoost** regressor with a "product form" indicator column for feature-driven prediction. An ensemble layer learns to blend their outputs.

| Component | Role |
|-----------|------|
| Prophet (per form) | Trend, weekly/monthly/quarterly seasonality, confidence intervals |
| XGBoost (shared) | Feature-driven: lag values, rolling stats, client counts, active projects, avg discount, month indicators |
| Ensemble | Weighted average — learned weights on holdout validation |

### Target

- **4 targets:** Total MONTANT_TTC, SAC MONTANT_TTC, VRAC MONTANT_TTC, CLINKER MONTANT_TTC
- **Granularity:** Monthly aggregates
- **Horizon:** 3 months ahead

### Training & Validation

| Aspect | Detail |
|--------|--------|
| Train/val split | Time-series split: first 80% of months → train, last 20% → test |
| Metrics | MAE (absolute error, intuitive), MAPE (percentage error), RMSE |
| Prophet hyperparams | Seasonality mode (additive/multiplicative), changepoint prior scale |
| XGBoost hyperparams | n_estimators, max_depth, learning_rate, subsample (tuned via time-series CV) |

### Outputs

- 3-month forecast table (month, total, per-form, lower_bound, upper_bound)
- Feature importance chart (XGBoost)
- Actual vs predicted plot for validation period
- CSV export: `outputs/forecasts/revenue_forecast_{run_date}.csv`

---

## 5. Model 2 — Client Segmentation

### Approach: RFM Scoring + K-Means Behavioral Clustering (Hybrid)

Two independent layers that overlay on each other:

### Layer 1 — Value Tiers (deterministic)

| Tier | Criteria |
|------|----------|
| Platinum | Top 10% by lifetime revenue (MONTANT_TTC) |
| Gold | Next 20% |
| Silver | Next 30% |
| Bronze | Bottom 40% |

Also: Volume score, Profitability score (margin / discount sensitivity), Growth score (12-month revenue trend)

### Layer 2 — Behavioral Clusters (unsupervised)

**Input features** (from client_features.parquet):
- Frequency (invoices/month)
- Avg invoice value
- % cash vs credit payments
- Preferred delivery form (SAC-dominant / VRAC-dominant / mixed)
- Recency trend
- Revenue stability (coefficient of variation)
- Sector, nature, wilaya (encoded)

**Process:**
1. StandardScaler normalization
2. Optional PCA reduction (~10 components)
3. K-Means: silhouette score to find optimal K (expected 4–6 clusters)
4. Manual cluster labeling (e.g., "High-volume regulars", "Occasional project buyers", "At-risk / declining", "New / low-activity")

### Outputs

```
Client_ID | Value_Tier | Behavioral_Cluster | RFM_Score | Growth_Trend
   1549   |  Platinum  | High-volume payers  |    92     |  increasing
    782   |    Gold    | Occasional project  |    65     |    stable
   2090   |   Silver   | Distressed/declining|    38     |  declining
```

- CSV export: `outputs/segments/client_segments_{run_date}.csv`
- Cluster profile summary (mean feature values per cluster)

---

## 6. Model 3 — Discount Recommendation

### Approach: XGBoost Regressor + Decision Optimization Layer

Two-stage model: first predict the "expected discount" from historical patterns, then optimize it against learned bounds.

### Stage 1 — Expected Discount (XGBoost Regressor)

**Features:**
- Client value tier and behavioral cluster
- Sector, nature, payment history
- Project budget and completion ratio
- Delivery form (SAC / VRAC / CLINKER)
- Month, quarter
- Revenue forecast from Model 1 (total expected demand)
- Client's historical average discount

**Target:** Historical discount rate (MONTANT_REMISE / base amount)

Model learns: *"Given similar circumstances in the past, what discount was applied?"*

### Stage 2 — Optimization Layer

Adjusts the XGBoost prediction using learned bounds:

```
Constraints (learned from historical data distribution):
  - Min discount: 0%
  - Max discount: p95 of historical discounts for this client tier
  - Recommended discount = clip(XGBoost_prediction, 0, p95)

Optional adjustment:
  - If revenue forecast < target → lean +0.5% (volume incentive)
  - If client growth_trend == "declining" → lean +1% (retention)
```

**No hardcoded business rules** — all bounds emerge from data.

### Training & Validation

| Aspect | Detail |
|--------|--------|
| Train/val split | Time-series split |
| Target | Historical discount percentage |
| Metrics | MAE on predicted vs actual discount; profit-lift backtesting |
| Feature importance | Identify what drives discount decisions |

### Outputs

- Per-client recommendation with range and confidence
- Feature importance (what drove the discount)
- CSV export: `outputs/discounts/discount_recs_{run_date}.csv`

---

## 7. Pipeline Orchestration & Deployment

### Docker Architecture

```
docker-compose.yml
├── service: ml-pipeline
│   ├── Build: Python 3.11 + dependencies
│   ├── Mounts: data/ (CSV inputs), outputs/ (results),
│   │           models_saved/ (persisted models)
│   └── Runs: preprocessing → feature engineering → 
│             all 3 models in sequence
│
├── service: dashboard
│   ├── Build: Streamlit app
│   ├── Port: 8501
│   ├── Mounts: outputs/ (reads latest results)
│   └── Serves: interactive reports for commercial team
│
└── volumes (bind mounts):
    ├── ./data:/app/data          ← Company drops CSV files here
    ├── ./outputs:/app/outputs    ← Model outputs land here
    └── ./models_saved:/app/models_saved  ← Persisted models
```

### Execution Flow

1. **Trigger:** Docker container run (manual or via VM cron/Task Scheduler)
2. **Step 1:** Preprocessing → feature store
3. **Step 2a:** Client segmentation (parallelizable with 2b)
4. **Step 2b:** Revenue forecasting (parallelizable with 2a)
5. **Step 3:** Discount recommendation (depends on 2a and 2b)
6. **Step 4:** Export results to outputs/
7. **Dashboard:** Always running, reads from outputs/ volume

### Tech Stack

| Layer | Technology |
|-------|------------|
| Language | Python 3.11 |
| Data processing | pandas, numpy |
| ML framework | scikit-learn, XGBoost, Prophet |
| Orchestration | Python scripts, Docker |
| Dashboard | Streamlit |
| Visualization | Matplotlib, Plotly |
| Model persistence | joblib |
| Containerization | Docker + docker-compose |

### Schedule

| Run Type | Frequency | Models |
|----------|-----------|--------|
| Full pipeline | Monthly (or weekly if data refreshes frequently) | All 3 models |
| Quick inference | On-demand (run only prediction, no retrain) | All 3 using saved models |

---

## 8. Outputs & Commercial Team Usage

| Output | Format | Delivery |
|--------|--------|----------|
| Revenue forecast (3 months) | CSV + Dashboard chart | Dashboard + saved CSV |
| Client segments with scores | CSV + Dashboard table | Dashboard + saved CSV |
| Discount recommendations | CSV per client | Dashboard + saved CSV |
| Feature importance reports | Charts | Dashboard section |
| Run summary | JSON | Archived in outputs/ |

### Dashboard Pages (Streamlit)

1. **Revenue Forecast** — time-series chart with confidence bands, by-form breakdown
2. **Client Segmentation** — filterable table + cluster map (scatter/PCA plot), tier distribution pie chart
3. **Discount Recommendations** — per-client table, filter by tier/cluster, PDF export
4. **Model Health** — recent metrics, data staleness alerts

---

## 9. Future Considerations (Out of Scope for v1)

- Connecting to a live database instead of CSV drops
- Automated retraining triggered by data drift detection
- A/B testing framework for discount recommendations
- API endpoint for real-time discount lookups
- Incorporating macroeconomic indicators (construction index, interest rates)
