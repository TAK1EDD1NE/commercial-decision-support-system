# Data Analysis — GICA Commercial Data

## Run

From the project root (`c:\Users\pc\Desktop\gica-internship`):

```powershell
$env:PYTHONPATH = "ml_pipeline"; python ml_pipeline/scripts/analysis/run_analysis.py
```

Or with cmd:

```cmd
set PYTHONPATH=ml_pipeline && python ml_pipeline/scripts/analysis/run_analysis.py
```

## Output

Everything lands in `ml_pipeline/outputs/analysis/`:

```
outputs/analysis/
├── tables/     ← CSV summaries (open in Excel)
│   ├── 01_table_overview.csv
│   ├── 02_profile_{table}.csv
│   ├── 03_missing_values.csv
│   ├── 04_stats_{table}.csv
│   ├── 05_revenue_by_form.csv
│   ├── 05_revenue_by_payment.csv
│   ├── 05_top50_clients.csv
│   ├── 06_revenue_yearly.csv
│   ├── 06_revenue_monthly.csv
│   ├── 07_client_*.csv
│   ├── 08_discount_*.csv
│   └── 09_*.csv
│
└── charts/     ← PNG charts
    ├── 04_hist_{table}.png
    ├── 05_revenue_concentration.png
    ├── 06_monthly_revenue.png
    ├── 06_seasonality.png
    └── 08_discount_histogram.png
```

## What Each Section Does

| # | Section | What It Shows |
|---|---------|---------------|
| 1 | Table Overview | Row count, column count, memory usage per table |
| 2 | Column Profiles | Per-column: dtype, nulls %, unique values, sample data |
| 3 | Missing Values | Every non-zero null count across ALL tables, ranked |
| 4 | Numeric Distributions | `describe()` stats + histogram per key column |
| 5 | Revenue Analysis | By delivery form (SAC/VRAC/CLINKER), payment mode, top-50 clients, concentration curve |
| 6 | Temporal Trends | Yearly & monthly revenue, seasonality boxplot |
| 7 | Client Analysis | Status flags, nature, activity buckets, revenue concentration |
| 8 | Discount Analysis | Discount rate distribution, by payment mode |
| 9 | Data Quality | Before/after cleaning comparison: rows dropped, nulls filled, outliers capped |
