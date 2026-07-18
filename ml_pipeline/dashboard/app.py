"""Main Streamlit app — navigation and landing page."""

import streamlit as st

st.set_page_config(
    page_title="GICA — Commercial AI Pipeline",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.sidebar.title("📊 GICA ML Pipeline")
st.sidebar.markdown("Commercial decision support system")
st.sidebar.markdown("---")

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
    ### System Overview

    This dashboard provides the commercial team with three analytical views:

    1. **📈 Revenue Forecast** — 3-month revenue prediction by delivery form (SAC, VRAC, CLINKER)
        with confidence intervals and trend analysis

    2. **👥 Client Segments** — Value-tier classification (Platinum → Bronze) combined with
        behavioral clusters from unsupervised learning

    3. **💰 Discount Recommendations** — Per-client discount rate recommendations based on
        historical patterns, client profile, and market demand context

    ---
    **Pipeline Status:** Use the sidebar to navigate between views.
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
