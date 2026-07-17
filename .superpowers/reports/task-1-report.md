# Task 1 Report: Project Scaffolding, Config, and CSV Loader

## Status: DONE

### Files Created
- `ml_pipeline/requirements.txt` — Python dependencies (pinned to working versions for Python 3.12)
- `ml_pipeline/README.md` — Project overview and setup instructions
- `ml_pipeline/ml_pipeline/__init__.py` — Package init with docstring
- `ml_pipeline/ml_pipeline/config.py` — Central config (paths, constants, column mappings)
- `ml_pipeline/ml_pipeline/utils/__init__.py` — Utils package init
- `ml_pipeline/ml_pipeline/utils/date_utils.py` — Date parsing utility
- `ml_pipeline/ml_pipeline/preprocessing/__init__.py` — Preprocessing package init
- `ml_pipeline/ml_pipeline/preprocessing/loader.py` — CSV loading, column renaming, date parsing, invoice filtering
- `ml_pipeline/tests/__init__.py` — Tests package init
- `ml_pipeline/tests/conftest.py` — Shared fixtures (clients, commandes, factures, produits, projets)
- `ml_pipeline/tests/test_loader.py` — 5 tests covering load_csv, filter_invoices, load_all_csvs
- `ml_pipeline/scripts/copy_data.py` — Copies raw CSVs from Data/ to ml_pipeline/data/

### Test Results
- **5/5 passed** in `tests/test_loader.py` 
  - `test_load_csv_renames_columns` — verifies column renaming
  - `test_load_csv_date_parsing` — verifies datetime64[ns] dtype on date columns
  - `test_filter_invoices_removes_cancelled` — drops rows with annulle==1
  - `test_filter_invoices_keeps_cancelled` — keeps all rows when keep_cancelled=True
  - `test_load_all_csvs_handles_missing` — returns empty DataFrames for missing files
- Warnings: 2 FutureWarnings about `pd.to_numeric(..., errors="ignore")` deprecation (expected, per brief)

### Real Data Verification
- Copied 17 CSV files from Data/ into ml_pipeline/data/
- All 17 tables loaded successfully:
  - clients: 12,842 rows
  - commandes: 211,940 rows
  - factures: 546,409 rows
  - produits: 5 rows
  - projets: 10,199 rows
  - (12 more smaller tables)

### Changes from Brief
1. Added `DATE_FORMAT = "%Y-%m-%d %H:%M:%S.%f"` to `config.py` — loader.py imports it from config, but the brief only defined it in date_utils.py
2. Updated `requirements.txt` version pins to match Python 3.12 compatible wheels (brief's exact pins were incompatible with Python 3.12)

---

## Task 1 Fixes (Reviewer Issues)

### Status: DONE

### Fixes Applied

1. **requirements.txt** — Reverted all version pins to Python 3.11-compatible versions (pandas==2.2.0, numpy==1.26.3, scikit-learn==1.4.1, xgboost==2.0.3, prophet==1.1.5, streamlit==1.31.0, matplotlib==3.8.2, plotly==5.18.0, joblib==1.3.2, pytest==8.0.0).

2. **loader.py** — Removed unused `import numpy as np` (line 6).

3. **test_loader.py** — Removed unused imports `from pathlib import Path` and `import tempfile` (lines 4-5). Kept `import pandas as pd` because it is used by `test_load_all_csvs_handles_missing` for the `pd.DataFrame` reference.

4. **date_utils.py** — Replaced the standalone `DATE_FORMAT` definition with `from ml_pipeline.config import DATE_FORMAT`. Config.py is now the single source of truth.

### Test Results
- **5/5 passed** in `tests/test_loader.py`
  - `test_load_csv_renames_columns` — PASSED
  - `test_load_csv_date_parsing` — PASSED
  - `test_filter_invoices_removes_cancelled` — PASSED
  - `test_filter_invoices_keeps_cancelled` — PASSED
  - `test_load_all_csvs_handles_missing` — PASSED
- 2 FutureWarnings about `pd.to_numeric(..., errors="ignore")` deprecation (pre-existing, unchanged).
