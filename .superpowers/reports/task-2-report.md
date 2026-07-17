# Task 2 Report: Data Cleaning — Missing Values, Outlier Handling & Cleaning Report

## Status: DONE

## Files Created
- `ml_pipeline/ml_pipeline/preprocessing/cleaning.py` — cleaning module with 4 functions:
  - `clean_all(tables)` — applies CLEANING_RULES fill strategies (zero, median, mode, drop_row, drop_column) across all tables
  - `cap_outliers(df, columns, upper_quantile=0.99)` — clips extreme values at the specified quantile
  - `build_cleaning_report(before, after)` — compares before/after DataFrames and produces a per-table, per-column summary of missing values filled and rows dropped
  - `clean_and_report(tables, outlier_cols=None)` — end-to-end pipeline: clean -> cap outliers -> report
- `ml_pipeline/tests/test_cleaning.py` — 6 tests covering zero fill, median fill, column dropping, outlier capping, report building, and integration

## Commits
- `4e50a6b` — feat: add data cleaning module with missing values, outlier handling, and cleaning report

## Test Results
- 6 passed, 0 failed, 1 FutureWarning (pandas `clip` downcasting deprecation)

## Concerns
- One `FutureWarning` from pandas about `clip` downcasting behavior (will change in a future pandas version). The code works correctly today but may need adjustment on pandas upgrade (set `pd.set_option('future.no_silent_downcasting', True)` or explicitly cast after clipping).
- The `commandes` table rule has `produit_id: "drop_column"` — this silently drops the column. If `produit_id` is ever needed downstream, this will need revisiting.

## Report File
`c:/Users/pc/Desktop/gica-internship/.superpowers/reports/task-2-report.md`
