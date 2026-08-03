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

# Upper bound for every incremental pull: the start of the current month.
# Each run therefore ingests only completed months ("data of the last month"),
# never the partial current month. E.g. on Aug 3 a pull covers ... <= Jul 31.
MAX_DATE_SQL = "TRUNC(SYSDATE, 'MM')"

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
WHERE  DATE_CREATION >= :watermark AND DATE_CREATION < TRUNC(SYSDATE, 'MM')""",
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
WHERE  DATE_CREATION >= :watermark AND DATE_CREATION < TRUNC(SYSDATE, 'MM')""",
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
WHERE  DATE_COMMANDE >= :watermark AND DATE_COMMANDE < TRUNC(SYSDATE, 'MM')""",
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
WHERE  DATE_FACTURE >= :watermark AND DATE_FACTURE < TRUNC(SYSDATE, 'MM')""",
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
WHERE  DU >= :watermark AND DU < TRUNC(SYSDATE, 'MM')""",
    },
    "remises": {
        "incremental": True,
        "pk": "REMISE_ID_PK",
        "csv_date_col": "DU",
        "csv_date_cols": ["DU", "AU"],
        "sql": """
SELECT REMISE_ID_PK, PRODUIT_FK, SECTEUR_ACTIVITE_FK, DU, AU, POURCENT, ORDRE, VALIDE
FROM   VENTEPROD.REMISES
WHERE  DU >= :watermark AND DU < TRUNC(SYSDATE, 'MM')""",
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
WHERE  DATE_CACULE >= :watermark AND DATE_CACULE < TRUNC(SYSDATE, 'MM')""",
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
WHERE  rr.DATE_CACULE >= :watermark AND rr.DATE_CACULE < TRUNC(SYSDATE, 'MM')""",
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
WHERE  rr.DATE_CACULE >= :watermark AND rr.DATE_CACULE < TRUNC(SYSDATE, 'MM')""",
    },
    "bonus": {
        "incremental": True,
        "pk": "RIST_REMISE_BONUS_PK",
        "csv_date_col": "DATE_CACULE",
        "csv_date_cols": ["DATE_CACULE"],
        "sql": """
SELECT RIST_REMISE_BONUS_PK, ANNEE, MOIS, DATE_CACULE, SEUIL, TAUX, VALIDE
FROM   VENTEPROD.BONUS_REMISE_BONUS
WHERE  DATE_CACULE >= :watermark AND DATE_CACULE < TRUNC(SYSDATE, 'MM')""",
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
WHERE  brb.DATE_CACULE >= :watermark AND brb.DATE_CACULE < TRUNC(SYSDATE, 'MM')""",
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
