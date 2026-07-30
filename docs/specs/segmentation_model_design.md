# Client Segmentation Model — Design Specification

**Author:** ML Pipeline Team
**Date:** 2026-07-22
**Status:** Ready for implementation

---

## 1. Overview

Build a client segmentation model using a **hybrid approach** that combines:

1. **Deterministic value tiers** — percentile-based revenue classification (Platinum → Bronze)
2. **RFM scoring** — weighted composite of Recency, Frequency, Monetary metrics
3. **Unsupervised behavioral clustering** — K-Means on normalized behavioral features

The output enriches each client with a value tier, an RFM score, a revenue level indicator, and a behavioral cluster label — all saved as a CSV for the commercial team and consumed by the discount recommendation model.

---

## 2. Input Data

The model reads from **one single source**: the file `client_features.parquet` produced by the shared preprocessing pipeline (`build_client_features()`). This file contains one row per client with the following columns:

| Feature | Type | Description | Source Table |
|---------|------|-------------|--------------|
| `client_id` | int | Primary key | clients |
| `nature` | int | Client nature FK | clients |
| `secteur_activite` | int | Activity sector FK | clients |
| `date_creation` | datetime | Client creation date | clients |
| `solde_terme` | float | Term balance | clients |
| `solde_avance` | float | Advance balance | clients |
| `blocked` | int | Blocked flag | clients |
| `exonhored` | int | Exonoration flag | clients |
| `total_revenue` | float | Sum of MONTANT_TTC across all invoices | factures |
| `avg_invoice_amount` | float | Mean MONTANT_TTC per invoice | factures |
| `invoice_count` | int | Number of unique invoices | factures |
| `total_remise` | float | Sum of discounts given | factures |
| `total_qt_sac` | float | Total bagged cement qty | factures |
| `total_qt_vrac` | float | Total bulk cement qty | factures |
| `total_qt_clinker` | float | Total clinker qty | factures |
| `last_invoice_date` | datetime | Most recent invoice date | factures |
| `first_invoice_date` | datetime | Earliest invoice date | factures |
| `pct_cash_payment` | float | Fraction of invoices paid in cash (0-1) | factures |
| `project_count` | int | Number of unique projects | projets |
| `total_budget` | float | Sum of project budgets | projets |
| `total_besoin_accorde` | float | Sum of approved needs | projets |
| `total_qt_livree` | float | Total delivered quantity | projets |
| `total_qt_programmee` | float | Total programmed quantity | projets |
| `delivery_ratio` | float | livree / programmee (delivery completion) | projets |
| `recency_months` | float | Months since last invoice | derived |
| `frequency` | float | Invoice count / active period (months) | derived |
| `total_volume` | float | Sum of all delivery form quantities | derived |
| `value_tier` | string | Pre-assigned tier (Platinum/Gold/Silver/Bronze) | derived |

### Threshold Constants

```
TIER_THRESHOLDS = {
    "Platinum": 0.10,   # top 10%
    "Gold":     0.30,   # next 20%
    "Silver":   0.60,   # next 30%
    "Bronze":   1.00,   # bottom 40%
}
```

---

## 3. Processing Steps (in order)

### Step 1 — Value Tier Re-assignment *(defensive)*

If `value_tier` is missing from the input, re-compute it:
- Sort clients by `total_revenue` descending
- Assign cumulative percentile ranks
- Map rank to tier:
  - rank ≤ 0.10 → `"Platinum"`
  - rank ≤ 0.30 → `"Gold"`
  - rank ≤ 0.60 → `"Silver"`
  - else → `"Bronze"`

### Step 2 — RFM Scoring

Compute three sub-scores, each on a 0–100 scale, then combine into a weighted composite.

**Recency Score** (lower recency = better):
- Take `recency_months`, cap at the 95th percentile
- `score = (1 - capped_value / max_cap) * 100`
- If recency is missing → default to 50

**Frequency Score** (higher frequency = better):
- Take `frequency`, cap at the 95th percentile
- `score = (capped_value / max_cap) * 100`
- If frequency is missing → default to 50

**Monetary Score** (higher revenue = better):
- Take `total_revenue`, cap at the 95th percentile
- `score = (capped_value / max_cap) * 100`
- If revenue is missing → default to 50

**Weighted Composite RFM Score:**
```
rfm_score = recency_score * 0.25
          + frequency_score * 0.25
          + monetary_score * 0.5
```
Clipped to [0, 100].

### Step 3 — Revenue Level Classification

A cross-sectional indicator comparing each client's average revenue per invoice against the population:

- Compute `avg_rev_per_invoice = total_revenue / invoice_count` (0 if invoice_count is 0)
- Compute the median of these averages
- Classify:
  - `avg_rev_per_invoice > median * 1.2` → `"high"`
  - `avg_rev_per_invoice < median * 0.8` → `"low"`
  - else → `"medium"`

This is **not** a time-series growth trend — it is a snapshot-level positioning relative to other clients.

### Step 4 — Behavioral Clustering (K-Means)

Select the following 6 behavioral features:
- `invoice_count`
- `avg_invoice_amount`
- `total_volume`
- `pct_cash_payment`
- `delivery_ratio`
- `recency_months`

**Preprocessing:**
- Fill any remaining nulls with the column median
- Standardize with `StandardScaler` (mean=0, std=1)
- Reduce dimensionality with PCA (keep 5 components or fewer if there are fewer features)

**Clustering:**
- Algorithm: K-Means
- Number of clusters: **5**
- `random_state`: **42**
- `n_init`: **10**
- Fit on the PCA-reduced data

**Cluster Labeling:**
- For each cluster, compute its centroid (mean position) on the first principal component
- Sort clusters by their PC1 centroid value (ascending)
- Assign human labels in order from lowest to highest:
  - `"Low-activity"`
  - `"Occasional buyers"`
  - `"Regular clients"`
  - `"High-value clients"`
  - `"Top clients"`

**Save Artifacts:**
Persist the three fitted objects with `joblib.dump` (do NOT pickle directly — use joblib):
- `cluster_scaler.pkl` — the StandardScaler
- `cluster_pca.pkl` — the PCA transformer
- `cluster_kmeans.pkl` — the fitted KMeans model

---

## 4. Output

### Output CSV (`client_segments_latest.csv`)

One row per client with the following columns:

| Column | Example | Description |
|--------|---------|-------------|
| `client_id` | 1549 | Client identifier |
| `value_tier` | Platinum | Revenue percentile tier |
| `behavioral_cluster` | High-value clients | K-Means cluster label |
| `rfm_score` | 87.3 | Weighted composite (0–100) |
| `revenue_level` | high | Cross-sectional revenue positioning |
| `total_revenue` | 12500000 | Sum of all invoice amounts |
| `total_volume` | 45000 | Total cement quantity delivered |
| `invoice_count` | 34 | Number of invoices |
| `recency_months` | 2.5 | Months since last purchase |
| `frequency` | 1.2 | Invoices per month of active period |

### Run Summary JSON

In the same output directory, save a `run_summary_<date>.json` with:
```json
{
    "model": "client_segmentation",
    "n_clients": 12842,
    "tier_distribution": {
        "Platinum": 1284,
        "Gold": 2568,
        "Silver": 3853,
        "Bronze": 5137
    },
    "cluster_distribution": {
        "Low-activity": 2500,
        "Occasional buyers": 3200,
        "Regular clients": 2800,
        "High-value clients": 2400,
        "Top clients": 1942
    }
}
```

### Output Directory

```
outputs/segments/
├── client_segments_latest.csv
└── run_summary_<YYYYMMDD_HHMMSS>.json
```

### Saved Model Artifacts Directory

```
models_saved/
├── cluster_scaler.pkl
├── cluster_pca.pkl
└── cluster_kmeans.pkl
```

---

## 5. Model/Algorithm Summary

| Component | Type | Algorithm / Method | Why |
|-----------|------|--------------------|-----|
| Value Tiers | Deterministic | Percentile rank on total_revenue | Simple, interpretable, stable across runs |
| RFM Score | Deterministic | Weighted composite with 95th percentile capping | Industry-standard scoring, protects against outlier distortion |
| Revenue Level | Deterministic | Cross-sectional median comparison | Quick snapshot of client positioning |
| Behavioral Clusters | Unsupervised | K-Means (k=5) on PCA-reduced StandardScaler features | Reveals natural groupings the commercial team can action |

---

## 6. Success Criteria

The implementation is correct when:

1. **Every client** receives exactly one value tier, one RFM score, one revenue level, and one behavioral cluster label
2. RFM scores are bounded to [0, 100]
3. Tier distribution matches the thresholds: ~10% Platinum, ~20% Gold, ~30% Silver, ~40% Bronze
4. Any client with missing feature values gets a fallback score of 50 for RFM components and `"unclustered"` for clusters
5. The 3 model artifacts are saved to `models_saved/` and can be loaded with `joblib.load()` for future inference
6. The output CSV has exactly the 10 columns listed in section 4
7. The run summary JSON contains the 4 fields shown above

---

## 7. Dependencies

- `pandas`, `numpy` — data manipulation
- `scikit-learn` — `StandardScaler`, `KMeans`, `PCA`
- `joblib` — model persistence
- Input file `client_features.parquet` from the shared preprocessing pipeline

---

## 8. Notes for Implementation

- **Do NOT hardcode file paths.** Use `config.py` constants (`MODELS_DIR`, `OUTPUTS_DIR`) for all directories.
- **Do NOT copy/paste the `_assign_value_tier` logic from the preprocessing module.** Import and reuse it if the value tier column is missing — this keeps a single source of truth.
- **The 6 behavioral cluster features must be checked for existence** before fitting K-Means. If fewer than 3 are available, skip clustering and mark all clients as `"unclustered"`.
- **Cluster labeling must be deterministic.** Sorting by PC1 centroid position ensures the same data always produces the same labels.
- **The recency delay formula uses `pd.Timestamp.now()`** — this means scores drift slightly over time, which is intentional (a client who hasn't bought in 6 months today will have a lower recency score next month).
- **Revenue level is NOT a growth trend.** It compares each client's average invoice size to the population median — a "high" client has larger-than-typical invoices, not a growing business.
