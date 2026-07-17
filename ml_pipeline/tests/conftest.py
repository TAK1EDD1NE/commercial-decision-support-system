"""Shared test fixtures and sample data for all tests."""

import pandas as pd
import pytest


@pytest.fixture
def sample_clients() -> pd.DataFrame:
    return pd.DataFrame({
        "client_id": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
        "code": [f"C{i:03d}" for i in range(1, 11)],
        "nature": ["01", "02", "02", "01", "01", "03", "02", "01", "03", "02"],
        "secteur_activite": [21, 21, 24, 22, 21, 22, 21, 24, 21, 22],
        "date_creation": pd.to_datetime([
            "2020-01-15", "2019-06-01", "2021-03-10", "2022-01-01",
            "2020-06-15", "2021-11-01", "2019-12-01", "2022-03-15",
            "2020-09-01", "2021-01-10",
        ]),
        "solde_terme": [0.0, 15000.0, 0.0, 0.0, 5000.0, 0.0, 2000.0, 0.0, 0.0, 1000.0],
        "solde_avance": [0.0, 0.0, 5000.0, 0.0, 0.0, 3000.0, 0.0, 0.0, 1000.0, 0.0],
        "blocked": [0, 0, 1, 0, 0, 0, 0, 1, 0, 0],
        "exonhored": [0, 1, 0, 0, 1, 0, 1, 0, 0, 0],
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
        "montant": [95000, 114000, 76000, 142000, 47500, 66500],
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
