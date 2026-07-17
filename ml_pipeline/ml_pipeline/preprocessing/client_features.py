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
