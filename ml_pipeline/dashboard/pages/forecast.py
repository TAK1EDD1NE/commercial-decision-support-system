"""Revenue forecast dashboard page."""

import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path


OUTPUTS_DIR = Path(__file__).resolve().parents[2] / "outputs" / "forecasts"


def show():
    st.title("📈 Revenue Forecast")

    forecast_file = OUTPUTS_DIR / "revenue_forecast_latest.csv"
    if not forecast_file.exists():
        st.warning("No forecast data found. Run the pipeline first.")
        return

    df = pd.read_csv(forecast_file, parse_dates=["month"])
    st.subheader("3-Month Revenue Forecast (Total)")

    # Main forecast chart
    fig = go.Figure()
    if "actual_revenue" in df.columns and df["actual_revenue"].notna().any():
        fig.add_trace(go.Scatter(
            x=df["month"], y=df["actual_revenue"],
            mode="lines+markers", name="Actual Revenue",
            line=dict(color="blue"),
        ))
    fig.add_trace(go.Scatter(
        x=df["month"], y=df["ensemble_forecast"],
        mode="lines+markers", name="Ensemble Forecast",
        line=dict(color="green", dash="dash"),
    ))
    fig.add_trace(go.Scatter(
        x=df["month"], y=df["upper_bound"],
        mode="lines", name="Upper Bound",
        line=dict(width=0),
        showlegend=False,
    ))
    fig.add_trace(go.Scatter(
        x=df["month"], y=df["lower_bound"],
        mode="lines", name="Lower Bound",
        line=dict(width=0),
        fill="tonexty",
        fillcolor="rgba(0,100,80,0.2)",
        showlegend=False,
    ))
    fig.update_layout(
        xaxis_title="Month",
        yaxis_title="Revenue (DZD)",
        hovermode="x unified",
    )
    st.plotly_chart(fig, use_container_width=True)

    # Per-form forecasts
    st.subheader("Forecast by Delivery Form")
    form_cols = {"sac_revenue": "SAC", "vrac_revenue": "VRAC", "clinker_revenue": "CLINKER"}
    tabs = st.tabs(list(form_cols.values()))

    for tab, (key, label) in zip(tabs, form_cols.items()):
        with tab:
            form_file = OUTPUTS_DIR / f"forecast_{key}.csv"
            if form_file.exists():
                form_df = pd.read_csv(form_file, parse_dates=["month"])
                fig2 = px.line(
                    form_df, x="month", y="ensemble_forecast",
                    title=f"{label} Revenue Forecast",
                    labels={"ensemble_forecast": "Revenue", "month": "Month"},
                )
                fig2.add_scatter(
                    x=form_df["month"], y=form_df["lower_bound"],
                    mode="lines", line=dict(width=0), showlegend=False,
                )
                fig2.add_scatter(
                    x=form_df["month"], y=form_df["upper_bound"],
                    mode="lines", fill="tonexty",
                    fillcolor="rgba(0,100,80,0.2)",
                    line=dict(width=0), showlegend=False,
                )
                st.plotly_chart(fig2, use_container_width=True)
            else:
                st.info(f"No forecast available for {label}")

    # Data table
    with st.expander("📋 View Raw Data"):
        st.dataframe(df, use_container_width=True)

    # Download
    with open(forecast_file, "rb") as f:
        st.download_button(
            "⬇ Download Forecast CSV",
            data=f,
            file_name="revenue_forecast_latest.csv",
            mime="text/csv",
        )
