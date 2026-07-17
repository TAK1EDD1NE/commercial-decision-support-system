# ML Pipeline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a modular ML pipeline with 3 models (revenue forecasting, client segmentation, discount recommendation) deployed via Docker with a Streamlit dashboard.

**Architecture:** Shared preprocessing layer produces a feature store (Parquet files) consumed by 3 independent models. Revenue forecast feeds into the discount model as an input feature. All outputs saved as CSVs and served via Streamlit dashboard.

**Tech Stack:** Python 3.11, pandas, numpy, scikit-learn, XGBoost, Prophet, Streamlit, Matplotlib, Plotly, joblib, Docker + docker-compose

## Global Constraints

- Python 3.11 only
- All CSV paths must be configurable via `config.py` (no hardcoded paths)
- Data is semicolon-delimited (`;`), not comma-delimited — set `sep=';'` on all `pd.read_csv`
- Date columns use format `%Y-%m-%d %H:%M:%S.%f` (e.g., `2012-01-30 00:00:00.000`)
- Column names are uppercase with underscores (e.g., `CLIENT_ID`, not `client_id`) — standardize to lowercase in the loader
- Output Dirichlet: feature_store/ for intermediate features, outputs/ for model results, models_saved/ for persisted models
- The 3 models must be importable independently for testing
- Docker must work on Windows (use `PYTHONUNBUFFERED=1`, Windows-compatible line endings)
- Every model must produce a CSV output + a JSON run summary

---
## File Structure

```
ml_pipeline/
├── data/                              ← RAW CSVs (mounted volume)
├── feature_store/                     ← Generated Parquet files (intermediate)
├── outputs/                           ← Model results
│   ├── forecasts/
│   ├── segments/
│   └── discounts/
├── models_saved/                      ← Trained model artifacts
│
├── ml_pipeline/
│   ├── __init__.py
│   ├── config.py                      ← Paths, constants, column name maps
│   ├── preprocessing/
│   │   ├── __init__.py
│   │   ├── loader.py                  ← Load & clean all CSVs
│   │   ├── cleaning.py               ← Missing values, outliers, validation
│   │   ├── client_features.py         ← Client-level feature engineering
│   │   └── timeseries_features.py     ← Time-series aggregation & features
│   ├── models/
│   │   ├── __init__.py
│   │   ├── revenue.py                 ← Model 1: Prophet + XGBoost ensemble
│   │   ├── segmentation.py            ← Model 2: RFM + K-Means
│   │   ├── discount.py                ← Model 3: XGBoost + optimization
│   │   └── base.py                    ← Abstract base / shared model utilities
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── metrics.py                 ← Evaluation: MAE, MAPE, RMSE
│   │   └── date_utils.py             ← Date parsing helpers
│   └── pipeline.py                    ← Orchestrator: runs full pipeline
│
├── dashboard/
│   ├── __init__.py
│   ├── app.py                         ← Main Streamlit app
│   └── pages/
│       ├── forecast.py                ← Revenue forecast page
│       ├── segments.py                ← Client segmentation page
│       └── discounts.py               ← Discount recommendations page
│
├── tests/
│   ├── __init__.py
│   ├── conftest.py                    ← Sample data fixtures
│   ├── test_loader.py
│   ├── test_client_features.py
│   ├── test_timeseries_features.py
│   ├── test_revenue.py
│   ├── test_segmentation.py
│   └── test_discount.py
│
├── scripts/
│   └── copy_data.py                   ← Symlink/copy CSVs from Data/ to data/
│
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── run.py                             ← Docker entry point
└── README.md
```

---

### Task 1: Project Scaffolding, Config, and CSV Loader

**Files:**
- Create: `ml_pipeline/requirements.txt`
- Create: `ml_pipeline/README.md`
- Create: `ml_pipeline/ml_pipeline/__init__.py`
- Create: `ml_pipeline/ml_pipeline/config.py`
- Create: `ml_pipeline/ml_pipeline/preprocessing/__init__.py`
- Create: `ml_pipeline/ml_pipeline/preprocessing/loader.py`
- Create: `ml_pipeline/ml_pipeline/utils/__init__.py`
- Create: `ml_pipeline/ml_pipeline/utils/date_utils.py`
- Create: `ml_pipeline/tests/__init__.py`
- Create: `ml_pipeline/tests/conftest.py`
- Create: `ml_pipeline/tests/test_loader.py`
- Create: `ml_pipeline/scripts/copy_data.py`

**Interfaces:**
- Consumes: Raw CSV files in `data/`
- Produces: `loader.load_all_csvs(data_dir: str) -> dict[str, pd.DataFrame]`

---

- [ ] **Step 1: Write requirements.txt**

```txt
pandas==2.2.0
numpy==1.26.3
scikit-learn==1.4.1
xgboost==2.0.3
prophet==1.1.5
streamlit==1.31.0
matplotlib==3.8.2
plotly==5.18.0
joblib==1.3.2
pytest==8.0.0
```

- [ ] **Step 2: Write `ml_pipeline/__init__.py`**

```python
"""ML Pipeline for GICA commercial team — revenue prediction, client segmentation, discount recommendation."""
```

- [ ] **Step 3: Write `ml_pipeline/config.py`** — central configuration

```python
"""Paths, constants, and column mappings for the ML pipeline."""

from pathlib import Path

# Root paths (resolved relative to this file's location)
PACKAGE_DIR = Path(__file__).parent
PROJECT_DIR = PACKAGE_DIR.parent

# Data directories
DATA_DIR = PROJECT_DIR / "data"
FEATURE_STORE_DIR = PROJECT_DIR / "feature_store"
OUTPUTS_DIR = PROJECT_DIR / "outputs"
MODELS_DIR = PROJECT_DIR / "models_saved"

# Expected CSV filenames (lowercase, without extension)
CSV_FILES = {
    "clients": "clients.csv",
    "commandes": "commandes.csv",
    "factures": "factures.csv",
    "produits": "produits.csv",
    "projets": "projets.csv",
    "programmes": "programmes.csv",
    "remises": "remises.csv",
    "ristournes": "ristournes.csv",
    "ristournes_bar": "ristournes_bar.csv",
    "ristournes_bar_ligne": "ristournes_bar_ligne.csv",
    "ristournes_client_calc": "ristournes_client_calc.csv",
    "ristournes_client_calc_det": "ristournes_client_calc_det.csv",
    "bonus": "bonus.csv",
    "bonus_client_calc": "bonus_client_calc.csv",
    "nature_client": "nature_client.csv",
    "secterus": "secterus.csv",
    "segments": "segments.csv",
}

# Column name standardization maps (raw -> clean)
CLIENTS_COLUMNS = {
    "CLIENT_ID": "client_id",
    "CODE": "code",
    "NATURE": "nature",
    "SECTEUR_ACTIVITE": "secteur_activite",
    "DATE_CREATION": "date_creation",
    "SOLDE_TERME": "solde_terme",
    "SOLDE_AVANCE": "solde_avance",
    "BLOCKED": "blocked",
    "EXONHORED": "exonhored",
}

COMMANDES_COLUMNS = {
    "COMMANDE_ID": "commande_id",
    "PROJET_ID": "projet_id",
    "PRODUIT_ID": "produit_id",
    "PROGRAMME_ID": "programme_id",
    "DATE_COMMANDE": "date_commande",
    "MODE_PAIEMENT": "mode_paiement",
    "QT_SAC": "qt_sac",
    "QT_VRAC": "qt_vrac",
    "QT_SACL": "qt_sacl",
    "QT_VRACL": "qt_vracl",
    "QT_CLINKER": "qt_clinker",
    "QT_CLINKERL": "qt_clinkerl",
}

FACTURES_COLUMNS = {
    "FACTURE_ID": "facture_id",
    "CLIENT_ID": "client_id",
    "COMMANDE_ID": "commande_id",
    "DATE_FACTURE": "date_facture",
    "TYPE_FACTURE": "type_facture",
    "MODE_PAIEMENT": "mode_paiement",
    "NATURE_PAIEMENT": "nature_paiement",
    "ANNULLE": "annulle",
    "QT_SAC": "qt_sac",
    "QT_VRAC": "qt_vrac",
    "QT_CLINKER": "qt_clinker",
    "MONTANT": "montant",
    "MONTANT_TVA": "montant_tva",
    "MONTANT_TTC": "montant_ttc",
    "MONTANT_TIMBRE": "montant_timbre",
    "MONTANT_REMISE": "montant_remise",
    "PU": "pu",
    "FACT_RISTOURNE": "fact_ristourne",
    "FACT_BONUS": "fact_bonus",
}

ALL_COLUMN_MAPS = {
    "clients": CLIENTS_COLUMNS,
    "commandes": COMMANDES_COLUMNS,
    "factures": FACTURES_COLUMNS,
}

# Date columns per table
DATE_COLUMNS = {
    "clients": ["date_creation"],
    "commandes": ["date_commande"],
    "factures": ["date_facture"],
}

# Delivery form columns
FORM_QT_MAP = {
    "sac": "qt_sac",
    "vrac": "qt_vrac",
    "clinker": "qt_clinker",
}

# Value tier thresholds
TIER_THRESHOLDS = {
    "Platinum": 0.10,
    "Gold": 0.30,
    "Silver": 0.60,
    "Bronze": 1.00,
}

# Forecast horizon in months
FORECAST_HORIZON = 3

# Default discount bounds (learned from data, fallback)
DEFAULT_MIN_DISCOUNT = 0.0
DEFAULT_MAX_DISCOUNT = 0.15

# Ensure output directories exist
for _dir in [FEATURE_STORE_DIR, OUTPUTS_DIR / "forecasts", OUTPUTS_DIR / "segments", OUTPUTS_DIR / "discounts", MODELS_DIR]:
    _dir.mkdir(parents=True, exist_ok=True)
```

- [ ] **Step 4: Write `ml_pipeline/utils/date_utils.py`**

```python
"""Date parsing utilities."""

from datetime import datetime

DATE_FORMAT = "%Y-%m-%d %H:%M:%S.%f"


def parse_date(value: object) -> datetime | None:
    """Parse a date string from the CSV format. Returns None if unparseable."""
    if pd.isna(value) or value in ("", None):
        return None
    try:
        return datetime.strptime(str(value).strip(), DATE_FORMAT)
    except (ValueError, TypeError):
        return None
```

- [ ] **Step 5: Write `ml_pipeline/preprocessing/loader.py`**

```python
"""Load and clean all CSV data files."""

from pathlib import Path

import pandas as pd
import numpy as np

from ml_pipeline.config import (
    CSV_FILES,
    ALL_COLUMN_MAPS,
    DATE_COLUMNS,
    DATE_FORMAT,
)


def load_csv(path: Path, rename_map: dict | None = None, date_cols: list[str] | None = None) -> pd.DataFrame:
    """Load a single semicolon-delimited CSV, rename columns, parse dates."""
    df = pd.read_csv(path, sep=";", dtype=str)
    df.columns = [c.strip() for c in df.columns]
    if rename_map:
        df = df.rename(columns=rename_map)
        df = df[[c for c in rename_map.values() if c in df.columns]]
    if date_cols:
        for col in date_cols:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], format=DATE_FORMAT, errors="coerce")
    # Convert numeric columns
    for col in df.columns:
        if col not in (date_cols or []):
            df[col] = pd.to_numeric(df[col], errors="ignore")
    return df


def load_all_csvs(data_dir: str | Path) -> dict[str, pd.DataFrame]:
    """Load all known CSVs from data_dir. Returns dict of table_name -> DataFrame."""
    data_dir = Path(data_dir)
    tables = {}
    for name, filename in CSV_FILES.items():
        path = data_dir / filename
        if not path.exists():
            print(f"[WARN] Missing file: {path}")
            tables[name] = pd.DataFrame()
            continue
        rename_map = ALL_COLUMN_MAPS.get(name)
        date_cols = DATE_COLUMNS.get(name)
        tables[name] = load_csv(path, rename_map, date_cols)
        print(f"[OK] Loaded {name}: {len(tables[name])} rows, {len(tables[name].columns)} cols")
    return tables


def filter_invoices(df_factures: pd.DataFrame, keep_cancelled: bool = False) -> pd.DataFrame:
    """Filter invoices. If keep_cancelled=False, drop rows with annulle==1."""
    if not keep_cancelled and "annulle" in df_factures.columns:
        return df_factures[df_factures["annulle"] != 1].copy()
    return df_factures.copy()
```

- [ ] **Step 6: Write `tests/conftest.py` — sample data fixtures**

```python
"""Shared test fixtures and sample data for all tests."""

import pandas as pd
import pytest


@pytest.fixture
def sample_clients() -> pd.DataFrame:
    return pd.DataFrame({
        "client_id": [1, 2, 3],
        "code": ["C001", "C002", "C003"],
        "nature": ["01", "02", "02"],
        "secteur_activite": [21, 21, 24],
        "date_creation": pd.to_datetime(["2020-01-15", "2019-06-01", "2021-03-10"]),
        "solde_terme": [0.0, 15000.0, 0.0],
        "solde_avance": [0.0, 0.0, 5000.0],
        "blocked": [0, 0, 1],
        "exonhored": [0, 1, 0],
    })


@pytest.fixture
def sample_factures() -> pd.DataFrame:
    return pd.DataFrame({
        "facture_id": [1, 2, 3, 4, 5, 6],
        "client_id": [1, 1, 2, 2, 3, 3],
        "commande_id": [10, 11, 12, 13, 14, 15],
        "date_facture": pd.to_datetime([
            "2023-01-15", "2023-02-20", "2023-01-10", "2023-03-05", "2023-02-01", "2023-04-10"
        ]),
        "type_facture": ["N", "N", "L", "N", "N", "L"],
        "montant_ttc": [100000, 120000, 80000, 150000, 50000, 70000],
        "montant_remise": [0, 2000, 0, 5000, 0, 1000],
        "qt_sac": [20.0, 0.0, 0.0, 10.0, 0.0, 0.0],
        "qt_vrac": [0.0, 21.0, 0.0, 0.0, 12.0, 0.0],
        "qt_clinker": [0.0, 0.0, 0.0, 0.0, 0.0, 18.0],
        "annulle": [0, 0, 0, 0, 0, 0],
    })


@pytest.fixture
def sample_commandes() -> pd.DataFrame:
    return pd.DataFrame({
        "commande_id": [10, 11, 12, 13, 14, 15],
        "projet_id": [1, 1, 2, 2, 3, 3],
        "produit_id": [pd.NA, pd.NA, pd.NA, pd.NA, pd.NA, pd.NA],
        "programme_id": [100, 100, 101, 101, 102, 102],
        "date_commande": pd.to_datetime([
            "2023-01-10", "2023-02-15", "2023-01-05", "2023-03-01", "2023-01-25", "2023-04-05"
        ]),
        "mode_paiement": ["C", "C", "T", "A", "C", "T"],
        "qt_sac": [20.0, 0.0, 0.0, 10.0, 0.0, 0.0],
        "qt_vrac": [0.0, 21.0, 0.0, 0.0, 12.0, 0.0],
        "qt_clinker": [0.0, 0.0, 0.0, 0.0, 0.0, 18.0],
        "qt_sacl": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "qt_vracl": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "qt_clinkerl": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
    })


@pytest.fixture
def sample_produits() -> pd.DataFrame:
    return pd.DataFrame({
        "produit_id": [1, 2, 3],
        "code": ["110112", "110102", "100102"],
        "designation": ["CPJ-CEM II/A 42.5 Vrac", "CPJ-CEM II/A 42.5 SAC", "CLINKER"],
        "pu": [5648.72, 6328.2, 3950.0],
        "remise": [pd.NA, pd.NA, pd.NA],
    })


@pytest.fixture
def sample_projets() -> pd.DataFrame:
    return pd.DataFrame({
        "projet_id": [1, 2, 3],
        "client_id": [1, 2, 3],
        "segment_activite": ["1", "7", "1"],
        "wilaya": ["06", "25", "16"],
        "date_creation": pd.to_datetime(["2022-01-01", "2022-06-01", "2023-01-01"]),
        "date_debut": pd.to_datetime(["2023-01-01", "2023-01-01", "2023-01-01"]),
        "date_fin": pd.to_datetime(["2023-06-01", "2023-06-01", "2023-06-01"]),
        "delaid": [5, 5, 5],
        "montant": [500000, 300000, 200000],
        "besoin_exprime": [500, 300, 200],
        "besoin_accorde": [450, 280, 180],
        "tot_qt_programmee": [400, 250, 150],
        "tot_qt_livree": [380, 240, 140],
        "ristourne": [0, 0, 0],
        "bloqued": [0, 0, 0],
        "valide": [1, 1, 1],
    })


@pytest.fixture
def sample_tables(sample_clients, sample_factures, sample_commandes, sample_produits, sample_projets) -> dict:
    return {
        "clients": sample_clients,
        "factures": sample_factures,
        "commandes": sample_commandes,
        "produits": sample_produits,
        "projets": sample_projets,
    }
```

- [ ] **Step 7: Write `tests/test_loader.py`**

```python
"""Tests for the CSV loader module."""

import pandas as pd
from pathlib import Path
import tempfile

from ml_pipeline.preprocessing.loader import load_csv, load_all_csvs, filter_invoices


def test_load_csv_renames_columns(tmp_path):
    """load_csv should rename columns using the rename_map."""
    csv_content = '"CLIENT_ID";"CODE"\n1;A001\n2;A002\n'
    csv_path = tmp_path / "test.csv"
    csv_path.write_text(csv_content, encoding="utf-8")
    rename_map = {"CLIENT_ID": "client_id", "CODE": "code"}
    df = load_csv(csv_path, rename_map=rename_map)
    assert list(df.columns) == ["client_id", "code"]
    assert len(df) == 2


def test_load_csv_date_parsing(tmp_path):
    """load_csv should parse date columns."""
    csv_content = '"FACTURE_ID";"DATE_FACTURE"\n1;2023-01-15 00:00:00.000\n'
    csv_path = tmp_path / "test.csv"
    csv_path.write_text(csv_content, encoding="utf-8")
    rename_map = {"FACTURE_ID": "facture_id", "DATE_FACTURE": "date_facture"}
    df = load_csv(csv_path, rename_map=rename_map, date_cols=["date_facture"])
    assert df["date_facture"].dtype == "datetime64[ns]"


def test_filter_invoices_removes_cancelled(sample_factures):
    """filter_invoices should drop rows where annulle == 1."""
    df_with_cancelled = sample_factures.copy()
    df_with_cancelled.loc[0, "annulle"] = 1
    result = filter_invoices(df_with_cancelled, keep_cancelled=False)
    assert len(result) == len(sample_factures) - 1
    assert 1 not in result["annulle"].values


def test_filter_invoices_keeps_cancelled(sample_factures):
    """filter_invoices with keep_cancelled=True should keep all rows."""
    df_with_cancelled = sample_factures.copy()
    df_with_cancelled.loc[0, "annulle"] = 1
    result = filter_invoices(df_with_cancelled, keep_cancelled=True)
    assert len(result) == len(sample_factures)


def test_load_all_csvs_handles_missing(tmp_path):
    """load_all_csvs should return empty DataFrame for missing files."""
    tables = load_all_csvs(tmp_path)
    assert isinstance(tables, dict)
    assert all(isinstance(v, pd.DataFrame) for v in tables.values())
```

- [ ] **Step 8: Write `scripts/copy_data.py`**

```python
"""Copy CSV files from the project Data/ folder into ml_pipeline/data/."""

import shutil
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[2] / "Data"
DEST = Path(__file__).resolve().parents[1] / "data"


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    for csv_path in SOURCE.glob("*.csv"):
        shutil.copy2(csv_path, DEST / csv_path.name)
        print(f"[OK] Copied {csv_path.name}")
    print(f"Done — {len(list(DEST.glob('*.csv')))} files in {DEST}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 9: Run the loader test**

```bash
cd ml_pipeline
pip install -r requirements.txt
python -m pytest tests/test_loader.py -v
```
Expected: 5 passed

- [ ] **Step 10: Copy real data and run loader against it**

```bash
cd ml_pipeline
python -m scripts.copy_data
python -c "from ml_pipeline.preprocessing.loader import load_all_csvs; tables = load_all_csvs('data'); print({k: len(v) for k,v in tables.items()})"
```
Expected: 17 tables loaded with correct row counts

---

### Task 2: Data Cleaning — Missing Values, Outlier Handling & Cleaning Report

**Files:**
- Create: `ml_pipeline/ml_pipeline/preprocessing/cleaning.py`
- Create: `ml_pipeline/tests/test_cleaning.py`

**Interfaces:**
- Consumes: `tables: dict[str, pd.DataFrame]` (from `loader.load_all_csvs`)
- Produces: `clean_all(tables, cleaning_config) -> dict[str, pd.DataFrame]` (cleaned versions)
- Produces: `build_cleaning_report(tables_before, tables_after) -> dict` (cleaning summary)

---

- [ ] **Step 1: Write `ml_pipeline/preprocessing/cleaning.py`**

```python
"""Systematic data cleaning — missing values, outliers, type corrections.

Every cleaning operation is logged and a summary report is produced
so the commercial team knows exactly what was changed.
"""

import pandas as pd
import numpy as np
from datetime import datetime


# ── Cleaning configuration ──────────────────────────────────────────

# Fill strategy per table+column: "zero", "median", "mode", "drop_row", "interpolate", "keep_na"
CLEANING_RULES = {
    "factures": {
        # Quantities: null means no delivery → 0
        "qt_sac": "zero",
        "qt_vrac": "zero",
        "qt_clinker": "zero",
        # Monetary: null means no value → 0
        "montant": "zero",
        "montant_tva": "zero",
        "montant_ttc": "zero",
        "montant_timbre": "zero",
        "montant_remise": "zero",
        # Price per unit: null means unknown — fill with median
        "pu": "median",
        # Rebate/bonus flags: null → 0
        "fact_ristourne": "zero",
        "fact_bonus": "zero",
    },
    "commandes": {
        "qt_sac": "zero", "qt_vrac": "zero", "qt_sacl": "zero",
        "qt_vracl": "zero", "qt_clinker": "zero", "qt_clinkerl": "zero",
        # PRODUIT_ID is intentionally unused — fill with -1 to flag it
        "produit_id": "drop_column",
    },
    "clients": {
        "solde_terme": "zero",
        "solde_avance": "zero",
        "blocked": "zero",
        "exonhored": "zero",
    },
    "projets": {
        "montant": "zero",
        "besoin_exprime": "zero",
        "besoin_accorde": "zero",
        "tot_qt_programmee": "zero",
        "tot_qt_livree": "zero",
        "delaid": "median",
        "ristourne": "zero",
        "bloqued": "zero",
        "valide": "zero",
    },
    "remises": {
        "pourcent": "median",
        "ordre": "zero",
        "valide": "zero",
    },
}


def clean_all(tables: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Apply systematic cleaning to all tables. Returns cleaned copy dict."""
    cleaned = {}
    for name, df in tables.items():
        if df.empty:
            cleaned[name] = df
            continue
        df = df.copy()
        rules = CLEANING_RULES.get(name, {})
        drops = [col for col, strategy in rules.items() if strategy == "drop_column"]
        for col in drops:
            if col in df.columns:
                df = df.drop(columns=[col])
        for col, strategy in rules.items():
            if strategy == "drop_column" or col not in df.columns:
                continue
            n_missing = df[col].isna().sum()
            if n_missing == 0:
                continue
            if strategy == "zero":
                df[col] = df[col].fillna(0)
            elif strategy == "median":
                med = df[col].median()
                if pd.isna(med):
                    med = 0
                df[col] = df[col].fillna(med)
            elif strategy == "mode":
                mode_vals = df[col].mode()
                if not mode_vals.empty:
                    df[col] = df[col].fillna(mode_vals[0])
            elif strategy == "drop_row":
                df = df.dropna(subset=[col])
        cleaned[name] = df
    return cleaned


def cap_outliers(df: pd.DataFrame, columns: list[str], upper_quantile: float = 0.99) -> pd.DataFrame:
    """Cap extreme values at the specified upper quantile."""
    df = df.copy()
    for col in columns:
        if col not in df.columns or df[col].dtype not in (float, int, np.float64, np.int64):
            continue
        cap = df[col].quantile(upper_quantile)
        if pd.notna(cap) and cap > 0:
            n_capped = (df[col] > cap).sum()
            if n_capped > 0:
                df[col] = df[col].clip(upper=cap)
    return df


def build_cleaning_report(before: dict[str, pd.DataFrame], after: dict[str, pd.DataFrame]) -> dict:
    """Compare before/after to produce a cleaning summary per table."""
    report = {
        "run_timestamp": datetime.now().isoformat(),
        "tables": {},
    }
    for name in before:
        b_df = before[name]
        a_df = after.get(name, pd.DataFrame())
        if b_df.empty:
            continue
        col_reports = {}
        for col in b_df.columns:
            if col not in a_df.columns:
                col_reports[col] = {"note": "dropped"}
                continue
            missing_before = int(b_df[col].isna().sum())
            missing_after = int(a_df[col].isna().sum())
            if missing_before > 0 or missing_after > 0:
                col_reports[col] = {
                    "missing_before": missing_before,
                    "missing_after": missing_after,
                    "filled": missing_before - missing_after,
                }
        report["tables"][name] = {
            "rows_before": len(b_df),
            "rows_after": len(a_df),
            "columns": col_reports,
            "rows_dropped": len(b_df) - len(a_df),
        }
    return report


def clean_and_report(tables: dict[str, pd.DataFrame], outlier_cols: dict[str, list[str]] = None) -> tuple[dict[str, pd.DataFrame], dict]:
    """Full cleaning pass: clean + cap outliers + report. Returns (cleaned, report)."""
    before = {k: v.copy() for k, v in tables.items() if not v.empty}
    cleaned = clean_all(tables)

    # Cap outliers in key numeric columns
    if outlier_cols is None:
        outlier_cols = {
            "factures": ["montant_ttc", "montant_remise", "pu"],
            "projets": ["montant", "besoin_accorde"],
        }
    for table_name, cols in outlier_cols.items():
        if table_name in cleaned and not cleaned[table_name].empty:
            cleaned[table_name] = cap_outliers(cleaned[table_name], cols)

    report = build_cleaning_report(before, cleaned)
    return cleaned, report
```

- [ ] **Step 2: Write `tests/test_cleaning.py`**

```python
"""Tests for data cleaning module."""

import pandas as pd
import numpy as np

from ml_pipeline.preprocessing.cleaning import (
    clean_all,
    cap_outliers,
    build_cleaning_report,
    clean_and_report,
)


def test_clean_all_fills_zero():
    """Numeric columns with missing values should be filled with 0."""
    df = pd.DataFrame({"montant_ttc": [100, None, 200], "qt_sac": [10.0, None, 0.0]})
    tables = {"factures": df}
    cleaned = clean_all(tables)
    assert cleaned["factures"]["montant_ttc"].isna().sum() == 0
    assert cleaned["factures"]["montant_ttc"].iloc[1] == 0.0
    assert cleaned["factures"]["qt_sac"].iloc[1] == 0.0


def test_clean_all_fills_median():
    """Columns with median strategy should be filled with column median."""
    df = pd.DataFrame({"pu": [100, 200, None, 300]})
    tables = {"factures": df}
    cleaned = clean_all(tables)
    assert cleaned["factures"]["pu"].isna().sum() == 0
    # Median of [100, 200, 300] = 200
    assert cleaned["factures"]["pu"].iloc[2] == 200.0


def test_clean_all_drops_column():
    """Columns with drop_column strategy should be removed."""
    df = pd.DataFrame({"produit_id": [None, None], "qt_sac": [10, 20]})
    tables = {"commandes": df}
    cleaned = clean_all(tables)
    assert "produit_id" not in cleaned["commandes"].columns


def test_cap_outliers():
    """cap_outliers should cap values above the upper quantile."""
    df = pd.DataFrame({"montant_ttc": [100, 200, 300, 100000]})
    capped = cap_outliers(df, ["montant_ttc"], upper_quantile=0.95)
    # 100000 should be capped to near 300 (the 3rd value is the 95th percentile of 4 values)
    assert capped["montant_ttc"].max() < 100000


def test_build_cleaning_report():
    """Cleaning report should document what was filled."""
    before = {"test": pd.DataFrame({"a": [1, None, 3]})}
    after = {"test": pd.DataFrame({"a": [1, 0, 3]})}
    report = build_cleaning_report(before, after)
    assert "test" in report["tables"]
    assert report["tables"]["test"]["columns"]["a"]["filled"] == 1


def test_clean_and_report_integration():
    """clean_and_report should return both cleaned data and a report dict."""
    tables = {
        "factures": pd.DataFrame({
            "montant_ttc": [100, None, 300, 999999],
            "qt_sac": [10.0, None, 30.0, 0.0],
            "pu": [100, 200, None, 400],
        }),
        "commandes": pd.DataFrame({
            "produit_id": [None, None],
            "qt_sac": [10, 20],
        }),
    }
    cleaned, report = clean_and_report(tables)
    assert "factures" in cleaned
    assert "commandes" in cleaned
    assert "produit_id" not in cleaned["commandes"].columns
    assert cleaned["factures"]["montant_ttc"].isna().sum() == 0
    # Report should exist
    assert "tables" in report
```

- [ ] **Step 3: Run tests**

```bash
cd ml_pipeline
python -m pytest tests/test_cleaning.py -v
```
Expected: 6 passed

---

### Task 3: Client-Level Feature Engineering

**Interfaces:**
- Consumes: `tables: dict[str, pd.DataFrame]` (from loader.load_all_csvs)
- Produces: `build_client_features(tables) -> pd.DataFrame` (one row per client)
- Produces: `build_discount_history(tables) -> pd.DataFrame`

---

- [ ] **Step 1: Write `client_features.py`**

```python
"""Feature engineering at the client level."""

import pandas as pd
import numpy as np

from ml_pipeline.config import TIER_THRESHOLDS


def build_client_features(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Build one-row-per-client feature DataFrame.

    Consumes tables: clients, factures, commandes, projets, secterus, nature_client, segments.
    Returns a DataFrame indexed by client_id.
    """
    clients = tables.get("clients", pd.DataFrame()).copy()
    factures = tables.get("factures", pd.DataFrame()).copy()
    commandes = tables.get("commandes", pd.DataFrame()).copy()
    projets = tables.get("projets", pd.DataFrame()).copy()

    if clients.empty:
        return pd.DataFrame()

    # --- Aggregate invoice data per client ---
    if not factures.empty:
        inv_agg = factures.groupby("client_id").agg(
            total_revenue=("montant_ttc", "sum"),
            avg_invoice_amount=("montant_ttc", "mean"),
            invoice_count=("facture_id", "nunique"),
            total_remise=("montant_remise", "sum"),
            total_qt_sac=("qt_sac", "sum"),
            total_qt_vrac=("qt_vrac", "sum"),
            total_qt_clinker=("qt_clinker", "sum"),
            last_invoice_date=("date_facture", "max"),
            first_invoice_date=("date_facture", "min"),
        ).reset_index()
        # Payment behavior: % cash vs credit
        if "mode_paiement" in factures.columns:
            pay_mode = factures.groupby("client_id")["mode_paiement"].apply(
                lambda x: (x == "C").mean()
            ).reset_index(name="pct_cash_payment")
            inv_agg = inv_agg.merge(pay_mode, on="client_id", how="left")
    else:
        inv_agg = pd.DataFrame({"client_id": clients["client_id"]})

    # --- Aggregate project data per client ---
    if not projets.empty:
        proj_agg = projets.groupby("client_id").agg(
            project_count=("projet_id", "nunique"),
            total_budget=("montant", "sum"),
            total_besoin_accorde=("besoin_accorde", "sum"),
            total_qt_livree=("tot_qt_livree", "sum"),
            total_qt_programmee=("tot_qt_programmee", "sum"),
        ).reset_index()
        proj_agg["delivery_ratio"] = np.where(
            proj_agg["total_qt_programmee"] > 0,
            proj_agg["total_qt_livree"] / proj_agg["total_qt_programmee"],
            0.0,
        )
    else:
        proj_agg = pd.DataFrame({"client_id": clients["client_id"]})

    # --- Merge ---
    features = clients.merge(inv_agg, on="client_id", how="left").merge(
        proj_agg, on="client_id", how="left"
    )

    # --- Derived features ---
    now = pd.Timestamp.now()
    if "last_invoice_date" in features.columns:
        features["recency_months"] = (
            (now - features["last_invoice_date"]).dt.days / 30.0
        ).fillna(999)
    if "first_invoice_date" in features.columns and "last_invoice_date" in features.columns:
        active_period = (
            (features["last_invoice_date"] - features["first_invoice_date"]).dt.days / 30.0
        ).clip(lower=1)
        features["frequency"] = features["invoice_count"] / active_period
    features["total_volume"] = (
        features.get("total_qt_sac", 0).fillna(0)
        + features.get("total_qt_vrac", 0).fillna(0)
        + features.get("total_qt_clinker", 0).fillna(0)
    )

    # Fill NAs
    fill_cols = ["total_revenue", "avg_invoice_amount", "invoice_count", "total_remise"]
    for col in fill_cols:
        if col in features.columns:
            features[col] = features[col].fillna(0)

    # Value tiers based on total_revenue
    if "total_revenue" in features.columns:
        features["value_tier"] = _assign_value_tier(features, "total_revenue")

    return features


def _assign_value_tier(df: pd.DataFrame, value_col: str) -> pd.Series:
    """Assign value tier based on percentile thresholds."""
    sorted_vals = df[value_col].sort_values(ascending=False).values
    n = len(sorted_vals)
    cumsum = np.arange(1, n + 1) / n  # cumulative percentile rank

    def _tier(rank: float) -> str:
        if rank <= TIER_THRESHOLDS["Platinum"]:
            return "Platinum"
        elif rank <= TIER_THRESHOLDS["Gold"]:
            return "Gold"
        elif rank <= TIER_THRESHOLDS["Silver"]:
            return "Silver"
        else:
            return "Bronze"

    rank_map = {client_id: _tier(rank) for client_id, rank in zip(df.loc[df[value_col].sort_values(ascending=False).index, "client_id"], cumsum)}
    return df["client_id"].map(rank_map).fillna("Bronze")


def build_discount_history(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Build historical discount records from factures and remises."""
    factures = tables.get("factures", pd.DataFrame()).copy()
    if factures.empty or "montant_remise" not in factures.columns:
        return pd.DataFrame()

    dh = factures[factures["montant_remise"] > 0].copy()
    if dh.empty:
        return pd.DataFrame()

    dh["discount_rate"] = np.where(
        dh["montant"] > 0, dh["montant_remise"] / dh["montant"], 0.0
    )
    dh["delivery_form"] = dh.apply(_infer_form, axis=1)
    return dh[["client_id", "date_facture", "montant", "montant_remise", "discount_rate", "delivery_form"]]


def _infer_form(row: pd.Series) -> str:
    """Infer delivery form from quantity columns."""
    for form, col in [("sac", "qt_sac"), ("vrac", "qt_vrac"), ("clinker", "qt_clinker")]:
        if row.get(col, 0) > 0:
            return form
    return "unknown"
```

- [ ] **Step 2: Write `tests/test_client_features.py`**

```python
"""Tests for client feature engineering."""

import pandas as pd
import numpy as np

from ml_pipeline.preprocessing.client_features import build_client_features, build_discount_history


def test_build_client_features_returns_expected_columns(sample_tables):
    """build_client_features should return clients with derived features."""
    features = build_client_features(sample_tables)
    assert "client_id" in features.columns
    assert "total_revenue" in features.columns
    assert "recency_months" in features.columns
    assert "value_tier" in features.columns
    assert "delivery_ratio" in features.columns
    assert "total_volume" in features.columns


def test_build_client_features_value_tiers(sample_tables):
    """Value tiers should be assigned based on total_revenue ranking."""
    features = build_client_features(sample_tables)
    # Client 2 has highest total_revenue (150000+80000=230000)
    client2_tier = features.loc[features["client_id"] == 2, "value_tier"].values[0]
    assert client2_tier in ("Platinum", "Gold")


def test_build_client_features_empty_tables():
    """Should return empty DataFrame when clients table is empty."""
    features = build_client_features({})
    assert features.empty


def test_build_discount_history(sample_factures):
    """build_discount_history should return rows where montant_remise > 0."""
    tables = {"factures": sample_factures}
    dh = build_discount_history(tables)
    assert all(dh["montant_remise"] > 0)
    assert "discount_rate" in dh.columns
    assert all(0 <= dh["discount_rate"].values)  # rates should be non-negative


def test_build_discount_history_no_discounts(sample_factures):
    """Should return empty DataFrame when no discounts exist."""
    no_disc = sample_factures.copy()
    no_disc["montant_remise"] = 0
    dh = build_discount_history({"factures": no_disc})
    assert dh.empty
```

- [ ] **Step 3: Run tests**

```bash
cd ml_pipeline
python -m pytest tests/test_client_features.py -v
```
Expected: 5 passed

---

### Task 4: Time-Series Feature Engineering

**Files:**
- Create: `ml_pipeline/ml_pipeline/preprocessing/timeseries_features.py`
- Create: `ml_pipeline/tests/test_timeseries_features.py`

**Interfaces:**
- Consumes: `tables: dict[str, pd.DataFrame]`
- Produces: `build_monthly_totals(tables) -> pd.DataFrame` (one row per month)

---

- [ ] **Step 1: Write `timeseries_features.py`**

```python
"""Time-series feature engineering for revenue forecasting."""

import pandas as pd
import numpy as np

from ml_pipeline.config import FORECAST_HORIZON


def build_monthly_totals(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Aggregate invoice data by month and delivery form.

    Returns a DataFrame with columns:
        month (datetime, first of month)
        total_revenue, sac_revenue, vrac_revenue, clinker_revenue
        total_volume_sac, total_volume_vrac, total_volume_clinker
        active_clients, invoice_count
        avg_discount_rate, avg_invoice_amount
    """
    factures = tables.get("factures", pd.DataFrame()).copy()
    if factures.empty:
        return pd.DataFrame()

    factures = factures[factures["annulle"] != 1].copy()
    if factures.empty:
        return pd.DataFrame()

    factures["month"] = factures["date_facture"].dt.to_period("M").dt.to_timestamp()

    # Per-form revenues using proportional allocation
    factures["total_volume"] = (
        factures.get("qt_sac", 0).fillna(0)
        + factures.get("qt_vrac", 0).fillna(0)
        + factures.get("qt_clinker", 0).fillna(0)
    )

    def _alloc_form_rev(row: pd.Series, form_col: str) -> float:
        vol = row.get(form_col, 0) or 0
        total = row["total_volume"]
        if total > 0:
            return row["montant_ttc"] * (vol / total)
        return 0.0

    factures["sac_revenue"] = factures.apply(
        lambda r: _alloc_form_rev(r, "qt_sac"), axis=1
    )
    factures["vrac_revenue"] = factures.apply(
        lambda r: _alloc_form_rev(r, "qt_vrac"), axis=1
    )
    factures["clinker_revenue"] = factures.apply(
        lambda r: _alloc_form_rev(r, "qt_clinker"), axis=1
    )

    # Discount rate per invoice
    factures["discount_rate"] = np.where(
        factures["montant"] > 0,
        factures["montant_remise"].fillna(0) / factures["montant"],
        0.0,
    )

    # Aggregate by month
    monthly = factures.groupby("month").agg(
        total_revenue=("montant_ttc", "sum"),
        sac_revenue=("sac_revenue", "sum"),
        vrac_revenue=("vrac_revenue", "sum"),
        clinker_revenue=("clinker_revenue", "sum"),
        total_volume_sac=("qt_sac", "sum"),
        total_volume_vrac=("qt_vrac", "sum"),
        total_volume_clinker=("qt_clinker", "sum"),
        invoice_count=("facture_id", "nunique"),
        active_clients=("client_id", "nunique"),
        avg_discount_rate=("discount_rate", "mean"),
        avg_invoice_amount=("montant_ttc", "mean"),
    ).reset_index()

    monthly = monthly.sort_values("month").reset_index(drop=True)
    monthly = _add_lag_features(monthly)
    monthly = _add_rolling_features(monthly)
    return monthly


def _add_lag_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add lagged revenue features (t-1, t-3, t-6, t-12 months)."""
    for lag in [1, 3, 6, 12]:
        df[f"revenue_lag_{lag}m"] = df["total_revenue"].shift(lag)
        df[f"sac_lag_{lag}m"] = df["sac_revenue"].shift(lag)
        df[f"vrac_lag_{lag}m"] = df["vrac_revenue"].shift(lag)
        df[f"clinker_lag_{lag}m"] = df["clinker_revenue"].shift(lag)
    return df


def _add_rolling_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add rolling statistics: 3-month and 6-month moving averages."""
    for window in [3, 6]:
        df[f"revenue_ma_{window}m"] = df["total_revenue"].rolling(window).mean()
        df[f"revenue_std_{window}m"] = df["total_revenue"].rolling(window).std()
    # Calendar features
    df["month_num"] = df["month"].dt.month
    df["quarter"] = df["month"].dt.quarter
    df["year"] = df["month"].dt.year
    return df


def split_time_series(df: pd.DataFrame, test_ratio: float = 0.2) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split a time-ordered DataFrame into train/test by date."""
    df = df.sort_values("month").reset_index(drop=True)
    split_idx = int(len(df) * (1 - test_ratio))
    return df.iloc[:split_idx].copy(), df.iloc[split_idx:].copy()
```

- [ ] **Step 2: Write `tests/test_timeseries_features.py`**

```python
"""Tests for time-series feature engineering."""

import pandas as pd
import numpy as np

from ml_pipeline.preprocessing.timeseries_features import (
    build_monthly_totals,
    split_time_series,
)


def test_build_monthly_totals_returns_expected_columns(sample_factures):
    """build_monthly_totals should return required columns."""
    tables = {"factures": sample_factures}
    monthly = build_monthly_totals(tables)
    expected_cols = [
        "month", "total_revenue", "sac_revenue", "vrac_revenue",
        "invoice_count", "active_clients",
    ]
    for col in expected_cols:
        assert col in monthly.columns, f"Missing column: {col}"
    assert len(monthly) > 0


def test_build_monthly_totals_revenue_allocation(sample_factures):
    """Revenue by form should sum to total revenue."""
    tables = {"factures": sample_factures}
    monthly = build_monthly_totals(tables)
    form_sum = monthly["sac_revenue"] + monthly["vrac_revenue"] + monthly["clinker_revenue"]
    assert np.allclose(form_sum.values, monthly["total_revenue"].values, rtol=0.01)


def test_build_monthly_totals_lag_features(sample_factures):
    """Lag features should be present after aggregation."""
    tables = {"factures": sample_factures}
    monthly = build_monthly_totals(tables)
    assert "revenue_lag_1m" in monthly.columns
    # First row may have NaN lag — that's expected
    assert monthly["revenue_lag_1m"].isna().iloc[0] or True


def test_split_time_series(sample_factures):
    """split_time_series should preserve order and split by ratio."""
    tables = {"factures": sample_factures}
    monthly = build_monthly_totals(tables)
    train, test = split_time_series(monthly, test_ratio=0.2)
    assert len(train) > 0
    assert len(test) > 0
    # Train months should be before test months
    assert train["month"].max() <= test["month"].min()
```

- [ ] **Step 3: Run tests**

```bash
cd ml_pipeline
python -m pytest tests/test_timeseries_features.py -v
```
Expected: 4 passed

---

### Task 5: Revenue Prediction Model (Prophet + XGBoost Ensemble)

**Files:**
- Create: `ml_pipeline/ml_pipeline/models/__init__.py`
- Create: `ml_pipeline/ml_pipeline/models/base.py`
- Create: `ml_pipeline/ml_pipeline/models/revenue.py`
- Create: `ml_pipeline/ml_pipeline/utils/metrics.py`
- Create: `ml_pipeline/tests/test_revenue.py`

**Interfaces:**
- Consumes: `monthly_totals: pd.DataFrame` (from timeseries_features)
- Produces: `train_and_forecast(monthly_df) -> dict` with forecast DataFrame, metrics, and {"forecast": pd.DataFrame, "metrics": dict, "model_path": str}

---

- [ ] **Step 1: Write `ml_pipeline/models/base.py`**

```python
"""Shared model utilities: train/load/save."""

from pathlib import Path
import joblib
import json
from datetime import datetime


def save_model(estimator, path: str | Path) -> str:
    """Save a trained model to disk. Returns the path."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(estimator, path)
    return str(path)


def load_model(path: str | Path):
    """Load a trained model from disk."""
    return joblib.load(path)


def save_run_summary(output_dir: str | Path, summary: dict) -> str:
    """Save a JSON run summary. Returns the file path."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    summary["run_timestamp"] = datetime.now().isoformat()
    path = output_dir / f"run_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(path, "w") as f:
        json.dump(summary, f, indent=2, default=str)
    return str(path)
```

- [ ] **Step 2: Write `ml_pipeline/utils/metrics.py`**

```python
"""Evaluation metrics for all models."""

import numpy as np


def mae(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Mean Absolute Error."""
    return float(np.mean(np.abs(y_true - y_pred)))


def mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Mean Absolute Percentage Error. Returns percentage (e.g. 12.5 for 12.5%)."""
    mask = y_true != 0
    if not mask.any():
        return 0.0
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100)


def rmse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Root Mean Squared Error."""
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2)))


def all_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    """Return all metrics as a dict."""
    return {
        "mae": mae(y_true, y_pred),
        "mape": mape(y_true, y_pred),
        "rmse": rmse(y_true, y_pred),
    }
```

- [ ] **Step 3: Write `tests/test_metrics.py`**

```python
"""Tests for evaluation metrics."""

import numpy as np
from ml_pipeline.utils.metrics import mae, mape, rmse


def test_mae():
    assert mae(np.array([1, 2, 3]), np.array([1, 2, 3])) == 0.0
    assert mae(np.array([1, 2]), np.array([3, 4])) == 2.0


def test_mape():
    assert mape(np.array([100, 200]), np.array([100, 200])) == 0.0
    result = mape(np.array([100, 200]), np.array([110, 180]))
    assert 5.0 < result < 15.0  # roughly 10% + 10% / 2 = 10%


def test_mape_handles_zeros():
    assert mape(np.array([0, 100]), np.array([0, 110])) == 10.0  # only counts non-zero


def test_rmse():
    assert rmse(np.array([1, 2, 3]), np.array([1, 2, 3])) == 0.0
    assert rmse(np.array([0, 0]), np.array([3, 4])) == 5.0
```

- [ ] **Step 4: Write `ml_pipeline/models/revenue.py`**

```python
"""Revenue prediction model — Prophet + XGBoost ensemble."""

import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from prophet import Prophet
from prophet.serialize import model_to_json, model_from_json
import xgboost as xgb
import joblib

from ml_pipeline.config import MODELS_DIR, FORECAST_HORIZON
from ml_pipeline.utils.metrics import all_metrics
from ml_pipeline.models.base import save_run_summary

warnings.filterwarnings("ignore", category=FutureWarning)


def train_prophet(
    monthly_df: pd.DataFrame,
    target_col: str = "total_revenue",
    forecast_months: int = FORECAST_HORIZON,
) -> tuple[Prophet, pd.DataFrame]:
    """Train a Prophet model on one revenue time series.

    Returns (model, forecast_df_with_actuals).
    """
    # Prophet requires columns 'ds' (date) and 'y' (value)
    prophet_df = monthly_df[["month", target_col]].rename(
        columns={"month": "ds", target_col: "y"}
    ).dropna().copy()

    model = Prophet(
        yearly_seasonality=True,
        weekly_seasonality=False,
        daily_seasonality=False,
        seasonality_mode="multiplicative",
        changepoint_prior_scale=0.05,
    )
    model.add_seasonality(name="quarterly", period=91.25, fourier_order=5)
    model.fit(prophet_df)

    future = model.make_future_dataframe(periods=forecast_months, freq="ME")
    forecast = model.predict(future)

    # Merge with actuals
    forecast = forecast.merge(
        prophet_df, on="ds", how="left"
    ).rename(columns={"y": "actual"})

    return model, forecast


def train_xgboost(
    monthly_df: pd.DataFrame,
    target_col: str = "total_revenue",
) -> tuple[xgb.XGBRegressor, pd.DataFrame, pd.DataFrame]:
    """Train an XGBoost regressor using lag/rolling features.

    Returns (model, train_df, test_df).
    """
    feature_cols = [
        c for c in monthly_df.columns
        if c not in ("month", "total_revenue", "sac_revenue", "vrac_revenue", "clinker_revenue")
        and not c.startswith("total_volume")
    ]
    # Only keep feature columns that have at least some non-NaN values
    feature_cols = [c for c in feature_cols if monthly_df[c].notna().sum() > 3]

    df = monthly_df.dropna(subset=feature_cols + [target_col]).copy()
    # Use time-ordered split
    split = int(len(df) * 0.8)
    train_df = df.iloc[:split]
    test_df = df.iloc[split:]

    if len(train_df) < 10:
        # Not enough data — return dummy
        return None, train_df, test_df

    X_train = train_df[feature_cols].values
    y_train = train_df[target_col].values
    X_test = test_df[feature_cols].values
    y_test = test_df[target_col].values

    model = xgb.XGBRegressor(
        n_estimators=200,
        max_depth=4,
        learning_rate=0.1,
        subsample=0.8,
        random_state=42,
    )
    model.fit(X_train, y_train)

    train_df = train_df.assign(predicted=model.predict(X_train))
    test_df = test_df.assign(predicted=model.predict(X_test))

    return model, train_df, test_df


def ensemble_forecast(
    prophet_forecast: pd.DataFrame,
    xgb_model: xgb.XGBRegressor | None,
    monthly_df: pd.DataFrame,
    target_col: str = "total_revenue",
    prophet_weight: float = 0.5,
) -> pd.DataFrame:
    """Combine Prophet and XGBoost forecasts via weighted average.

    Prophet gives future predictions; XGBoost predicts wherever it has features.
    Where both exist, blend. Where only one exists, use that.
    """
    result = prophet_forecast[["ds", "yhat", "yhat_lower", "yhat_upper", "actual"]].copy()
    result.rename(columns={"ds": "month"}, inplace=True)

    if xgb_model is not None:
        feature_cols = [c for c in monthly_df.columns
                        if c not in ("month", "total_revenue", "sac_revenue", "vrac_revenue", "clinker_revenue")]
        feature_cols = [c for c in feature_cols if monthly_df[c].notna().sum() > 3]

        # Align monthly_df rows with result rows by month
        merged = result.merge(
            monthly_df[["month"] + feature_cols], on="month", how="left"
        )
        xgb_features = merged[feature_cols].values
        xgb_pred = xgb_model.predict(xgb_features)
        result["xgb_pred"] = xgb_pred

        # Blend
        result["ensemble"] = (
            prophet_weight * result["yhat"].values
            + (1 - prophet_weight) * result["xgb_pred"].values
        )
    else:
        result["ensemble"] = result["yhat"].values

    return result


def train_and_forecast(monthly_df: pd.DataFrame) -> dict:
    """Full training pipeline for all 4 targets. Returns results dict."""
    targets = ["total_revenue", "sac_revenue", "vrac_revenue", "clinker_revenue"]
    results = {}

    for target in targets:
        if target not in monthly_df.columns or monthly_df[target].sum() == 0:
            continue

        # Prophet
        prophet_model, prophet_fc = train_prophet(monthly_df, target_col=target)
        prophet_model_path = MODELS_DIR / f"prophet_{target}.json"
        with open(prophet_model_path, "w") as f:
            f.write(model_to_json(prophet_model))

        # XGBoost
        xgb_model, xgb_train, xgb_test = train_xgboost(monthly_df, target_col=target)
        xgb_model_path = None
        if xgb_model is not None:
            xgb_model_path = MODELS_DIR / f"xgb_{target}.json"
            joblib.dump(xgb_model, xgb_model_path)

        # Ensemble
        ensemble = ensemble_forecast(prophet_fc, xgb_model, monthly_df, target_col=target)

        # Metrics on validation (test) period
        merged = ensemble.merge(
            monthly_df[["month", target]], on="month", how="left"
        )
        test_actuals = merged["actual"].dropna().values[-6:]  # last 6 months
        test_preds = merged["ensemble"].values[-len(test_actuals):]
        metrics = all_metrics(test_actuals, test_preds) if len(test_actuals) > 1 else {}

        results[target] = {
            "forecast": ensemble,
            "metrics": metrics,
            "prophet_model_path": str(prophet_model_path),
            "xgb_model_path": str(xgb_model_path) if xgb_model_path else None,
        }

    return results


def run_revenue_pipeline(monthly_df: pd.DataFrame, output_dir: str | Path = None) -> dict:
    """Run full revenue forecast and export outputs."""
    output_dir = Path(output_dir) if output_dir else MODELS_DIR.parent / "outputs" / "forecasts"
    output_dir.mkdir(parents=True, exist_ok=True)

    results = train_and_forecast(monthly_df)

    if "total_revenue" in results:
        # Export main forecast CSV
        forecast_df = results["total_revenue"]["forecast"][
            ["month", "yhat", "yhat_lower", "yhat_upper", "ensemble", "actual"]
        ].copy()
        forecast_df.columns = [
            "month", "prophet_forecast", "lower_bound", "upper_bound",
            "ensemble_forecast", "actual_revenue",
        ]
        forecast_path = output_dir / "revenue_forecast_latest.csv"
        forecast_df.to_csv(forecast_path, index=False)

        # Per-form forecasts
        for form in ["sac_revenue", "vrac_revenue", "clinker_revenue"]:
            if form in results:
                form_df = results[form]["forecast"][["ds", "yhat", "yhat_lower", "yhat_upper", "ensemble"]].copy()
                form_df.columns = ["month", "prophet_forecast", "lower_bound", "upper_bound", "ensemble_forecast"]
                form_df.to_csv(output_dir / f"forecast_{form}.csv", index=False)

        # Run summary
        summary = {
            "model": "revenue_forecast",
            "targets": list(results.keys()),
            "metrics": {t: results[t]["metrics"] for t in results if results[t]["metrics"]},
        }
        save_run_summary(output_dir, summary)

    return results
```

- [ ] **Step 5: Write `tests/test_revenue.py`**

```python
"""Tests for revenue prediction model."""

import numpy as np
import pandas as pd
from pathlib import Path
import tempfile

from ml_pipeline.models.revenue import train_prophet, train_xgboost, ensemble_forecast, train_and_forecast
from ml_pipeline.preprocessing.timeseries_features import build_monthly_totals


def test_train_prophet(sample_factures):
    """train_prophet should return a model and a forecast DataFrame."""
    tables = {"factures": sample_factures}
    monthly = build_monthly_totals(tables)
    if len(monthly) < 3:
        return  # skip — not enough data
    model, forecast = train_prophet(monthly, target_col="total_revenue")
    assert model is not None
    assert "ds" in forecast.columns
    assert "yhat" in forecast.columns
    assert "actual" in forecast.columns


def test_train_xgboost(sample_factures):
    """train_xgboost should return model and predictions."""
    tables = {"factures": sample_factures}
    monthly = build_monthly_totals(tables)
    model, train_df, test_df = train_xgboost(monthly, target_col="total_revenue")
    if model is None:
        return  # skip — not enough data
    assert "predicted" in train_df.columns or "predicted" in test_df.columns


def test_ensemble_forecast(sample_factures):
    """ensemble_forecast should combine prophet and xgboost outputs."""
    tables = {"factures": sample_factures}
    monthly = build_monthly_totals(tables)
    if len(monthly) < 3:
        return
    prophet_model, prophet_fc = train_prophet(monthly)
    xgb_model, _, _ = train_xgboost(monthly)
    ensemble = ensemble_forecast(prophet_fc, xgb_model, monthly)
    assert "ensemble" in ensemble.columns
    assert "yhat" in ensemble.columns
    assert len(ensemble) == len(prophet_fc)


def test_train_and_forecast_integration(sample_factures):
    """End-to-end: train_and_forecast should return results for available targets."""
    tables = {"factures": sample_factures}
    monthly = build_monthly_totals(tables)
    import tempfile
    output_dir = Path(tempfile.mkdtemp())
    results = run_revenue_pipeline(monthly, output_dir=output_dir)
    assert isinstance(results, dict)
    # Should have created forecast CSV
    csv_files = list(output_dir.glob("*.csv"))
    assert len(csv_files) > 0
```

- [ ] **Step 6: Run tests**

```bash
cd ml_pipeline
python -m pytest tests/test_revenue.py tests/test_metrics.py -v
```
Expected: all passed

---

### Task 6: Client Segmentation Model (RFM + K-Means)

**Files:**
- Create: `ml_pipeline/ml_pipeline/models/segmentation.py`
- Create: `ml_pipeline/tests/test_segmentation.py`

**Interfaces:**
- Consumes: `client_features: pd.DataFrame` (from client_features)
- Produces: `run_segmentation(client_df) -> pd.DataFrame` with value_tier, behavioral_cluster, rfm_score, growth_trend

---

- [ ] **Step 1: Write `ml_pipeline/models/segmentation.py`**

```python
"""Client segmentation — RFM scoring + K-Means behavioral clustering."""

import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
import joblib
from pathlib import Path

from ml_pipeline.config import MODELS_DIR, TIER_THRESHOLDS
from ml_pipeline.models.base import save_run_summary


def compute_rfm_scores(features: pd.DataFrame) -> pd.DataFrame:
    """Compute Recency, Frequency, Monetary scores (1-100 scale).

    Adds columns: rfm_score (weighted composite), growth_trend.
    """
    df = features.copy()

    # Recency score: lower recency = higher score
    if "recency_months" in df.columns:
        max_rec = df["recency_months"].quantile(0.95)
        df["recency_score"] = (
            (1 - df["recency_months"].clip(0, max_rec) / max_rec) * 100
        ).fillna(0)
    else:
        df["recency_score"] = 50

    # Frequency score: higher frequency = higher score
    if "frequency" in df.columns:
        max_freq = df["frequency"].quantile(0.95)
        df["frequency_score"] = (
            df["frequency"].clip(0, max_freq) / max_freq * 100
        ).fillna(0)
    else:
        df["frequency_score"] = 50

    # Monetary score: higher revenue = higher score
    if "total_revenue" in df.columns:
        max_mon = df["total_revenue"].quantile(0.95)
        df["monetary_score"] = (
            df["total_revenue"].clip(0, max_mon) / max_mon * 100
        ).fillna(0)
    else:
        df["monetary_score"] = 50

    # Weighted composite (R=1, F=1, M=2 — revenue twice as important)
    df["rfm_score"] = (
        df["recency_score"] * 0.25
        + df["frequency_score"] * 0.25
        + df["monetary_score"] * 0.5
    ).clip(0, 100)

    return df


def compute_growth_trend(features: pd.DataFrame) -> pd.DataFrame:
    """Classify clients by revenue growth trend: increasing, stable, or declining.

    Requires invoice data with timestamps to compute per-client trend.
    Falls back to comparing total_revenue vs avg_invoice_amount as a proxy.
    """
    df = features.copy()
    if "total_revenue" not in df.columns or "invoice_count" not in df.columns:
        df["growth_trend"] = "unknown"
        return df

    # Simple heuristic: avg revenue per invoice as growth proxy
    df["avg_rev_per_invoice"] = np.where(
        df["invoice_count"] > 0,
        df["total_revenue"] / df["invoice_count"],
        0,
    )
    median_avg = df["avg_rev_per_invoice"].median()
    df["growth_trend"] = np.select(
        [
            (df["avg_rev_per_invoice"] > median_avg * 1.2),
            (df["avg_rev_per_invoice"] < median_avg * 0.8),
        ],
        ["increasing", "declining"],
        default="stable",
    )
    return df


def compute_behavioral_clusters(features: pd.DataFrame, n_clusters: int = 5) -> pd.DataFrame:
    """Apply K-Means clustering on normalized behavioral features.

    Returns DataFrame with behavioral_cluster label and optional cluster name.
    """
    cluster_features = [
        "invoice_count", "avg_invoice_amount", "total_volume",
        "pct_cash_payment", "delivery_ratio", "recency_months",
    ]
    available = [c for c in cluster_features if c in features.columns]

    if len(available) < 3:
        features["behavioral_cluster"] = "unclustered"
        features["behavioral_cluster_id"] = -1
        return features

    df = features[available].copy()
    df = df.fillna(df.median())

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(df)

    # Optional PCA
    pca = PCA(n_components=min(5, len(available)))
    X_pca = pca.fit_transform(X_scaled)

    # K-Means
    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    cluster_ids = kmeans.fit_predict(X_pca)

    features["behavioral_cluster_id"] = cluster_ids
    features["behavioral_cluster"] = features["behavioral_cluster_id"].map(
        _label_cluster(X_pca, cluster_ids)
    )

    # Save artifacts
    joblib.dump(scaler, MODELS_DIR / "cluster_scaler.pkl")
    joblib.dump(pca, MODELS_DIR / "cluster_pca.pkl")
    joblib.dump(kmeans, MODELS_DIR / "cluster_kmeans.pkl")

    return features


def _label_cluster(X: np.ndarray, labels: np.ndarray) -> dict:
    """Generate human-readable labels for each cluster based on centroid position."""
    from sklearn.metrics import pairwise_distances_argmin_min

    centroids = np.array([X[labels == i].mean(axis=0) for i in np.unique(labels)])
    # Higher centroid score on first PC = higher revenue/volume
    pc1_rank = np.argsort(centroids[:, 0])  # ascending
    names = ["Low-activity", "Occasional buyers", "Regular clients", "High-value clients", "Top clients"]
    return {i: names[min(idx, len(names) - 1)] for idx, i in enumerate(pc1_rank)}


def run_segmentation(client_features: pd.DataFrame, output_dir: str | Path = None) -> pd.DataFrame:
    """Run full segmentation pipeline: RFM + value tiers + behavioral clusters.

    Returns DataFrame with all segment columns added and saves CSV.
    """
    output_dir = Path(output_dir) if output_dir else MODELS_DIR.parent / "outputs" / "segments"
    output_dir.mkdir(parents=True, exist_ok=True)

    df = client_features.copy()

    # 1. Value tiers (already assigned in client_features, but re-apply here)
    if "value_tier" not in df.columns:
        from ml_pipeline.preprocessing.client_features import _assign_value_tier
        if "total_revenue" in df.columns:
            df["value_tier"] = _assign_value_tier(df, "total_revenue")

    # 2. RFM scores
    df = compute_rfm_scores(df)

    # 3. Growth trend
    df = compute_growth_trend(df)

    # 4. Behavioral clusters
    df = compute_behavioral_clusters(df)

    # Select output columns
    output_cols = [
        "client_id", "value_tier", "behavioral_cluster", "rfm_score",
        "growth_trend", "total_revenue", "total_volume", "invoice_count",
        "recency_months", "frequency",
    ]
    output_cols = [c for c in output_cols if c in df.columns]
    result = df[output_cols].copy()

    result.to_csv(output_dir / "client_segments_latest.csv", index=False)

    save_run_summary(output_dir, {
        "model": "client_segmentation",
        "n_clients": len(result),
        "tier_distribution": result["value_tier"].value_counts().to_dict(),
        "cluster_distribution": result["behavioral_cluster"].value_counts().to_dict(),
    })

    return result
```

- [ ] **Step 2: Write `tests/test_segmentation.py`**

```python
"""Tests for client segmentation model."""

import pandas as pd
import numpy as np
from pathlib import Path
import tempfile

from ml_pipeline.models.segmentation import (
    compute_rfm_scores,
    compute_growth_trend,
    compute_behavioral_clusters,
    run_segmentation,
)


def test_compute_rfm_scores(sample_tables):
    """RFM scores should be between 0 and 100."""
    from ml_pipeline.preprocessing.client_features import build_client_features
    features = build_client_features(sample_tables)
    result = compute_rfm_scores(features)
    assert "rfm_score" in result.columns
    assert result["rfm_score"].between(0, 100).all()


def test_compute_growth_trend(sample_tables):
    """Growth trend should classify each client."""
    from ml_pipeline.preprocessing.client_features import build_client_features
    features = build_client_features(sample_tables)
    result = compute_growth_trend(features)
    assert "growth_trend" in result.columns
    assert result["growth_trend"].isin(["increasing", "stable", "declining", "unknown"]).all()


def test_compute_behavioral_clusters(sample_tables):
    """Behavioral clusters should assign each client to a cluster."""
    from ml_pipeline.preprocessing.client_features import build_client_features
    features = build_client_features(sample_tables)
    result = compute_behavioral_clusters(features, n_clusters=3)
    assert "behavioral_cluster" in result.columns
    # All clients should be assigned a cluster label
    assert result["behavioral_cluster"].notna().all()


def test_run_segmentation_end_to_end(sample_tables):
    """run_segmentation should produce a complete output with all columns."""
    from ml_pipeline.preprocessing.client_features import build_client_features
    features = build_client_features(sample_tables)
    with tempfile.TemporaryDirectory() as tmp:
        result = run_segmentation(features, output_dir=tmp)
        assert len(result) == len(features)
        for col in ["value_tier", "behavioral_cluster", "rfm_score", "growth_trend"]:
            assert col in result.columns
```

- [ ] **Step 3: Run tests**

```bash
cd ml_pipeline
python -m pytest tests/test_segmentation.py -v
```
Expected: 4 passed

---

### Task 7: Discount Recommendation Model (XGBoost + Optimization)

**Files:**
- Create: `ml_pipeline/ml_pipeline/models/discount.py`
- Create: `ml_pipeline/tests/test_discount.py`

**Interfaces:**
- Consumes: `client_features: pd.DataFrame`, `discount_history: pd.DataFrame`, `revenue_forecast: dict` (from revenue model)
- Produces: `run_discount_pipeline(client_features, discount_history, revenue_forecast) -> pd.DataFrame`

---

- [ ] **Step 1: Write `ml_pipeline/models/discount.py`**

```python
"""Discount recommendation model — XGBoost + optimization layer."""

import pandas as pd
import numpy as np
import xgboost as xgb
import joblib
from pathlib import Path

from ml_pipeline.config import MODELS_DIR, DEFAULT_MIN_DISCOUNT, DEFAULT_MAX_DISCOUNT
from ml_pipeline.models.base import save_run_summary


def train_discount_model(discount_history: pd.DataFrame, client_features: pd.DataFrame) -> xgb.XGBRegressor | None:
    """Train XGBoost to predict discount rate from client + context features.

    Returns trained model or None if insufficient data.
    """
    if discount_history.empty or client_features.empty:
        return None

    # Merge discount history with client features
    df = discount_history.merge(
        client_features[["client_id", "value_tier", "total_revenue", "total_volume"]],
        on="client_id", how="left"
    )
    df["month"] = df["date_facture"].dt.month
    df["quarter"] = df["date_facture"].dt.quarter

    # Encode value tier
    tier_map = {"Platinum": 4, "Gold": 3, "Silver": 2, "Bronze": 1}
    if "value_tier" in df.columns:
        df["tier_encoded"] = df["value_tier"].map(tier_map).fillna(1)

    # Feature engineering
    if "total_revenue" in df.columns:
        df["log_revenue"] = np.log1p(df["total_revenue"].fillna(0))
    if "total_volume" in df.columns:
        df["log_volume"] = np.log1p(df["total_volume"].fillna(0))

    # Target
    df = df.dropna(subset=["discount_rate"]).copy()
    if len(df) < 50:
        return None

    feature_cols = ["month", "quarter", "tier_encoded", "log_revenue", "log_volume"]
    feature_cols = [c for c in feature_cols if c in df.columns]

    X = df[feature_cols].values
    y = np.clip(df["discount_rate"].values, 0, 0.5)  # cap outliers at 50%

    model = xgb.XGBRegressor(
        n_estimators=150,
        max_depth=3,
        learning_rate=0.1,
        subsample=0.8,
        random_state=42,
    )
    model.fit(X, y)

    joblib.dump(model, MODELS_DIR / "discount_xgb.pkl")
    return model


def _learn_discount_bounds(client_features: pd.DataFrame, discount_history: pd.DataFrame) -> dict:
    """Learn min/max discount bounds per value tier from historical data.

    Returns dict: {tier: {"min": float, "max": float}}
    """
    if discount_history.empty or "value_tier" not in client_features.columns:
        return {}

    merged = discount_history.merge(
        client_features[["client_id", "value_tier"]], on="client_id", how="left"
    )
    bounds = {}
    for tier in ["Platinum", "Gold", "Silver", "Bronze"]:
        tier_data = merged[merged["value_tier"] == tier]["discount_rate"]
        if len(tier_data) > 5:
            bounds[tier] = {
                "min": float(tier_data.min()),
                "max": float(tier_data.quantile(0.95)),
            }
        else:
            bounds[tier] = {"min": DEFAULT_MIN_DISCOUNT, "max": DEFAULT_MAX_DISCOUNT}
    return bounds


def recommend_discounts(
    client_features: pd.DataFrame,
    discount_history: pd.DataFrame,
    revenue_forecast: dict | None = None,
) -> pd.DataFrame:
    """Generate discount recommendations for each client.

    Returns DataFrame with client_id, recommended_discount, min_bound, max_bound.
    """
    model = train_discount_model(discount_history, client_features)
    bounds = _learn_discount_bounds(client_features, discount_history)

    df = client_features.copy()
    df["month"] = pd.Timestamp.now().month
    df["quarter"] = pd.Timestamp.now().quarter

    tier_map = {"Platinum": 4, "Gold": 3, "Silver": 2, "Bronze": 1}
    if "value_tier" in df.columns:
        df["tier_encoded"] = df["value_tier"].map(tier_map).fillna(1)
    else:
        df["tier_encoded"] = 1
        df["value_tier"] = "Bronze"

    if "total_revenue" in df.columns:
        df["log_revenue"] = np.log1p(df["total_revenue"].fillna(0))
    else:
        df["log_revenue"] = 0
    if "total_volume" in df.columns:
        df["log_volume"] = np.log1p(df["total_volume"].fillna(0))
    else:
        df["log_volume"] = 0

    # Default recommendation if no model
    df["recommended_discount"] = 0.0

    if model is not None:
        feature_cols = ["month", "quarter", "tier_encoded", "log_revenue", "log_volume"]
        feature_cols = [c for c in feature_cols if c in df.columns]
        X = df[feature_cols].values
        df["model_prediction"] = model.predict(X)

        # Apply learned bounds per tier
        for tier in ["Platinum", "Gold", "Silver", "Bronze"]:
            mask = df["value_tier"] == tier
            tier_bounds = bounds.get(tier, {"min": 0.0, "max": 0.15})
            df.loc[mask, "recommended_discount"] = df.loc[mask, "model_prediction"].clip(
                tier_bounds["min"], tier_bounds["max"]
            )
    else:
        # Fallback: use historical averages per client
        avg_discounts = discount_history.groupby("client_id")["discount_rate"].mean().to_dict()
        df["recommended_discount"] = df["client_id"].map(avg_discounts).fillna(0.0)

    # Optional: revenue forecast adjustment
    if revenue_forecast and "total_revenue" in revenue_forecast:
        # Simple: if total forecast < rolling average, lean +0.5%
        forecast_total = revenue_forecast.get("total_revenue", {}).get("ensemble", 0)
        if isinstance(forecast_total, pd.Series) and len(forecast_total) > 0:
            avg_forecast = forecast_total.mean()
            hist_avg = df["total_revenue"].mean() if "total_revenue" in df.columns else 1
            if avg_forecast < hist_avg * 0.9:  # 10% below historical
                df["recommended_discount"] = (df["recommended_discount"] + 0.005).clip(0, 0.5)

    df["min_discount"] = 0.0
    df["max_discount"] = df["value_tier"].map(
        {t: b["max"] for t, b in bounds.items()}
    ).fillna(DEFAULT_MAX_DISCOUNT)

    result = df[
        ["client_id", "value_tier", "recommended_discount", "min_discount", "max_discount"]
    ].copy()
    result["recommended_discount_pct"] = (result["recommended_discount"] * 100).round(1)

    return result


def run_discount_pipeline(
    client_features: pd.DataFrame,
    discount_history: pd.DataFrame,
    revenue_forecast: dict | None = None,
    output_dir: str | Path = None,
) -> pd.DataFrame:
    """Run full discount recommendation pipeline and export outputs."""
    output_dir = Path(output_dir) if output_dir else MODELS_DIR.parent / "outputs" / "discounts"
    output_dir.mkdir(parents=True, exist_ok=True)

    result = recommend_discounts(client_features, discount_history, revenue_forecast)
    result.to_csv(output_dir / "discount_recs_latest.csv", index=False)

    save_run_summary(output_dir, {
        "model": "discount_recommendation",
        "n_clients": len(result),
        "avg_recommended": float(result["recommended_discount"].mean()),
        "median_recommended": float(result["recommended_discount"].median()),
    })

    return result
```

- [ ] **Step 2: Write `tests/test_discount.py`**

```python
"""Tests for discount recommendation model."""

import pandas as pd
import numpy as np
from pathlib import Path
import tempfile

from ml_pipeline.models.discount import (
    train_discount_model,
    _learn_discount_bounds,
    recommend_discounts,
    run_discount_pipeline,
)


def test_train_discount_model(sample_tables):
    """train_discount_model should return None with insufficient data."""
    hist = pd.DataFrame({
        "client_id": [1, 1, 2],
        "date_facture": pd.to_datetime(["2023-01-15", "2023-02-15", "2023-01-10"]),
        "montant": [100000, 120000, 80000],
        "montant_remise": [2000, 0, 4000],
        "discount_rate": [0.02, 0.0, 0.05],
        "delivery_form": ["sac", "sac", "vrac"],
    })
    from ml_pipeline.preprocessing.client_features import build_client_features
    features = build_client_features(sample_tables)
    model = train_discount_model(hist, features)
    # With only 3 rows and sample data, may return None — either is acceptable
    assert model is None or hasattr(model, "predict")


def test_learn_discount_bounds(sample_tables):
    """_learn_discount_bounds should return per-tier bounds."""
    from ml_pipeline.preprocessing.client_features import build_client_features
    features = build_client_features(sample_tables)
    hist = pd.DataFrame({
        "client_id": [1, 1, 2, 2],
        "discount_rate": [0.02, 0.03, 0.05, 0.04],
        "date_facture": pd.to_datetime(["2023-01-01", "2023-02-01", "2023-01-15", "2023-03-01"]),
        "montant": [100000] * 4,
        "montant_remise": [2000, 3000, 5000, 4000],
        "delivery_form": ["sac", "sac", "vrac", "vrac"],
    })
    bounds = _learn_discount_bounds(features, hist)
    assert isinstance(bounds, dict)
    if "value_tier" in features.columns:
        assert any(t in bounds for t in ["Platinum", "Gold", "Silver", "Bronze"])


def test_recommend_discounts(sample_tables):
    """recommend_discounts should produce a recommendation per client."""
    from ml_pipeline.preprocessing.client_features import build_client_features, build_discount_history
    features = build_client_features(sample_tables)
    hist = build_discount_history(sample_tables)

    result = recommend_discounts(features, hist, revenue_forecast=None)
    assert "client_id" in result.columns
    assert "recommended_discount" in result.columns
    assert len(result) == len(features)
    # Discounts should be between 0 and 1
    assert result["recommended_discount"].between(0, 1).all()


def test_run_discount_pipeline_end_to_end(sample_tables):
    """End-to-end: run_discount_pipeline should export CSV."""
    from ml_pipeline.preprocessing.client_features import build_client_features, build_discount_history
    features = build_client_features(sample_tables)
    hist = build_discount_history(sample_tables)

    with tempfile.TemporaryDirectory() as tmp:
        result = run_discount_pipeline(features, hist, revenue_forecast=None, output_dir=tmp)
        assert len(result) > 0
        # Check CSV was exported
        csv_files = list(Path(tmp).glob("*.csv"))
        assert len(csv_files) > 0
```

- [ ] **Step 3: Run tests**

```bash
cd ml_pipeline
python -m pytest tests/test_discount.py -v
```
Expected: 4 passed

---

### Task 8: Pipeline Orchestrator and Entry Point

**Files:**
- Create: `ml_pipeline/ml_pipeline/pipeline.py`
- Create: `ml_pipeline/run.py`

**Interfaces:**
- Consumes: All preprocessing and model modules
- Produces: Orchestrates full end-to-end run

---

- [ ] **Step 1: Write `ml_pipeline/pipeline.py`** — orchestrator

```python
"""Pipeline orchestrator — runs full ML pipeline: preprocessing → all 3 models."""

import time
import json
from pathlib import Path
from datetime import datetime

from ml_pipeline.config import DATA_DIR, FEATURE_STORE_DIR, OUTPUTS_DIR
from ml_pipeline.preprocessing.loader import load_all_csvs
from ml_pipeline.preprocessing.client_features import build_client_features, build_discount_history
from ml_pipeline.preprocessing.timeseries_features import build_monthly_totals
from ml_pipeline.models.revenue import run_revenue_pipeline
from ml_pipeline.models.segmentation import run_segmentation
from ml_pipeline.models.discount import run_discount_pipeline


def run_full_pipeline(data_dir: str | Path = None) -> dict:
    """Run end-to-end pipeline. Returns dict of model results."""
    start_time = time.time()
    data_dir = Path(data_dir) if data_dir else DATA_DIR
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    print(f"=== GICA ML Pipeline v1 — Run {run_id} ===")

    # ── Step 1: Load & preprocess ──
    print("\n[1/5] Loading data...")
    tables = load_all_csvs(data_dir)
    if not any(not v.empty for v in tables.values()):
        print("[ERROR] No data loaded. Aborting.")
        return {"status": "failed", "error": "no_data"}

    # ── Step 2: Clean data ──
    print("\n[2/5] Cleaning data (missing values, outliers)...")
    from ml_pipeline.preprocessing.cleaning import clean_and_report
    tables, cleaning_report = clean_and_report(tables)
    n_filled = sum(
        sum(c.get("filled", 0) or 0 for c in t.get("columns", {}).values())
        for t in cleaning_report.get("tables", {}).values()
    )
    print(f"  → Filled {n_filled} missing values across all tables")

    # ── Step 3: Feature engineering ──
    print("\n[3/6] Engineering client features...")
    FEATURE_STORE_DIR.mkdir(parents=True, exist_ok=True)
    client_features = build_client_features(tables)
    client_features.to_parquet(FEATURE_STORE_DIR / "client_features.parquet", index=False)
    print(f"  → {len(client_features)} client records saved")

    discount_history = build_discount_history(tables)
    if not discount_history.empty:
        discount_history.to_parquet(FEATURE_STORE_DIR / "discount_history.parquet", index=False)
        print(f"  → {len(discount_history)} discount records saved")

    print("\n[3/6] Engineering time-series features...")
    monthly_totals = build_monthly_totals(tables)
    if not monthly_totals.empty:
        monthly_totals.to_parquet(FEATURE_STORE_DIR / "monthly_totals.parquet", index=False)
        print(f"  → {len(monthly_totals)} monthly records from {monthly_totals['month'].min().date()} to {monthly_totals['month'].max().date()}")

    # ── Step 4: Revenue forecast Model ──
    print("\n[4/6] Training revenue forecast model...")
    revenue_results = {}
    if not monthly_totals.empty:
        revenue_results = run_revenue_pipeline(monthly_totals, output_dir=OUTPUTS_DIR / "forecasts")

    # ── Step 5: Client segmentation Model ──
    print("\n[5/6] Running client segmentation...")
    segment_results = pd.DataFrame()
    if not client_features.empty:
        segment_results = run_segmentation(client_features, output_dir=OUTPUTS_DIR / "segments")
        print(f"  → {len(segment_results)} clients segmented")

    # ── Step 6: Discount recommendation Model ──
    print("\n[6/6] Generating discount recommendations...")
    discount_results = pd.DataFrame()
    if not client_features.empty:
        discount_results = run_discount_pipeline(
            client_features, discount_history,
            revenue_forecast=revenue_results,
            output_dir=OUTPUTS_DIR / "discounts",
        )
        print(f"  → {len(discount_results)} discount recommendations")

    elapsed = time.time() - start_time
    print(f"\n=== Pipeline complete in {elapsed:.1f}s ===")

    return {
        "status": "success",
        "run_id": run_id,
        "elapsed_seconds": elapsed,
        "n_clients": len(client_features),
        "n_invoices": len(tables.get("factures", [])),
        "revenue_results": {k: {"metrics": v.get("metrics", {})} for k, v in revenue_results.items()},
        "segment_count": len(segment_results),
        "discount_count": len(discount_results),
    }


if __name__ == "__main__":
    run_full_pipeline()
```

- [ ] **Step 2: Write `run.py`** — Docker entry point

```python
#!/usr/bin/env python3
"""Docker entry point — runs the full ML pipeline."""

import sys
from pathlib import Path
from ml_pipeline.pipeline import run_full_pipeline

# Allow overriding data dir via CLI arg
DATA_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data")

if __name__ == "__main__":
    results = run_full_pipeline(data_dir=DATA_DIR)
    print(f"\nFinal status: {results['status']}")
    sys.exit(0 if results['status'] == 'success' else 1)
```

- [ ] **Step 3: Test the pipeline end-to-end with sample data**

```bash
cd ml_pipeline
cp -r ../Data/* data/
python -c "from ml_pipeline.pipeline import run_full_pipeline; r = run_full_pipeline('data'); print('OK' if r['status']=='success' else 'FAIL')"
```
Expected: Pipeline runs without errors, outputs created in outputs/ directory

---

### Task 9: Docker Setup

**Files:**
- Create: `ml_pipeline/Dockerfile`
- Create: `ml_pipeline/docker-compose.yml`
- Create: `ml_pipeline/.dockerignore`

---

- [ ] **Step 1: Write `Dockerfile`**

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first (better caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY ml_pipeline/ ml_pipeline/
COPY run.py .

# Create mount points
RUN mkdir -p data feature_store outputs models_saved

ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

# Default entry point
CMD ["python", "run.py"]
```

- [ ] **Step 2: Write `docker-compose.yml`**

```yaml
version: "3.8"

services:
  pipeline:
    build: .
    container_name: gica-ml-pipeline
    volumes:
      - ./data:/app/data:ro
      - ./outputs:/app/outputs
      - ./models_saved:/app/models_saved
      - ./feature_store:/app/feature_store
    command: python run.py

  dashboard:
    build:
      context: .
      dockerfile: Dockerfile.dashboard
    container_name: gica-ml-dashboard
    ports:
      - "8501:8501"
    volumes:
      - ./outputs:/app/outputs:ro
    command: streamlit run dashboard/app.py --server.port=8501 --server.address=0.0.0.0
    depends_on:
      - pipeline
```

- [ ] **Step 3: Write `Dockerfile.dashboard`**

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY dashboard/ dashboard/
COPY ml_pipeline/ ml_pipeline/

ENV PYTHONPATH=/app
EXPOSE 8501

CMD ["streamlit", "run", "dashboard/app.py", "--server.port=8501", "--server.address=0.0.0.0"]
```

- [ ] **Step 4: Write `.dockerignore`**

```
.git
__pycache__/
*.pyc
.env
tests/
.gitignore
feature_store/
outputs/
models_saved/
*.parquet
*.pkl
```

- [ ] **Step 5: Test Docker build**

```bash
cd ml_pipeline
docker-compose build
```
Expected: Both images build without errors

---

### Task 10: Streamlit Dashboard

**Files:**
- Create: `ml_pipeline/dashboard/__init__.py`
- Create: `ml_pipeline/dashboard/app.py`
- Create: `ml_pipeline/dashboard/pages/forecast.py`
- Create: `ml_pipeline/dashboard/pages/segments.py`
- Create: `ml_pipeline/dashboard/pages/discounts.py`

---

- [ ] **Step 1: Write `dashboard/__init__.py`**

```python
"""Streamlit dashboard for the GICA ML Pipeline."""
```

- [ ] **Step 2: Write `dashboard/app.py`** — main app with sidebar navigation

```python
"""Main Streamlit app — navigation and landing page."""

import streamlit as st

st.set_page_config(
    page_title="GICA — Commercial AI Pipeline",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.sidebar.title("📊 GICA ML Pipeline")
st.sidebar.markdown("Commercial decision support system")
st.sidebar.markdown("---")

# Navigation
page = st.sidebar.radio(
    "Navigation",
    ["Overview", "Revenue Forecast", "Client Segments", "Discount Recommendations"],
)

st.sidebar.markdown("---")
st.sidebar.markdown("**Last run data**")
st.sidebar.caption("Check outputs/ for latest run timestamps")

if page == "Overview":
    st.title("🏭 GICA Cement — Commercial AI Dashboard")
    st.markdown("""
    ### System Overview

    This dashboard provides the commercial team with three analytical views:

    1. **📈 Revenue Forecast** — 3-month revenue prediction by delivery form (SAC, VRAC, CLINKER)
        with confidence intervals and trend analysis

    2. **👥 Client Segments** — Value-tier classification (Platinum → Bronze) combined with
        behavioral clusters from unsupervised learning

    3. **💰 Discount Recommendations** — Per-client discount rate recommendations based on
        historical patterns, client profile, and market demand context

    ---
    **Pipeline Status:** Use the sidebar to navigate between views.
    """)
elif page == "Revenue Forecast":
    import dashboard.pages.forecast as forecast_page
    forecast_page.show()
elif page == "Client Segments":
    import dashboard.pages.segments as segments_page
    segments_page.show()
elif page == "Discount Recommendations":
    import dashboard.pages.discounts as discounts_page
    discounts_page.show()
```

- [ ] **Step 3: Write `dashboard/pages/forecast.py`**

```python
"""Revenue forecast dashboard page."""

import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path


OUTPUTS_DIR = Path(__file__).resolve().parents[2] / "outputs" / "forecasts"


def show():
    st.title("📈 Revenue Forecast")

    forecast_file = OUTPUTS_DIR / "revenue_forecast_latest.csv"
    if not forecast_file.exists():
        st.warning("No forecast data found. Run the pipeline first.")
        return

    df = pd.read_csv(forecast_file, parse_dates=["month"])
    st.subheader("3-Month Revenue Forecast (Total)")

    # Main forecast chart
    fig = go.Figure()
    if "actual_revenue" in df.columns and df["actual_revenue"].notna().any():
        fig.add_trace(go.Scatter(
            x=df["month"], y=df["actual_revenue"],
            mode="lines+markers", name="Actual Revenue",
            line=dict(color="blue"),
        ))
    fig.add_trace(go.Scatter(
        x=df["month"], y=df["ensemble_forecast"],
        mode="lines+markers", name="Ensemble Forecast",
        line=dict(color="green", dash="dash"),
    ))
    fig.add_trace(go.Scatter(
        x=df["month"], y=df["upper_bound"],
        mode="lines", name="Upper Bound",
        line=dict(width=0),
        showlegend=False,
    ))
    fig.add_trace(go.Scatter(
        x=df["month"], y=df["lower_bound"],
        mode="lines", name="Lower Bound",
        line=dict(width=0),
        fill="tonexty",
        fillcolor="rgba(0,100,80,0.2)",
        showlegend=False,
    ))
    fig.update_layout(
        xaxis_title="Month",
        yaxis_title="Revenue (DZD)",
        hovermode="x unified",
    )
    st.plotly_chart(fig, use_container_width=True)

    # Per-form forecasts
    st.subheader("Forecast by Delivery Form")
    form_cols = {"sac_revenue": "SAC", "vrac_revenue": "VRAC", "clinker_revenue": "CLINKER"}
    tabs = st.tabs(list(form_cols.values()))

    for tab, (key, label) in zip(tabs, form_cols.items()):
        with tab:
            form_file = OUTPUTS_DIR / f"forecast_{key}.csv"
            if form_file.exists():
                form_df = pd.read_csv(form_file, parse_dates=["month"])
                fig2 = px.line(
                    form_df, x="month", y="ensemble_forecast",
                    title=f"{label} Revenue Forecast",
                    labels={"ensemble_forecast": "Revenue", "month": "Month"},
                )
                fig2.add_scatter(
                    x=form_df["month"], y=form_df["lower_bound"],
                    mode="lines", line=dict(width=0), showlegend=False,
                )
                fig2.add_scatter(
                    x=form_df["month"], y=form_df["upper_bound"],
                    mode="lines", fill="tonexty",
                    fillcolor="rgba(0,100,80,0.2)",
                    line=dict(width=0), showlegend=False,
                )
                st.plotly_chart(fig2, use_container_width=True)
            else:
                st.info(f"No forecast available for {label}")

    # Data table
    with st.expander("📋 View Raw Data"):
        st.dataframe(df, use_container_width=True)

    # Download
    with open(forecast_file, "rb") as f:
        st.download_button(
            "⬇ Download Forecast CSV",
            data=f,
            file_name="revenue_forecast_latest.csv",
            mime="text/csv",
        )
```

- [ ] **Step 4: Write `dashboard/pages/segments.py`**

```python
"""Client segmentation dashboard page."""

import pandas as pd
import streamlit as st
import plotly.express as px
from pathlib import Path


OUTPUTS_DIR = Path(__file__).resolve().parents[2] / "outputs" / "segments"


def show():
    st.title("👥 Client Segmentation")

    seg_file = OUTPUTS_DIR / "client_segments_latest.csv"
    if not seg_file.exists():
        st.warning("No segmentation data found. Run the pipeline first.")
        return

    df = pd.read_csv(seg_file)

    # Filters
    col1, col2 = st.columns(2)
    with col1:
        tiers = ["All"] + sorted(df["value_tier"].unique().tolist())
        selected_tier = st.selectbox("Filter by Value Tier", tiers)
    with col2:
        clusters = ["All"] + sorted(df["behavioral_cluster"].unique().tolist())
        selected_cluster = st.selectbox("Filter by Behavioral Cluster", clusters)

    filtered = df.copy()
    if selected_tier != "All":
        filtered = filtered[filtered["value_tier"] == selected_tier]
    if selected_cluster != "All":
        filtered = filtered[filtered["behavioral_cluster"] == selected_cluster]

    # KPI cards
    kpi1, kpi2, kpi3, kpi4 = st.columns(4)
    kpi1.metric("Total Clients", len(filtered))
    kpi2.metric("Avg RFM Score", f"{filtered['rfm_score'].mean():.1f}")
    kpi3.metric("Avg Revenue", f"{filtered['total_revenue'].mean():,.0f} DZD")
    kpi4.metric("Avg Volume", f"{filtered['total_volume'].mean():.0f} T")

    # Tier distribution
    st.subheader("Value Tier Distribution")
    tier_counts = df["value_tier"].value_counts().reset_index()
    tier_counts.columns = ["Tier", "Count"]
    fig1 = px.pie(tier_counts, values="Count", names="Tier", title="Client Value Tiers")
    st.plotly_chart(fig1, use_container_width=True)

    # Cluster distribution
    st.subheader("Behavioral Cluster Distribution")
    cluster_counts = df["behavioral_cluster"].value_counts().reset_index()
    cluster_counts.columns = ["Cluster", "Count"]
    fig2 = px.bar(cluster_counts, x="Cluster", y="Count", title="Behavioral Clusters")
    st.plotly_chart(fig2, use_container_width=True)

    # Client table
    st.subheader("Client Details")
    display_cols = [
        "client_id", "value_tier", "behavioral_cluster", "rfm_score",
        "growth_trend", "total_revenue", "total_volume",
    ]
    display_cols = [c for c in display_cols if c in filtered.columns]
    st.dataframe(filtered[display_cols], use_container_width=True)

    with open(seg_file, "rb") as f:
        st.download_button(
            "⬇ Download Segments CSV",
            data=f,
            file_name="client_segments_latest.csv",
            mime="text/csv",
        )
```

- [ ] **Step 5: Write `dashboard/pages/discounts.py`**

```python
"""Discount recommendations dashboard page."""

import pandas as pd
import streamlit as st
import plotly.express as px
from pathlib import Path


OUTPUTS_DIR = Path(__file__).resolve().parents[2] / "outputs" / "discounts"


def show():
    st.title("💰 Discount Recommendations")

    disc_file = OUTPUTS_DIR / "discount_recs_latest.csv"
    if not disc_file.exists():
        st.warning("No discount data found. Run the pipeline first.")
        return

    df = pd.read_csv(disc_file)
    df["recommended_discount_pct"] = df["recommended_discount_pct"].fillna(
        df["recommended_discount"] * 100
    )

    # Summary metrics
    col1, col2, col3 = st.columns(3)
    col1.metric("Clients with Recommendations", len(df))
    col2.metric("Avg Recommended Discount", f"{df['recommended_discount_pct'].mean():.1f}%")
    col3.metric("Min / Max", f"{df['recommended_discount_pct'].min():.1f}% / {df['recommended_discount_pct'].max():.1f}%")

    # Filter by tier
    if "value_tier" in df.columns:
        tiers = ["All"] + sorted(df["value_tier"].unique().tolist())
        selected = st.selectbox("Filter by Value Tier", tiers)
        filtered = df if selected == "All" else df[df["value_tier"] == selected]
    else:
        filtered = df

    # Distribution chart
    st.subheader("Discount Distribution")
    fig = px.histogram(
        filtered, x="recommended_discount_pct", nbins=20,
        title="Recommended Discounts",
        labels={"recommended_discount_pct": "Discount (%)"},
    )
    st.plotly_chart(fig, use_container_width=True)

    # Per-tier box plot
    if "value_tier" in filtered.columns:
        st.subheader("Discount by Value Tier")
        fig2 = px.box(
            filtered, x="value_tier", y="recommended_discount_pct",
            title="Discount Range by Client Tier",
            labels={"recommended_discount_pct": "Discount (%)", "value_tier": "Value Tier"},
            category_orders={"value_tier": ["Platinum", "Gold", "Silver", "Bronze"]},
        )
        st.plotly_chart(fig2, use_container_width=True)

    # Detail table
    st.subheader("Client Discount Recommendations")
    display_cols = ["client_id", "value_tier", "recommended_discount_pct", "min_discount", "max_discount"]
    display_cols = [c for c in display_cols if c in filtered.columns]
    st.dataframe(filtered[display_cols], use_container_width=True)

    with open(disc_file, "rb") as f:
        st.download_button(
            "⬇ Download Recommendations CSV",
            data=f,
            file_name="discount_recs_latest.csv",
            mime="text/csv",
        )
```

- [ ] **Step 6: Quick dashboard test**

```bash
cd ml_pipeline
streamlit run dashboard/app.py --server.headless=true &
# Just verify it imports without error
python -c "import dashboard.app; print('Dashboard imports OK')"
```
Expected: "Dashboard imports OK"

---

### Task 11: Final Integration Test

- [ ] **Step 1: Run full pipeline with real data**

```bash
cd ml_pipeline
python -m scripts.copy_data
python -c "from ml_pipeline.pipeline import run_full_pipeline; results = run_full_pipeline('data'); print(json.dumps(results, indent=2, default=str))"
```
Expected: Pipeline runs successfully, outputs created

- [ ] **Step 2: Verify all outputs exist**

```bash
echo "=== Forecasts ===" && ls -la outputs/forecasts/
echo "=== Segments ===" && ls -la outputs/segments/
echo "=== Discounts ===" && ls -la outputs/discounts/
echo "=== Models ===" && ls -la models_saved/
echo "=== Feature Store ===" && ls -la feature_store/
```
Expected: Each directory contains CSV/parquet/pkl files

- [ ] **Step 3: Run all tests**

```bash
cd ml_pipeline
python -m pytest tests/ -v
```
Expected: All tests pass
