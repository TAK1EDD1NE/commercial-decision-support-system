# Monthly Oracle Extraction + Scheduled Pipeline — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Automate the monthly cycle so a Docker scheduler extracts new rows from the Oracle `VENTEPROD` schema into `data/` CSVs and runs the ML pipeline, with no human steps.

**Architecture:** A new `scheduler` Docker service (the pipeline image + a cron daemon) runs a daily guard script. The guard executes `run.py --extract` once per month (self-healing if a run is missed). Extraction uses `python-oracledb` thin mode, pulls only rows newer than each CSV's current max date (incremental), appends and dedupes on primary key, and writes CSVs in the exact format the pipeline loader reads. A `--full` flag re-extracts everything from 2016-01-01.

**Tech Stack:** Python 3.11+, python-oracledb (thin mode), pandas, Docker Compose, cron.

Spec: `docs/superpowers/specs/2026-08-03-monthly-oracle-extraction-design.md`

## Global Constraints

- CSV files must round-trip through `ml_pipeline.preprocessing.loader.load_csv`: separator `;`, quoted fields, dates rendered `YYYY-MM-DD HH:MM:SS.ssssss`, uppercase column names exactly as in `data collection/collection1.sql`.
- All SQL is read-only `SELECT` against the `VENTEPROD` schema; column lists are verbatim from `collection1.sql`.
- `EXTRACT_START_DATE = "2016-01-01"` (full mode and backfill).
- Connection params come from `ORACLE_HOST / ORACLE_PORT / ORACLE_SERVICE / ORACLE_USER / ORACLE_PASSWORD` (env or `ml_pipeline/.env`). `.env` must never be committed.
- Scheduler guard rule: a job is due when the marker is missing, older than 27 days, or in a different month than today.
- The scheduler mounts `./data` read-write; the dashboard keeps `./outputs` read-only. The Docker socket is never mounted.
- Backwards compatibility: plain `python run.py` still runs the pipeline without extraction.
- All pytest commands run from `ml_pipeline/` (`cd ml_pipeline`), and require `python -m pip install python-oracledb python-dotenv` (covered by `pip install -r requirements.txt`).

---

### Task 1: Config, dependencies, env scaffolding

**Files:**
- Modify: `ml_pipeline/ml_pipeline/config.py` (add `EXTRACT_START_DATE` near `FORECAST_HORIZON`, ~line 143)
- Modify: `ml_pipeline/requirements.txt`
- Create: `ml_pipeline/.env.example`
- Modify: `.gitignore` (repo root)
- Test: `tests/test_scaffolding.py`

**Interfaces:**
- Produces: `ml_pipeline.config.EXTRACT_START_DATE: str = "2016-01-01"` — consumed by Task 3's `_watermark_for`.

- [ ] **Step 1: Add `EXTRACT_START_DATE` to config.py**

Insert after the `FORECAST_HORIZON` block in `ml_pipeline/ml_pipeline/config.py`:

```python
# Oracle extraction start date (full / backfill mode)
EXTRACT_START_DATE = "2016-01-01"
```

- [ ] **Step 2: Add the DB dependencies to requirements.txt**

Append to `ml_pipeline/requirements.txt`:

```
python-oracledb>=2.0
python-dotenv>=1.0
```

- [ ] **Step 3: Install the new dependencies**

Run: `python -m pip install -r requirements.txt`
Expected: installs `python-oracledb` and `python-dotenv`.

- [ ] **Step 4: Create `.env.example`**

Create `ml_pipeline/.env.example`:

```ini
# Oracle VENTEPROD connection (required for --extract / the scheduler path)
ORACLE_HOST=192.168.0.10
ORACLE_PORT=1521
ORACLE_SERVICE=ORCL
ORACLE_USER=venteprod_reader
ORACLE_PASSWORD=changeme

# Scheduler: cron cadence for the daily guard. The job itself runs only when
# a month's extraction is due (see ml_pipeline/scheduler.py). Default: daily 02:30.
CRON_SCHEDULE=30 2 * * *
```

Then `cp .env.example .env` and fill in real values with your IT team.

- [ ] **Step 5: Ignore `.env` in git**

Append to the repo-root `.gitignore`:

```
# Local environment (secrets)
.env
```

Verify: `git check-ignore ml_pipeline/.env` prints `ml_pipeline/.env`.

- [ ] **Step 6: Write the failing tests**

Create `tests/test_scaffolding.py`:

```python
"""Guards for the extraction scaffolding (config + dependencies)."""

from pathlib import Path

import pandas as pd

from ml_pipeline.config import EXTRACT_START_DATE

REPO = Path(__file__).resolve().parents[1]


def test_extract_start_date_parses():
    assert pd.Timestamp(EXTRACT_START_DATE) == pd.Timestamp("2016-01-01")


def test_requirements_include_db_deps():
    req = (REPO / "requirements.txt").read_text(encoding="utf-8")
    assert "python-oracledb" in req
    assert "python-dotenv" in req


def test_env_example_documents_all_vars():
    example = (REPO / ".env.example").read_text(encoding="utf-8")
    for var in ("ORACLE_HOST", "ORACLE_PORT", "ORACLE_SERVICE",
                "ORACLE_USER", "ORACLE_PASSWORD", "CRON_SCHEDULE"):
        assert var in example
```

- [ ] **Step 7: Run tests to verify they pass**

Run: `python -m pytest tests/test_scaffolding.py -v`
Expected: 3 passed.

- [ ] **Step 8: Commit**

```bash
git add ml_pipeline/ml_pipeline/config.py ml_pipeline/requirements.txt ml_pipeline/.env.example .gitignore tests/test_scaffolding.py
git commit -m "feat: scaffold Oracle extraction config, deps, and env template"
```

---

### Task 2: CSV helpers (`csvio`)

Pure, DB-free helpers that compute watermarks, dedupe, and write loader-compatible CSVs. Everything here is unit-tested without a database.

**Files:**
- Create: `ml_pipeline/ml_pipeline/csvio.py`
- Test: `tests/test_csvio.py`

**Interfaces:**
- Consumes: `ml_pipeline.config.DATE_FORMAT`.
- Produces (consumed by Task 3):
  - `watermark_from_csv(path: Path, date_col: str) -> pd.Timestamp | None`
  - `append_and_dedupe(existing: pd.DataFrame, new: pd.DataFrame, pk: str | None) -> pd.DataFrame`
  - `write_csv(df: pd.DataFrame, path: Path, date_cols: list[str] | None = None) -> None`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_csvio.py`:

```python
"""Tests for the CSV read/write helpers (no live DB)."""

import pandas as pd

from ml_pipeline.csvio import append_and_dedupe, watermark_from_csv, write_csv
from ml_pipeline.preprocessing.loader import load_csv


def test_watermark_from_csv(tmp_path):
    p = tmp_path / "factures.csv"
    p.write_text(
        '"FACTURE_ID";"DATE_FACTURE"\n'
        "1;2026-05-01 00:00:00.000\n"
        "2;2026-06-15 00:00:00.000\n",
        encoding="utf-8",
    )
    assert watermark_from_csv(p, "DATE_FACTURE") == pd.Timestamp("2026-06-15")


def test_watermark_missing_file_is_none(tmp_path):
    assert watermark_from_csv(tmp_path / "nope.csv", "DATE_FACTURE") is None


def test_append_and_dedupe_keeps_latest():
    existing = pd.DataFrame({"FACTURE_ID": [1, 2], "MONTANT": [100.0, 200.0]})
    new = pd.DataFrame({"FACTURE_ID": [2, 3], "MONTANT": [999.0, 300.0]})
    out = append_and_dedupe(existing, new, "FACTURE_ID")
    assert len(out) == 3
    assert out.loc[out["FACTURE_ID"] == 2, "MONTANT"].iloc[0] == 999.0


def test_write_csv_roundtrips_through_loader(tmp_path):
    df = pd.DataFrame({
        "FACTURE_ID": [1],
        "DATE_FACTURE": pd.to_datetime(["2026-06-15"]),
        "MONTANT": [1234.5],
    })
    p = tmp_path / "factures.csv"
    write_csv(df, p, date_cols=["DATE_FACTURE"])
    loaded = load_csv(
        p,
        rename_map={"FACTURE_ID": "facture_id", "DATE_FACTURE": "date_facture"},
        date_cols=["date_facture"],
    )
    assert loaded["date_facture"].iloc[0] == pd.Timestamp("2026-06-15")
    assert loaded["montant"].iloc[0] == 1234.5
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_csvio.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'ml_pipeline.csvio'`.

- [ ] **Step 3: Implement `ml_pipeline/ml_pipeline/csvio.py`**

```python
"""CSV read/write helpers for the Oracle extraction layer.

Formats are chosen to round-trip through the pipeline loader
(ml_pipeline.preprocessing.loader): semicolon-separated, quoted fields,
dates rendered as 'YYYY-MM-DD HH:MM:SS.ssssss'.
"""

import csv
from pathlib import Path

import pandas as pd

from ml_pipeline.config import DATE_FORMAT

CSV_SEP = ";"


def watermark_from_csv(path: Path, date_col: str) -> pd.Timestamp | None:
    """Return the max parsed date in a CSV column, or None if absent/unparseable."""
    if not path.exists():
        return None
    df = pd.read_csv(path, sep=CSV_SEP)
    if date_col not in df.columns:
        return None
    parsed = pd.to_datetime(df[date_col], format=DATE_FORMAT, errors="coerce").dropna()
    return parsed.max() if not parsed.empty else None


def append_and_dedupe(existing: pd.DataFrame, new: pd.DataFrame, pk: str | None) -> pd.DataFrame:
    """Concatenate existing + new rows, dropping duplicates on the PK (keep latest)."""
    combined = pd.concat([existing, new], ignore_index=True)
    if pk and pk in combined.columns:
        combined = combined.drop_duplicates(subset=[pk], keep="last")
    return combined


def format_date_cols(df: pd.DataFrame, date_cols: list[str]) -> pd.DataFrame:
    """Render date columns as 'YYYY-MM-DD HH:MM:SS.ssssss' (empty for missing)."""
    out = df.copy()
    for col in date_cols:
        if col not in out.columns:
            continue
        parsed = pd.to_datetime(out[col], errors="coerce")
        rendered = parsed.dt.strftime("%Y-%m-%d %H:%M:%S.%f")
        out[col] = rendered.where(pd.notna(parsed), "")
    return out


def write_csv(df: pd.DataFrame, path: Path, date_cols: list[str] | None = None) -> None:
    """Write a semicolon-delimited CSV that round-trips through loader.load_csv."""
    out = format_date_cols(df, date_cols or [])
    out.to_csv(path, sep=CSV_SEP, index=False, quoting=csv.QUOTE_NONNUMERIC)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_csvio.py -v`
Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add ml_pipeline/ml_pipeline/csvio.py tests/test_csvio.py
git commit -m "feat: add CSV helpers for Oracle extraction (watermark, dedupe, loader-compatible writer)"
```

---

### Task 3: Extraction module (`extraction`)

The DB layer: the 17 `collection1.sql` queries as parameterized templates, a thin-mode connection from env vars, and the incremental/full extraction loop.

**Files:**
- Create: `ml_pipeline/ml_pipeline/extraction.py`
- Test: `tests/test_extraction.py`

**Interfaces:**
- Consumes: `ml_pipeline.config.{CSV_FILES, DATA_DIR, EXTRACT_START_DATE}`, `ml_pipeline.csvio.{append_and_dedupe, watermark_from_csv, write_csv}`.
- Produces (consumed by Tasks 4 and 5):
  - `TABLE_SPECS: dict[str, dict]` — one entry per `config.CSV_FILES` key.
  - `get_connection() -> oracledb.Connection`
  - `extract_table(conn, sql: str, watermark: pd.Timestamp | None) -> pd.DataFrame`
  - `run_extraction(full: bool = False, data_dir=None, conn=None, dry_run: bool = False) -> dict[str, int]`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_extraction.py`:

```python
"""Tests for the Oracle extraction layer (live DB mocked)."""

import pandas as pd

from ml_pipeline.config import CSV_FILES
from ml_pipeline.extraction import TABLE_SPECS, extract_table, run_extraction


class FakeConn:
    """Returns canned rows per table (matched by the table's own SQL)."""

    def __init__(self, rows_by_name: dict):
        self.lookup = {
            spec["sql"]: rows_by_name.get(name, {"cols": ["X"], "rows": []})
            for name, spec in TABLE_SPECS.items()
        }
        self.executed = []

    def cursor(self):
        return FakeCursor(self)


class FakeCursor:
    def __init__(self, conn: FakeConn):
        self.conn = conn

    def execute(self, sql, params=None):
        self.conn.executed.append((sql, params))
        self._result = self.conn.lookup.get(sql, {"cols": ["X"], "rows": []})
        self.description = [(c, None, None, None, None, None, None) for c in self._result["cols"]]
        return self

    def fetchall(self):
        return self._result["rows"]


def test_table_specs_cover_config():
    assert set(CSV_FILES) == set(TABLE_SPECS)


def test_incremental_specs_bind_watermark_reference_do_not():
    for name, spec in TABLE_SPECS.items():
        has_wm = ":watermark" in spec["sql"]
        assert has_wm == spec["incremental"], name


def test_extract_table_binds_watermark():
    conn = FakeConn({"factures": {"cols": ["FACTURE_ID"], "rows": [(1,)]}})
    df = extract_table(conn, TABLE_SPECS["factures"]["sql"], pd.Timestamp("2026-06-01"))
    assert df["FACTURE_ID"].tolist() == [1]
    params = conn.executed[0][1]
    assert params["watermark"] == pd.Timestamp("2026-06-01").to_pydatetime()


def test_run_extraction_incremental_dedupes(tmp_path):
    existing = pd.DataFrame({
        "FACTURE_ID": [1, 2],
        "DATE_FACTURE": ["2026-05-01 00:00:00.000", "2026-05-02 00:00:00.000"],
        "MONTANT": [100.0, 200.0],
    })
    existing.to_csv(tmp_path / "factures.csv", sep=";", index=False)
    conn = FakeConn({"factures": {
        "cols": ["FACTURE_ID", "DATE_FACTURE", "MONTANT"],
        "rows": [
            (2, pd.Timestamp("2026-05-02"), 999.0),
            (3, pd.Timestamp("2026-05-03"), 300.0),
        ],
    }})
    counts = run_extraction(data_dir=tmp_path, conn=conn)
    assert counts["factures"] == 2
    out = pd.read_csv(tmp_path / "factures.csv", sep=";")
    assert len(out) == 3
    assert out.loc[out["FACTURE_ID"] == 2, "MONTANT"].iloc[0] == 999.0


def test_run_extraction_full_replaces(tmp_path):
    pd.DataFrame({"FACTURE_ID": [1], "MONTANT": [100.0]}).to_csv(
        tmp_path / "factures.csv", sep=";", index=False)
    conn = FakeConn({"factures": {
        "cols": ["FACTURE_ID", "MONTANT"],
        "rows": [(9, 999.0)],
    }})
    run_extraction(full=True, data_dir=tmp_path, conn=conn)
    out = pd.read_csv(tmp_path / "factures.csv", sep=";")
    assert list(out["FACTURE_ID"]) == [9]


def test_run_extraction_creates_all_files(tmp_path):
    run_extraction(data_dir=tmp_path, conn=FakeConn({}))
    for filename in CSV_FILES.values():
        assert (tmp_path / filename).exists()


def test_join_table_uses_parent_watermark(tmp_path):
    pd.DataFrame({"RIST_PERIODE_PK": [1], "DATE_CACULE": ["2026-06-30 00:00:00.000"]}).to_csv(
        tmp_path / "ristournes.csv", sep=";", index=False)
    conn = FakeConn({})
    run_extraction(data_dir=tmp_path, conn=conn)
    calc_sql = TABLE_SPECS["ristournes_client_calc"]["sql"]
    params = [p for s, p in conn.executed if s == calc_sql][0]
    assert params["watermark"] == pd.Timestamp("2026-06-30").to_pydatetime()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_extraction.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'ml_pipeline.extraction'`.

- [ ] **Step 3: Implement `ml_pipeline/ml_pipeline/extraction.py`**

```python
"""Oracle extraction layer — pulls VENTEPROD data into data/ CSVs.

Mirrors data collection/collection1.sql. Two modes:
  - incremental (default): pulls only rows newer than what each CSV already has
  - full: re-extracts every table from EXTRACT_START_DATE

Reads connection params from ORACLE_HOST / ORACLE_PORT / ORACLE_SERVICE /
ORACLE_USER / ORACLE_PASSWORD environment variables (optionally from ml_pipeline/.env).
"""

import os
from pathlib import Path

import oracledb
import pandas as pd

from ml_pipeline.config import CSV_FILES, DATA_DIR, EXTRACT_START_DATE
from ml_pipeline.csvio import append_and_dedupe, watermark_from_csv, write_csv

MAX_DATE_SQL = "TRUNC(SYSDATE) + 1"

TABLE_SPECS = {
    "clients": {
        "incremental": True,
        "pk": "CLIENT_ID",
        "csv_date_col": "DATE_CREATION",
        "csv_date_cols": ["DATE_CREATION"],
        "sql": """
SELECT ID AS CLIENT_ID, CODE, NATURE, SECTEUR_ACTIVITE, DATE_CREATION,
       SOLDE_TERME, SOLDE_AVANCE, BLOCKED, EXONHORED
FROM   VENTEPROD.CLIENT
WHERE  DATE_CREATION >= :watermark AND DATE_CREATION < TRUNC(SYSDATE) + 1""",
    },
    "projets": {
        "incremental": True,
        "pk": "PROJET_ID",
        "csv_date_col": "DATE_CREATION",
        "csv_date_cols": ["DATE_CREATION", "DATE_DEBUT", "DATE_FIN"],
        "sql": """
SELECT PROJET_ID, CLIENT_ID, SEGMENT_ACTIVITE, WILAYA, DATE_CREATION, DATE_DEBUT,
       DATE_FIN, DELAIS, MONTANT, BESOIN_EXPRIME, BESOIN_ACCORDE, TOT_QT_PROGRAMMEE,
       TOT_QT_LIVREE, BESOIN_EXPRIME_CLINKER, BESOIN_ACCORDE_CLINKER,
       TOT_QT_PROGRAMMEE_CLINKER, TOT_QT_LIVREE_CLINKER, RISTOURNE, BLOQUED, VALIDE
FROM   VENTEPROD.PROJET
WHERE  DATE_CREATION >= :watermark AND DATE_CREATION < TRUNC(SYSDATE) + 1""",
    },
    "commandes": {
        "incremental": True,
        "pk": "COMMANDE_ID",
        "csv_date_col": "DATE_COMMANDE",
        "csv_date_cols": ["DATE_COMMANDE"],
        "sql": """
SELECT COMMANDE_ID, PROJET_ID, PRODUIT_ID, PROGRAMME_ID, DATE_COMMANDE, MODE_PAIEMENT,
       QT_SAC, QT_VRAC, QT_SACL, QT_VRACL, QT_CLINKER, QT_CLINKERL
FROM   VENTEPROD.COMMANDE
WHERE  DATE_COMMANDE >= :watermark AND DATE_COMMANDE < TRUNC(SYSDATE) + 1""",
    },
    "factures": {
        "incremental": True,
        "pk": "FACTURE_ID",
        "csv_date_col": "DATE_FACTURE",
        "csv_date_cols": ["DATE_FACTURE"],
        "sql": """
SELECT FACTURE_ID, CLIENT_ID, COMMANDE_ID, DATE_FACTURE, TYPE_FACTURE, MODE_PAIEMENT,
       NATURE_PAIEMENT, ANNULLE, QT_SAC, QT_VRAC, QT_CLINKER, MONTANT, MONTANT_TVA,
       MONTANT_TTC, MONTANT_TIMBRE, MONTANT_REMISE, PU, FACT_RISTOURNE, FACT_BONUS
FROM   VENTEPROD.FACTURE
WHERE  DATE_FACTURE >= :watermark AND DATE_FACTURE < TRUNC(SYSDATE) + 1""",
    },
    "produits": {
        "incremental": False,
        "pk": None,
        "csv_date_col": None,
        "csv_date_cols": [],
        "sql": """
SELECT PRODUIT_ID, CODE, DESIGNATION, PU, REMISE
FROM   VENTEPROD.PRODUIT""",
    },
    "programmes": {
        "incremental": True,
        "pk": "PROGRAMME_ID",
        "csv_date_col": "DU",
        "csv_date_cols": ["DU", "AU"],
        "sql": """
SELECT PROGRAMME_ID, ANNEE, MOIS, DU, AU, DEPOT, CADENCE_SAC, CADENCE_VRAC,
       CADENCE_CLINKER, TOT_SAC_PROG, TOT_SAC_LIV, TOT_VRAC_PROG, TOT_VRAC_LIV,
       TOT_CLINKER_PROG, TOT_CLINKER_LIV
FROM   VENTEPROD.PROGRAMME
WHERE  DU >= :watermark AND DU < TRUNC(SYSDATE) + 1""",
    },
    "remises": {
        "incremental": True,
        "pk": "REMISE_ID_PK",
        "csv_date_col": "DU",
        "csv_date_cols": ["DU", "AU"],
        "sql": """
SELECT REMISE_ID_PK, PRODUIT_FK, SECTEUR_ACTIVITE_FK, DU, AU, POURCENT, ORDRE, VALIDE
FROM   VENTEPROD.REMISES
WHERE  DU >= :watermark AND DU < TRUNC(SYSDATE) + 1""",
    },
    "ristournes": {
        "incremental": True,
        "pk": "RIST_PERIODE_PK",
        "csv_date_col": "DATE_CACULE",
        "csv_date_cols": ["DATE_CACULE"],
        "sql": """
SELECT RIST_PERIODE_PK, PRODUIT_FK, SECTEUR_ACTIVITE_FK, BAREM_FK, ANNEE, MOIS,
       DATE_CACULE, CUMUL_MOIS, VALIDE
FROM   VENTEPROD.RIST_RISTOURNE
WHERE  DATE_CACULE >= :watermark AND DATE_CACULE < TRUNC(SYSDATE) + 1""",
    },
    "ristournes_bar": {
        "incremental": False,
        "pk": None,
        "csv_date_col": None,
        "csv_date_cols": [],
        "sql": """
SELECT RIST_BAREM_ID, DESIGNATION
FROM   VENTEPROD.RIST_BAREM""",
    },
    "ristournes_bar_ligne": {
        "incremental": False,
        "pk": None,
        "csv_date_col": None,
        "csv_date_cols": [],
        "sql": """
SELECT RIST_BAREM_PK, RIST_BAREM_FK, QT_CUMUL, TAUX_MOYEN
FROM   VENTEPROD.RIST_LIGNE_BAREM""",
    },
    "ristournes_client_calc": {
        "incremental": True,
        "pk": "PK_RIST_CALCULE_ID",
        "parent": "ristournes",
        "csv_date_cols": [],
        "sql": """
SELECT rcc.PK_RIST_CALCULE_ID, rcc.CLIENT_ID_FK AS CLIENT_ID, rcc.RISTOURNE_FK,
       rcc.PRODUIT_ID_FK, rcc.QT_CUMUL_ANTERIEUR, rcc.QT_REALISE, rcc.QT_SOUMISE_REST,
       rcc.QT_RIST_CUMUL, rcc.TAUX_MOY, rcc.PU, rcc.VAL_HT_CUMULEE
FROM   VENTEPROD.RIST_CLIENT_CALCULE rcc
JOIN   VENTEPROD.RIST_RISTOURNE rr ON rr.RIST_PERIODE_PK = rcc.RISTOURNE_FK
WHERE  rr.DATE_CACULE >= :watermark AND rr.DATE_CACULE < TRUNC(SYSDATE) + 1""",
    },
    "ristournes_client_calc_det": {
        "incremental": True,
        "pk": "RIST_CLIENT_CALC_DET_ID",
        "parent": "ristournes",
        "csv_date_cols": [],
        "sql": """
SELECT rccd.RIST_CLIENT_CALC_DET_ID, rccd.RIST_CLIENT_CALC_FK, rccd.NUM_ORDRE,
       rccd.QT_PALIER, rccd.QT_CUMULE, rccd.QT_RIST_PALIER, rccd.QT_RIST_CUMULE,
       rccd.TAUX, rccd.PU, rccd.MONTANT_HT_PALIER, rccd.MONTANT_HT_CUMULE,
       rccd.MONTANT_RIST_PALIER, rccd.MONTANT_RIST_CUMUL
FROM   VENTEPROD.RIST_CLIENT_CALCULE_DETAIL rccd
JOIN   VENTEPROD.RIST_CLIENT_CALCULE rcc ON rcc.PK_RIST_CALCULE_ID = rccd.RIST_CLIENT_CALC_FK
JOIN   VENTEPROD.RIST_RISTOURNE rr ON rr.RIST_PERIODE_PK = rcc.RISTOURNE_FK
WHERE  rr.DATE_CACULE >= :watermark AND rr.DATE_CACULE < TRUNC(SYSDATE) + 1""",
    },
    "bonus": {
        "incremental": True,
        "pk": "RIST_REMISE_BONUS_PK",
        "csv_date_col": "DATE_CACULE",
        "csv_date_cols": ["DATE_CACULE"],
        "sql": """
SELECT RIST_REMISE_BONUS_PK, ANNEE, MOIS, DATE_CACULE, SEUIL, TAUX, VALIDE
FROM   VENTEPROD.BONUS_REMISE_BONUS
WHERE  DATE_CACULE >= :watermark AND DATE_CACULE < TRUNC(SYSDATE) + 1""",
    },
    "bonus_client_calc": {
        "incremental": True,
        "pk": "BONUS_CLIENT_CALCULE_PK",
        "parent": "bonus",
        "csv_date_cols": [],
        "sql": """
SELECT bcc.BONUS_CLIENT_CALCULE_PK, bcc.CLIENT_ID_FK AS CLIENT_ID, bcc.BONUS_REMISE_BONUS_FK,
       bcc.PU, bcc.QT_BONUS_CUMULE, bcc.QT_REALISE, bcc.QT_SOUMISE_REST,
       bcc.VAL_HT_BONUS_CUMULE, bcc.VAL_HT_REALISE, bcc.VAL_TTC_REALISE
FROM   VENTEPROD.BONUS_CLIENT_CALCULE bcc
JOIN   VENTEPROD.BONUS_REMISE_BONUS brb ON brb.RIST_REMISE_BONUS_PK = bcc.BONUS_REMISE_BONUS_FK
WHERE  brb.DATE_CACULE >= :watermark AND brb.DATE_CACULE < TRUNC(SYSDATE) + 1""",
    },
    "nature_client": {
        "incremental": False,
        "pk": None,
        "csv_date_col": None,
        "csv_date_cols": [],
        "sql": """
SELECT NATURE_CLIENT_ID, CODE, DESIGNATION
FROM   VENTEPROD.NATURE_CLIENT""",
    },
    "secterus": {
        "incremental": False,
        "pk": None,
        "csv_date_col": None,
        "csv_date_cols": [],
        "sql": """
SELECT SECTEUR_ACTIVITE_ID, CODE, DESIGNATION, DESIGNATIONGICA
FROM   VENTEPROD.SECTEUR_ACTIVITE""",
    },
    "segments": {
        "incremental": False,
        "pk": None,
        "csv_date_col": None,
        "csv_date_cols": [],
        "sql": """
SELECT SEGMENT_ACTIVITE_ID, CODE, DESIGNATION, DESIGNATIONGICA
FROM   VENTEPROD.SEGMENT_ACTIVITE""",
    },
}


def load_env() -> None:
    """Load ml_pipeline/.env into the environment if python-dotenv is available."""
    try:
        from dotenv import load_dotenv

        load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    except ImportError:
        pass


def get_connection() -> oracledb.Connection:
    """Open a thin-mode connection from ORACLE_* env vars."""
    required = ("ORACLE_HOST", "ORACLE_PORT", "ORACLE_SERVICE",
                "ORACLE_USER", "ORACLE_PASSWORD")
    missing = [k for k in required if not os.environ.get(k)]
    if missing:
        raise RuntimeError(f"Missing Oracle env vars: {', '.join(missing)}")
    return oracledb.connect(
        user=os.environ["ORACLE_USER"],
        password=os.environ["ORACLE_PASSWORD"],
        host=os.environ["ORACLE_HOST"],
        port=int(os.environ["ORACLE_PORT"]),
        service_name=os.environ["ORACLE_SERVICE"],
    )


def extract_table(conn, sql: str, watermark: pd.Timestamp | None) -> pd.DataFrame:
    """Run one query (optionally bound to :watermark) and return the rows."""
    cur = conn.cursor()
    if watermark is None:
        cur.execute(sql)
    else:
        cur.execute(sql, {"watermark": watermark.to_pydatetime()})
    cols = [d[0] for d in cur.description]
    return pd.DataFrame(cur.fetchall(), columns=cols)


def _read_existing(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path, sep=";")


def _watermark_for(data_dir: Path, name: str, spec: dict, full: bool) -> pd.Timestamp:
    if full:
        return pd.Timestamp(EXTRACT_START_DATE)
    if spec.get("parent"):
        source_spec = TABLE_SPECS[spec["parent"]]
        source_path = data_dir / CSV_FILES[spec["parent"]]
        date_col = source_spec["csv_date_col"]
    else:
        source_path = data_dir / CSV_FILES[name]
        date_col = spec["csv_date_col"]
    wm = watermark_from_csv(source_path, date_col)
    return wm if wm is not None else pd.Timestamp(EXTRACT_START_DATE)


def run_extraction(full: bool = False, data_dir=None, conn=None, dry_run: bool = False) -> dict:
    """Pull VENTEPROD data into data/ CSVs. Returns {table: rows_pulled}."""
    data_dir = Path(data_dir) if data_dir else DATA_DIR
    data_dir.mkdir(parents=True, exist_ok=True)
    load_env()
    own_conn = conn is None
    if conn is None:
        conn = get_connection()
    counts: dict[str, int] = {}
    try:
        # Watermarks must come from the pre-existing CSVs, before any writes.
        watermarks = {
            name: _watermark_for(data_dir, name, spec, full)
            for name, spec in TABLE_SPECS.items()
            if spec["incremental"]
        }
        for name, spec in TABLE_SPECS.items():
            watermark = watermarks.get(name)
            df = extract_table(conn, spec["sql"], watermark)
            path = data_dir / CSV_FILES[name]
            replace = full or not spec["incremental"]
            if dry_run:
                print(f"[extract] {name}: would pull {len(df)} rows (watermark={watermark})")
            elif replace:
                write_csv(df, path, spec["csv_date_cols"])
            else:
                existing = _read_existing(path)
                merged = append_and_dedupe(existing, df, spec["pk"])
                write_csv(merged, path, spec["csv_date_cols"])
            counts[name] = len(df)
        return counts
    finally:
        if own_conn:
            conn.close()
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_extraction.py -v`
Expected: 6 passed.

- [ ] **Step 5: Commit**

```bash
git add ml_pipeline/ml_pipeline/extraction.py tests/test_extraction.py
git commit -m "feat: add Oracle extraction module (incremental + full)"
```

---

### Task 4: CLI and `run.py --extract`

Wire extraction into two human entry points: a standalone CLI and the pipeline runner.

**Files:**
- Create: `ml_pipeline/scripts/extract_oracle.py`
- Modify: `ml_pipeline/run.py` (rewrite the `if __name__` block)
- Test: `tests/test_cli.py`

**Interfaces:**
- Consumes: `ml_pipeline.extraction.run_extraction`, `ml_pipeline.pipeline.run_full_pipeline`.
- Produces:
  - `scripts.extract_oracle.main(argv: list[str] | None = None) -> int`
  - `run.main(argv: list[str] | None = None) -> int`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_cli.py`:

```python
"""Tests for the extraction CLI and the run.py entrypoint."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))       # ml_pipeline/
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import extract_oracle
import run


def test_cli_dry_run_flag(monkeypatch, tmp_path):
    calls = {}

    def fake(full=False, data_dir=None, dry_run=False):
        calls["full"] = full
        calls["dry_run"] = dry_run
        calls["data_dir"] = data_dir

    monkeypatch.setattr(extract_oracle, "run_extraction", fake)
    extract_oracle.main(["--dry-run", "--data-dir", str(tmp_path)])
    assert calls["dry_run"] is True
    assert calls["full"] is False
    assert calls["data_dir"] == str(tmp_path)


def test_cli_full_flag(monkeypatch, tmp_path):
    calls = {}
    monkeypatch.setattr(extract_oracle, "run_extraction",
                        lambda **kw: calls.update(kw))
    extract_oracle.main(["--full"])
    assert calls["full"] is True


def test_run_py_extract_flag(monkeypatch, tmp_path):
    calls = {}

    def fake_extract(full=False, data_dir=None, dry_run=False):
        calls["full"] = full
        calls["data_dir"] = data_dir

    def fake_pipeline(data_dir=None):
        calls["pipeline"] = data_dir
        return {"status": "success"}

    monkeypatch.setattr(run, "run_extraction", fake_extract)
    monkeypatch.setattr(run, "run_full_pipeline", fake_pipeline)
    rc = run.main(["--extract", "--data-dir", str(tmp_path)])
    assert rc == 0
    assert calls["full"] is False
    assert calls["pipeline"] == tmp_path


def test_run_py_plain_still_pipelines(monkeypatch):
    calls = {}
    monkeypatch.setattr(run, "run_extraction", lambda **kw: calls.setdefault("extract", True))
    monkeypatch.setattr(run, "run_full_pipeline", lambda data_dir=None: {"status": "success"})
    rc = run.main([])
    assert rc == 0
    assert "extract" not in calls  # no extraction without --extract
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_cli.py -v`
Expected: FAIL with `ModuleNotFoundError` for `extract_oracle` / `run`.

- [ ] **Step 3: Create `ml_pipeline/scripts/extract_oracle.py`**

```python
#!/usr/bin/env python3
"""CLI for the Oracle extraction layer."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ml_pipeline.config import DATA_DIR
from ml_pipeline.extraction import run_extraction


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Extract VENTEPROD data into data/ CSVs")
    parser.add_argument("--full", action="store_true",
                        help="full re-extract from EXTRACT_START_DATE")
    parser.add_argument("--dry-run", action="store_true",
                        help="report what would be pulled, write nothing")
    parser.add_argument("--data-dir", default=str(DATA_DIR),
                        help=f"data directory (default: {DATA_DIR})")
    args = parser.parse_args(argv)
    run_extraction(full=args.full, data_dir=args.data_dir, dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 4: Rewrite `ml_pipeline/run.py`**

Replace the whole file with:

```python
#!/usr/bin/env python3
"""Entry point — runs the full ML pipeline, optionally after an Oracle extraction."""

import argparse
import sys
from pathlib import Path

from ml_pipeline.extraction import run_extraction
from ml_pipeline.pipeline import run_full_pipeline


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="GICA ML pipeline runner")
    parser.add_argument("--extract", action="store_true",
                        help="pull new rows from Oracle before running")
    parser.add_argument("--full", action="store_true",
                        help="full Oracle re-extract from EXTRACT_START_DATE (implies --extract)")
    parser.add_argument("--data-dir", default="data",
                        help="data directory (default: data)")
    args = parser.parse_args(argv)

    data_dir = Path(args.data_dir)
    if args.full or args.extract:
        run_extraction(full=args.full, data_dir=data_dir)

    results = run_full_pipeline(data_dir=data_dir)
    print(f"\nFinal status: {results['status']}")
    return 0 if results["status"] == "success" else 1


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `python -m pytest tests/test_cli.py -v`
Expected: 4 passed.

- [ ] **Step 6: Commit**

```bash
git add ml_pipeline/scripts/extract_oracle.py ml_pipeline/run.py tests/test_cli.py
git commit -m "feat: add extraction CLI and run.py --extract/--full flags"
```

---

### Task 5: Scheduler guard (`scheduler` + `monthly_job`)

The guard logic (pure, unit-tested) and the cron target script that runs extract + pipeline when a month is due, stamping a success marker.

**Files:**
- Create: `ml_pipeline/ml_pipeline/scheduler.py`
- Create: `ml_pipeline/scripts/monthly_job.py`
- Test: `tests/test_scheduler.py`

**Interfaces:**
- Consumes: `ml_pipeline.config.OUTPUTS_DIR`, `run.py --extract` via subprocess.
- Produces (consumed by Task 6's cron):
  - `ml_pipeline.scheduler.parse_marker(path: Path) -> datetime | None`
  - `ml_pipeline.scheduler.is_job_due(marker: datetime | None, today: datetime) -> bool`
  - `scripts.monthly_job.main(argv: list[str] | None = None) -> int`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_scheduler.py`:

```python
"""Tests for the scheduler guard logic and the monthly job CLI."""

import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))       # ml_pipeline/
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import monthly_job
from ml_pipeline.scheduler import is_job_due, parse_marker


def test_is_job_due_without_marker():
    assert is_job_due(None, datetime(2026, 8, 1)) is True


def test_is_job_due_same_month_skips():
    assert is_job_due(datetime(2026, 8, 1), datetime(2026, 8, 10)) is False


def test_is_job_due_new_month_runs():
    assert is_job_due(datetime(2026, 7, 1), datetime(2026, 8, 1)) is True


def test_is_job_due_short_month_boundary():
    # Feb run -> Mar 1 is only 28 days later, still a fresh month
    assert is_job_due(datetime(2026, 2, 1), datetime(2026, 3, 1)) is True


def test_is_job_due_stale_retries():
    # marker 30 days old and last month -> overdue
    assert is_job_due(datetime(2026, 7, 2), datetime(2026, 8, 1)) is True


def test_parse_marker_missing(tmp_path):
    assert parse_marker(tmp_path / "missing") is None


def test_parse_marker_roundtrip(tmp_path):
    p = tmp_path / ".last_extract"
    p.write_text("2026-08-01T02:30:00")
    assert parse_marker(p) == datetime(2026, 8, 1, 2, 30)


class _FakeResult:
    def __init__(self, returncode):
        self.returncode = returncode


def test_monthly_job_force_writes_marker(monkeypatch, tmp_path):
    monkeypatch.setattr(monthly_job, "OUTPUTS_DIR", tmp_path)
    monkeypatch.setattr(monthly_job.subprocess, "run",
                        lambda cmd: _FakeResult(0))
    rc = monthly_job.main(["--force"])
    assert rc == 0
    assert (tmp_path / ".last_extract").exists()


def test_monthly_job_failure_skips_marker(monkeypatch, tmp_path):
    monkeypatch.setattr(monthly_job, "OUTPUTS_DIR", tmp_path)
    monkeypatch.setattr(monthly_job.subprocess, "run",
                        lambda cmd: _FakeResult(1))
    rc = monthly_job.main(["--force"])
    assert rc == 1
    assert not (tmp_path / ".last_extract").exists()


def test_monthly_job_not_due_skips(monkeypatch, tmp_path):
    monkeypatch.setattr(monthly_job, "OUTPUTS_DIR", tmp_path)
    marker = tmp_path / ".last_extract"
    marker.write_text("2026-08-01T02:30:00")
    monkeypatch.setattr(monthly_job, "parse_marker", lambda: datetime(2026, 8, 1))
    monkeypatch.setattr(monthly_job, "_now", lambda: datetime(2026, 8, 10))
    monkeypatch.setattr(monthly_job.subprocess, "run",
                        lambda cmd: (_ for _ in ()).throw(AssertionError("should not run")))
    rc = monthly_job.main([])
    assert rc == 0
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_scheduler.py -v`
Expected: FAIL with `ModuleNotFoundError` for `monthly_job` / `ml_pipeline.scheduler`.

- [ ] **Step 3: Create `ml_pipeline/ml_pipeline/scheduler.py`**

```python
"""Scheduler guard logic for the monthly extraction job."""

from datetime import datetime
from pathlib import Path


def parse_marker(path: Path) -> datetime | None:
    """Read the last-success timestamp from the marker file, or None."""
    if not path.exists():
        return None
    try:
        return datetime.fromisoformat(path.read_text().strip())
    except (ValueError, OSError):
        return None


def is_job_due(marker: datetime | None, today: datetime) -> bool:
    """True when a monthly run is due.

    Due when there is no marker, when the marker is more than 27 days old
    (covers the shortest month), or when the marker's month differs from the
    current month (a fresh month has begun).
    """
    if marker is None:
        return True
    return (today - marker).days > 27 or marker.month != today.month
```

- [ ] **Step 4: Create `ml_pipeline/scripts/monthly_job.py`**

```python
#!/usr/bin/env python3
"""Scheduler guard — runs extract + pipeline once per month, self-healing.

Cron calls this daily; it does nothing until a month's run is due (or --force).
On success it stamps outputs/.last_extract so the next month becomes due.
"""

import argparse
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ml_pipeline.config import OUTPUTS_DIR
from ml_pipeline.scheduler import is_job_due, parse_marker

RUN_CMD = [sys.executable,
           str(Path(__file__).resolve().parents[1] / "run.py"),
           "--extract"]


def _now() -> datetime:
    return datetime.now()


def marker_path() -> Path:
    return OUTPUTS_DIR / ".last_extract"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Monthly GICA extract+pipeline guard")
    parser.add_argument("--force", action="store_true",
                        help="run now regardless of the marker")
    args = parser.parse_args(argv)

    today = _now()
    marker = parse_marker(marker_path())
    if not args.force and not is_job_due(marker, today):
        print(f"[guard] Not due (marker={marker}). Skipping.")
        return 0

    print(f"[guard] Due (marker={marker}). Running extract + pipeline...")
    result = subprocess.run(RUN_CMD)
    if result.returncode != 0:
        print("[guard] FAILED — marker not updated, will retry.", file=sys.stderr)
        return result.returncode

    marker_path().parent.mkdir(parents=True, exist_ok=True)
    marker_path().write_text(_now().isoformat())
    print("[guard] Success — marker updated.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

Note: `marker_path()` is a function so tests can monkeypatch `monthly_job.OUTPUTS_DIR` without a stale import-time constant.

- [ ] **Step 5: Run tests to verify they pass**

Run: `python -m pytest tests/test_scheduler.py -v`
Expected: 12 passed.

- [ ] **Step 6: Update the spec's guard-script name**

In `docs/superpowers/specs/2026-08-03-monthly-oracle-extraction-design.md`:
- In the "Scheduling & resilience" section, change the manual-override line to:
  `Manual override: docker compose exec scheduler /app/scripts/monthly_job.py --force`
- In the "Files touched" table, change `ml_pipeline/scripts/monthly_job.sh` to `ml_pipeline/scripts/monthly_job.py`.

- [ ] **Step 7: Commit**

```bash
git add ml_pipeline/ml_pipeline/scheduler.py ml_pipeline/scripts/monthly_job.py tests/test_scheduler.py docs/superpowers/specs/2026-08-03-monthly-oracle-extraction-design.md
git commit -m "feat: add monthly scheduler guard with success-marker self-healing"
```

---

### Task 6: Docker scheduler image and compose wiring

**Files:**
- Create: `ml_pipeline/scripts/scheduler_entrypoint.sh`
- Create: `ml_pipeline/Dockerfile.scheduler`
- Modify: `ml_pipeline/docker-compose.yml` (replace entirely)
- Test: `tests/test_docker.py`

**Interfaces:**
- Consumes: the `gica-ml-pipeline:latest` image tag, `scripts/monthly_job.py` (cron target), `ml_pipeline/.env`.
- Produces: `scheduler` service in compose; `scheduler_entrypoint.sh` (container ENTRYPOINT).

- [ ] **Step 1: Write the failing tests**

Create `tests/test_docker.py`:

```python
"""Structural guards for the Docker artifacts."""

from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def test_compose_has_all_three_services():
    text = (REPO / "docker-compose.yml").read_text(encoding="utf-8")
    for service in ("pipeline:", "scheduler:", "dashboard:"):
        assert service in text, f"missing service {service}"
    assert "Dockerfile.scheduler" in text
    assert "./logs:/var/log/scheduler" in text
    assert "restart: unless-stopped" in text
    assert "required: false" in text


def test_compose_tags_pipeline_image():
    text = (REPO / "docker-compose.yml").read_text(encoding="utf-8")
    assert "image: gica-ml-pipeline:latest" in text


def test_scheduler_dockerfile_extensions_pipeline_image():
    text = (REPO / "Dockerfile.scheduler").read_text(encoding="utf-8")
    assert "FROM gica-ml-pipeline:latest" in text
    assert "cron" in text
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_docker.py -v`
Expected: FAIL (Dockerfile.scheduler and the new compose content don't exist yet).

- [ ] **Step 3: Create `ml_pipeline/scripts/scheduler_entrypoint.sh`**

```bash
#!/bin/bash
# Scheduler container entrypoint — installs the guard cron, then runs cron in the foreground.
set -e

CRON_SCHEDULE="${CRON_SCHEDULE:-30 2 * * *}"
mkdir -p /var/log/scheduler

echo "Installing cron schedule: ${CRON_SCHEDULE}"
echo "${CRON_SCHEDULE} /usr/local/bin/python /app/scripts/monthly_job.py >> /var/log/scheduler/monthly.log 2>&1" | crontab -

exec cron -f
```

Verify syntax: `bash -n scripts/scheduler_entrypoint.sh` → no output, exit 0.

- [ ] **Step 4: Create `ml_pipeline/Dockerfile.scheduler`**

```dockerfile
# Scheduler image — extends the pipeline image with a cron daemon that runs the
# monthly guard (scripts/monthly_job.py) on schedule.
FROM gica-ml-pipeline:latest

RUN apt-get update && apt-get install -y --no-install-recommends cron \
    && rm -rf /var/lib/apt/lists/*

COPY scripts/scheduler_entrypoint.sh /usr/local/bin/scheduler_entrypoint.sh
RUN chmod +x /usr/local/bin/scheduler_entrypoint.sh

ENTRYPOINT ["/usr/local/bin/scheduler_entrypoint.sh"]
```

- [ ] **Step 5: Replace `ml_pipeline/docker-compose.yml`**

```yaml
services:
  pipeline:
    build: .
    image: gica-ml-pipeline:latest
    container_name: gica-ml-pipeline
    env_file:
      - path: .env
        required: false
    volumes:
      - ./data:/app/data
      - ./outputs:/app/outputs
      - ./models_saved:/app/models_saved
      - ./feature_store:/app/feature_store
    command: python run.py

  scheduler:
    build:
      context: .
      dockerfile: Dockerfile.scheduler
    image: gica-ml-scheduler:latest
    container_name: gica-ml-scheduler
    restart: unless-stopped
    env_file:
      - path: .env
        required: false
    depends_on:
      - pipeline
    volumes:
      - ./data:/app/data
      - ./outputs:/app/outputs
      - ./models_saved:/app/models_saved
      - ./feature_store:/app/feature_store
      - ./logs:/var/log/scheduler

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

Notes:
- `env_file` with `required: false` needs Docker Compose ≥ 2.24 — check with `docker compose version`. If older, replace both `env_file` blocks with plain `env_file: .env` and create `.env` before `docker compose up`.
- Build order matters: the scheduler image is `FROM gica-ml-pipeline:latest`, so always build the full stack: `docker compose build` (builds `pipeline` first, then `scheduler`).

- [ ] **Step 6: Run tests to verify they pass**

Run: `python -m pytest tests/test_docker.py -v`
Expected: 3 passed.

- [ ] **Step 7: Validate the compose file (if Docker is available)**

Run: `docker compose config`
Expected: prints the resolved compose file with all three services; no errors.

- [ ] **Step 8: Commit**

```bash
git add ml_pipeline/scripts/scheduler_entrypoint.sh ml_pipeline/Dockerfile.scheduler ml_pipeline/docker-compose.yml tests/test_docker.py
git commit -m "feat: add Docker scheduler service with cron guard"
```

---

### Task 7: Documentation and full verification

**Files:**
- Modify: `ml_pipeline/README.md`

- [ ] **Step 1: Document the monthly automation**

Append to `ml_pipeline/README.md`:

```markdown
## Monthly automation (Oracle extraction + scheduler)

The pipeline can pull its own data from the Oracle `VENTEPROD` schema and refresh
itself on schedule. See `docs/superpowers/specs/2026-08-03-monthly-oracle-extraction-design.md`
for the full design.

### Setup

1. Copy the template and fill in the DB credentials (never commit `.env`):

   ```bash
   cp .env.example .env
   ```

2. Build and start the stack — the scheduler container stays running and runs
   extract + pipeline on the 1st of each month (self-healing if a run is missed):

   ```bash
   docker compose up --build
   ```

3. Check `logs/monthly.log` on the host for guard output.

### Manual extraction

```bash
# Incremental — pull only new rows and run the pipeline
python scripts/extract_oracle.py
python run.py --extract

# Full rebuild from 2016-01-01
python scripts/extract_oracle.py --full
python run.py --extract --full

# Validate connectivity without writing anything
python scripts/extract_oracle.py --dry-run

# Force a scheduled run now
docker compose exec scheduler python /app/scripts/monthly_job.py --force
```
```

- [ ] **Step 2: Run the full test suite**

Run: `python -m pytest tests/ -q`
Expected: all tests pass (existing suite + new extraction/scheduler/docker tests).

- [ ] **Step 3: Commit**

```bash
git add ml_pipeline/README.md
git commit -m "docs: document monthly Oracle extraction and scheduler setup"
```

---

## Self-Review Summary

**Spec coverage:** Every spec section maps to a task — extraction module (Task 3), CLI + `run.py` (Task 4), scheduler guard + marker (Task 5), Docker scheduler + compose (Task 6), `.env`/config/deps (Task 1), CSV format contract + watermark/dedupe (Task 2), README (Task 7). The 2016 start date, incremental default, daily-guard schedule, and self-healing rule are all in the Global Constraints and implemented in Tasks 2–5.

**Known limitation (flagged, not blocking):** a live-DB end-to-end run is not automatable here. Task 4's `--dry-run` is the manual connectivity check; the unit tests mock the DB connection.
