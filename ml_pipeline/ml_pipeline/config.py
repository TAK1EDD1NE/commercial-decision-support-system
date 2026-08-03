"""Paths, constants, and column mappings for the ML pipeline."""

from pathlib import Path

# Date format used across the pipeline
DATE_FORMAT = "%Y-%m-%d %H:%M:%S.%f"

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

PROJETS_COLUMNS = {
    "PROJET_ID": "projet_id",
    "CLIENT_ID": "client_id",
    "SEGMENT_ACTIVITE": "segment_activite",
    "WILAYA": "wilaya",
    "DATE_CREATION": "date_creation",
    "DATE_DEBUT": "date_debut",
    "DATE_FIN": "date_fin",
    "DELAIS": "delaid",
    "MONTANT": "montant",
    "BESOIN_EXPRIME": "besoin_exprime",
    "BESOIN_ACCORDE": "besoin_accorde",
    "TOT_QT_PROGRAMMEE": "tot_qt_programmee",
    "TOT_QT_LIVREE": "tot_qt_livree",
    "BESOIN_EXPRIME_CLINKER": "besoin_exprime_clinker",
    "BESOIN_ACCORDE_CLINKER": "besoin_accorde_clinker",
    "TOT_QT_PROGRAMMEE_CLINKER": "tot_qt_programmee_clinker",
    "TOT_QT_LIVREE_CLINKER": "tot_qt_livree_clinker",
    "RISTOURNE": "ristourne",
    "BLOQUED": "bloqued",
    "VALIDE": "valide",
}

ALL_COLUMN_MAPS = {
    "clients": CLIENTS_COLUMNS,
    "commandes": COMMANDES_COLUMNS,
    "factures": FACTURES_COLUMNS,
    "projets": PROJETS_COLUMNS,
}

# Date columns per table
DATE_COLUMNS = {
    "clients": ["date_creation"],
    "commandes": ["date_commande"],
    "factures": ["date_facture"],
    "projets": ["date_creation", "date_debut", "date_fin"],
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

# Oracle extraction start date (full / backfill mode)
EXTRACT_START_DATE = "2016-01-01"

# Default discount bounds (learned from data, fallback)
DEFAULT_MIN_DISCOUNT = 0.0
DEFAULT_MAX_DISCOUNT = 0.15

# Ensure output directories exist
for _dir in [FEATURE_STORE_DIR, OUTPUTS_DIR / "forecasts", OUTPUTS_DIR / "segments", OUTPUTS_DIR / "discounts", MODELS_DIR]:
    _dir.mkdir(parents=True, exist_ok=True)
