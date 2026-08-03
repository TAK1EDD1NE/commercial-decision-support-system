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

    # Defensive column handling for schema drift
    if "recommended_discount_pct" not in df.columns:
        if "recommended_discount" in df.columns:
            df["recommended_discount_pct"] = df["recommended_discount"] * 100
        else:
            st.warning("Discount data is missing required columns.")
            return
    elif df["recommended_discount_pct"].isna().any() and "recommended_discount" in df.columns:
        df["recommended_discount_pct"] = df["recommended_discount_pct"].fillna(
            df["recommended_discount"] * 100
        )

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
        m2.metric("Recommended Discount", f"{row['recommended_discount_pct']:.1f}%")
        m3.metric("Min Discount", f"{row['min_discount']:.1f}%")
        m4.metric("Max Discount", f"{row['max_discount']:.1f}%")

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
    table_df = searched[display_cols] if searched is not None else filtered[display_cols]
    st.dataframe(table_df, use_container_width=True)

    with open(disc_file, "rb") as f:
        st.download_button(
            "⬇ Download Recommendations CSV",
            data=f,
            file_name="discount_recs_latest.csv",
            mime="text/csv",
        )
