"""Discount recommendations dashboard page."""

import pandas as pd
import streamlit as st
import plotly.express as px
from pathlib import Path


OUTPUTS_DIR = Path(__file__).resolve().parents[2] / "outputs" / "discounts"


def show():
    st.title("💰 Recommandations de remises")

    disc_file = OUTPUTS_DIR / "discount_recs_latest.csv"
    if not disc_file.exists():
        st.warning("Aucune donnée de remise trouvée. Exécutez le pipeline d'abord.")
        return

    df = pd.read_csv(disc_file)

    # Defensive column handling for schema drift
    if "recommended_discount_pct" not in df.columns:
        if "recommended_discount" in df.columns:
            df["recommended_discount_pct"] = df["recommended_discount"] * 100
        else:
            st.warning("Les données de remise ne contiennent pas les colonnes requises.")
            return
    elif df["recommended_discount_pct"].isna().any() and "recommended_discount" in df.columns:
        df["recommended_discount_pct"] = df["recommended_discount_pct"].fillna(
            df["recommended_discount"] * 100
        )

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
        m2.metric("Remise recommandée", f"{row['recommended_discount_pct']:.1f}%")
        m3.metric("Remise min", f"{row['min_discount']:.1f}%")
        m4.metric("Remise max", f"{row['max_discount']:.1f}%")

    # Summary metrics
    col1, col2, col3 = st.columns(3)
    col1.metric("Clients avec recommandations", len(df))
    col2.metric("Remise moyenne recommandée", f"{df['recommended_discount_pct'].mean():.1f}%")
    col3.metric("Min / Max", f"{df['recommended_discount_pct'].min():.1f}% / {df['recommended_discount_pct'].max():.1f}%")

    # Filter by tier
    if "value_tier" in df.columns:
        tiers = ["Tous"] + sorted(df["value_tier"].unique().tolist())
        selected = st.selectbox("Filtrer par catégorie de valeur", tiers)
        filtered = df if selected == "Tous" else df[df["value_tier"] == selected]
    else:
        filtered = df

    # Distribution chart
    st.subheader("Répartition des remises")
    fig = px.histogram(
        filtered, x="recommended_discount_pct", nbins=20,
        title="Remises recommandées",
        labels={"recommended_discount_pct": "Remise (%)"},
    )
    st.plotly_chart(fig, use_container_width=True)

    # Per-tier box plot
    if "value_tier" in filtered.columns:
        st.subheader("Remise par catégorie de valeur")
        fig2 = px.box(
            filtered, x="value_tier", y="recommended_discount_pct",
            title="Fourchette de remise par catégorie de client",
            labels={"recommended_discount_pct": "Remise (%)", "value_tier": "Catégorie de valeur"},
            category_orders={"value_tier": ["Platinum", "Gold", "Silver", "Bronze"]},
        )
        st.plotly_chart(fig2, use_container_width=True)

    # Detail table
    st.subheader("Recommandations de remises par client")
    display_cols = ["client_id", "value_tier", "recommended_discount_pct", "min_discount", "max_discount"]
    display_cols = [c for c in display_cols if c in filtered.columns]
    table_df = searched[display_cols] if searched is not None else filtered[display_cols]
    st.dataframe(table_df, use_container_width=True)

    with open(disc_file, "rb") as f:
        st.download_button(
            "⬇ Télécharger le CSV des recommandations",
            data=f,
            file_name="discount_recs_latest.csv",
            mime="text/csv",
        )