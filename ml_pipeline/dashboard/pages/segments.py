"""Client segmentation dashboard page."""

import pandas as pd
import streamlit as st
import plotly.express as px
from pathlib import Path


OUTPUTS_DIR = Path(__file__).resolve().parents[2] / "outputs" / "segments"


def show():
    st.title("👥 Segmentation clients")

    seg_file = OUTPUTS_DIR / "client_segments_latest.csv"
    if not seg_file.exists():
        st.warning("Aucune donnée de segmentation trouvée. Exécutez le pipeline d'abord.")
        return

    df = pd.read_csv(seg_file)

    # Search by client ID
    with st.form("search_client"):
        sc1, sc2 = st.columns([3, 1])
        search_text = sc1.text_input(
            "🔍 Recherche par ID client", placeholder="ex. 2205"
        )
        submitted = sc2.form_submit_button("Rechercher")

    searched = None
    if submitted and search_text.strip():
        try:
            cid = int(search_text.strip())
        except ValueError:
            st.warning("L'ID client doit être un nombre (ex. 2205).")
        else:
            match = df[df["client_id"] == cid]
            if match.empty:
                st.warning(f"Aucun client trouvé avec l'ID {cid}.")
            else:
                searched = match

    if searched is not None:
        row = searched.iloc[0]
        st.success(f"Client **{int(row['client_id'])}** trouvé")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Catégorie de valeur", row["value_tier"])
        m2.metric("Cluster comportemental", row["behavioral_cluster"])
        m3.metric("RFM (R / F / M)", f"{row['recency_score']:.0f} / {row['frequency_score']:.0f} / {row['monetary_score']:.0f}")
        m4.metric("Revenu total", f"{row['total_revenue']:,.0f} DZD")

    # Filters
    col1, col2 = st.columns(2)
    with col1:
        tiers = ["Tous"] + sorted(df["value_tier"].unique().tolist())
        selected_tier = st.selectbox("Filtrer par catégorie de valeur", tiers)
    with col2:
        clusters = ["Tous"] + sorted(df["behavioral_cluster"].unique().tolist())
        selected_cluster = st.selectbox("Filtrer par cluster comportemental", clusters)

    filtered = df.copy()
    if selected_tier != "Tous":
        filtered = filtered[filtered["value_tier"] == selected_tier]
    if selected_cluster != "Tous":
        filtered = filtered[filtered["behavioral_cluster"] == selected_cluster]

    # KPI cards
    kpi1, kpi2, kpi3, kpi4 = st.columns(4)
    kpi1.metric("Total clients", len(filtered))
    kpi2.metric("Revenu moyen", f"{filtered['total_revenue'].mean():,.0f} DZD")
    kpi3.metric("Volume moyen", f"{filtered['total_volume'].mean():.0f} T")
    kpi4.metric("Nb de factures moyen", f"{filtered['invoice_count'].mean():.0f}")

    # RFM scores — three components instead of a single composite
    st.subheader("Scores RFM")
    st.caption("Récence, Fréquence et Valeur monétaire, chacune notée de 0 à 100 (plus c'est élevé, mieux c'est).")
    r1, r2, r3 = st.columns(3)
    r1.metric("Récence (R)", f"{filtered['recency_score'].mean():.1f}")
    r2.metric("Fréquence (F)", f"{filtered['frequency_score'].mean():.1f}")
    r3.metric("Valeur monétaire (M)", f"{filtered['monetary_score'].mean():.1f}")

    # Tier distribution
    st.subheader("Répartition par catégorie de valeur")
    tier_counts = df["value_tier"].value_counts().reset_index()
    tier_counts.columns = ["Catégorie", "Nombre"]
    fig1 = px.pie(tier_counts, values="Nombre", names="Catégorie", title="Catégories de valeur des clients")
    st.plotly_chart(fig1, use_container_width=True)

    # Cluster distribution
    st.subheader("Répartition par cluster comportemental")
    cluster_counts = df["behavioral_cluster"].value_counts().reset_index()
    cluster_counts.columns = ["Cluster", "Nombre"]
    fig2 = px.bar(cluster_counts, x="Cluster", y="Nombre", title="Clusters comportementaux")
    st.plotly_chart(fig2, use_container_width=True)

    # Client table
    st.subheader("Détails des clients")
    display_cols = [
        "client_id", "value_tier", "behavioral_cluster", "rfm_score",
        "recency_score", "frequency_score", "monetary_score",
        "revenue_level", "total_revenue", "total_volume",
    ]
    display_cols = [c for c in display_cols if c in filtered.columns]
    table_df = searched[display_cols] if searched is not None else filtered[display_cols]
    st.dataframe(table_df, use_container_width=True)

    with open(seg_file, "rb") as f:
        st.download_button(
            "⬇ Télécharger le CSV des segments",
            data=f,
            file_name="client_segments_latest.csv",
            mime="text/csv",
        )
