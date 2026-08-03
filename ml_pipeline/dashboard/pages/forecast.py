"""Revenue forecast dashboard page."""

import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path


OUTPUTS_DIR = Path(__file__).resolve().parents[2] / "outputs" / "forecasts"


def show():
    st.title("📈 Prévision des revenus")

    forecast_file = OUTPUTS_DIR / "revenue_forecast_latest.csv"
    if not forecast_file.exists():
        st.warning("Aucune donnée de prévision trouvée. Exécutez le pipeline d'abord.")
        return

    df = pd.read_csv(forecast_file, parse_dates=["month"])
    st.subheader("Prévision des revenus sur 3 mois (Total)")

    # Main forecast chart
    fig = go.Figure()
    if "actual_revenue" in df.columns and df["actual_revenue"].notna().any():
        fig.add_trace(go.Scatter(
            x=df["month"], y=df["actual_revenue"],
            mode="lines+markers", name="Revenu réel",
            line=dict(color="blue"),
        ))
    fig.add_trace(go.Scatter(
        x=df["month"], y=df["ensemble_forecast"],
        mode="lines+markers", name="Prévision de l'ensemble",
        line=dict(color="green", dash="dash"),
    ))
    fig.add_trace(go.Scatter(
        x=df["month"], y=df["upper_bound"],
        mode="lines", name="Borne supérieure",
        line=dict(width=0),
        showlegend=False,
    ))
    fig.add_trace(go.Scatter(
        x=df["month"], y=df["lower_bound"],
        mode="lines", name="Borne inférieure",
        line=dict(width=0),
        fill="tonexty",
        fillcolor="rgba(0,100,80,0.2)",
        showlegend=False,
    ))
    fig.update_layout(
        xaxis_title="Mois",
        yaxis_title="Revenu (DZD)",
        hovermode="x unified",
    )
    st.plotly_chart(fig, use_container_width=True)

    # Per-form forecasts
    st.subheader("Prévision par forme de livraison")
    form_cols = {"sac_revenue": "SAC", "vrac_revenue": "VRAC", "clinker_revenue": "CLINKER"}
    tabs = st.tabs(list(form_cols.values()))

    for tab, (key, label) in zip(tabs, form_cols.items()):
        with tab:
            form_file = OUTPUTS_DIR / f"forecast_{key}.csv"
            if form_file.exists():
                form_df = pd.read_csv(form_file, parse_dates=["month"])
                fig2 = px.line(
                    form_df, x="month", y="ensemble_forecast",
                    title=f"Prévision des revenus {label}",
                    labels={"ensemble_forecast": "Revenu", "month": "Mois"},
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
                st.info(f"Pas de prévision disponible pour {label}")

    # Data table
    with st.expander("📋 Voir les données brutes"):
        st.dataframe(df, use_container_width=True)

    # Download
    with open(forecast_file, "rb") as f:
        st.download_button(
            "⬇ Télécharger le CSV des prévisions",
            data=f,
            file_name="revenue_forecast_latest.csv",
            mime="text/csv",
        )
