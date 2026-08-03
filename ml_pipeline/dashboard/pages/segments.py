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

    # Search by client ID
    with st.form("search_client"):
        sc1, sc2 = st.columns([3, 1])
        search_text = sc1.text_input(
            "🔍 Search by client ID", placeholder="e.g. 2205"
        )
        submitted = sc2.form_submit_button("Search")

    searched = None
    if submitted and search_text.strip():
        try:
            cid = int(search_text.strip())
        except ValueError:
            st.warning("Client ID must be a number (e.g. 2205).")
        else:
            match = df[df["client_id"] == cid]
            if match.empty:
                st.warning(f"No client found with ID {cid}.")
            else:
                searched = match

    if searched is not None:
        row = searched.iloc[0]
        st.success(f"Found client **{int(row['client_id'])}**")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Value Tier", row["value_tier"])
        m2.metric("Behavioral Cluster", row["behavioral_cluster"])
        m3.metric("RFM (R / F / M)", f"{row['recency_score']:.0f} / {row['frequency_score']:.0f} / {row['monetary_score']:.0f}")
        m4.metric("Total Revenue", f"{row['total_revenue']:,.0f} DZD")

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
    kpi2.metric("Avg Revenue", f"{filtered['total_revenue'].mean():,.0f} DZD")
    kpi3.metric("Avg Volume", f"{filtered['total_volume'].mean():.0f} T")
    kpi4.metric("Avg Invoice Count", f"{filtered['invoice_count'].mean():.0f}")

    # RFM scores — three components instead of a single composite
    st.subheader("RFM Scores")
    st.caption("Recency, Frequency and Monetary, each scored 0–100 (higher is better).")
    r1, r2, r3 = st.columns(3)
    r1.metric("Recency (R)", f"{filtered['recency_score'].mean():.1f}")
    r2.metric("Frequency (F)", f"{filtered['frequency_score'].mean():.1f}")
    r3.metric("Monetary (M)", f"{filtered['monetary_score'].mean():.1f}")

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
        "recency_score", "frequency_score", "monetary_score",
        "revenue_level", "total_revenue", "total_volume",
    ]
    display_cols = [c for c in display_cols if c in filtered.columns]
    table_df = searched[display_cols] if searched is not None else filtered[display_cols]
    st.dataframe(table_df, use_container_width=True)

    with open(seg_file, "rb") as f:
        st.download_button(
            "⬇ Download Segments CSV",
            data=f,
            file_name="client_segments_latest.csv",
            mime="text/csv",
        )
