"""Main Streamlit app — navigation and landing page."""

import streamlit as st

st.set_page_config(
    page_title="GICA — Commercial AI Pipeline",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Navigation
page = st.sidebar.radio(
    "Navigation",
    ["Overview", "Revenue Forecast", "Client Segments", "Discount Recommendations"],
)

st.sidebar.markdown("---")
st.sidebar.markdown("**Last run data**")
st.sidebar.caption("Check outputs/ for latest run timestamps")

if page == "Overview":
    st.title("🏭 GICA Cement — Commercial AI Dashboard")
    st.markdown("""
    ### 📖 How to Use This Website

    This dashboard is split into four pages, all reachable from the sidebar:

    1. **📈 Revenue Forecast** — the 3-month revenue outlook by delivery form
       (SAC, VRAC, CLINKER) with confidence bands around the ensemble model's
       prediction. Use the tabs to switch between delivery forms, expand
       **View Raw Data** for the full table, and use **Download Forecast CSV**
       to export the numbers.

    2. **👥 Client Segments** — how the client base is split into value tiers
       (Platinum → Bronze) and behavioral clusters. Filter by tier or cluster to
       explore a subset, and read the KPI cards for the headline figures.

    3. **💰 Discount Recommendations** — the suggested discount rate per client
       together with the allowed range. Filter by value tier and use the charts
       to see how recommendations are spread across the client base.

    4. **Overview** — this page.

    Every data page ends with a **Download** button to export the underlying CSV,
    so the numbers can be reused outside the dashboard.

    ---

    ### 🛠 Methodology

    This dashboard is the last step of a six-stage machine-learning pipeline that
    turns raw commercial data into the three analytical views above:

    1. **Data collection** — commercial records (clients, orders, invoices,
       projects) are extracted from GICA's Oracle database on a schedule.
       Incremental extraction pulls only new rows; a full backfill is available
       when starting fresh.

    2. **Cleaning** — missing values are filled and outliers are capped, with a
       data-quality report produced for each run.

    3. **Feature engineering** — the cleaned tables are aggregated into a feature
       store: per-client profiles, discount history, and monthly time-series.

    4. **Revenue forecast** — a **Prophet** model (trend + seasonality) is blended
       with an **XGBoost** regressor in an adaptive ensemble that predicts three
       months of revenue ahead, per delivery form, with confidence intervals.

    5. **Client segmentation** — clients are scored with **RFM** (recency,
       frequency, monetary) into value tiers (Platinum → Bronze), then grouped
       into behavioral clusters with **K-Means**.

    6. **Discount recommendation** — a two-stage model (**XGBoost** regressor plus
       bound-constrained optimization) suggests a discount rate per client,
       constrained to realistic bounds per tier.

    The results of each stage are written to `outputs/` and served to this
    website, which is why the dashboard always reflects the latest pipeline run.
    """)
elif page == "Revenue Forecast":
    import dashboard.pages.forecast as forecast_page
    forecast_page.show()
elif page == "Client Segments":
    import dashboard.pages.segments as segments_page
    segments_page.show()
elif page == "Discount Recommendations":
    import dashboard.pages.discounts as discounts_page
    discounts_page.show()
