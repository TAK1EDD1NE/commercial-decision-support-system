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
        "revenue_level", "total_revenue", "total_volume",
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
