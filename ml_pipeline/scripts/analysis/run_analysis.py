"""
Data Analysis Script — GICA Cement Commercial Data

Run from the project root:
    PYTHONPATH=ml_pipeline python ml_pipeline/scripts/analysis/run_analysis.py

Generates charts and CSV summaries into ml_pipeline/outputs/analysis/
"""

from __future__ import annotations

import os
import sys
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # non-interactive backend for saving figures
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd

# ── Ensure the package is importable ──────────────────────────────────────────
PACKAGE_ROOT = Path(__file__).resolve().parents[2]  # ml_pipeline/
sys.path.insert(0, str(PACKAGE_ROOT.parent))          # gica-internship/

from ml_pipeline.config import DATA_DIR, DATE_FORMAT
from ml_pipeline.preprocessing.loader import load_all_csvs, filter_invoices
from ml_pipeline.preprocessing.cleaning import clean_and_report

# ── Output directory ──────────────────────────────────────────────────────────
OUTPUT = PACKAGE_ROOT / "outputs" / "analysis"
OUTPUT.mkdir(parents=True, exist_ok=True)
(OUTPUT / "charts").mkdir(exist_ok=True)
(OUTPUT / "tables").mkdir(exist_ok=True)

# ── Plotting style ────────────────────────────────────────────────────────────
plt.rcParams.update({
    "figure.dpi": 120,
    "figure.figsize": (10, 5),
    "axes.titlesize": 11,
    "axes.labelsize": 10,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "legend.fontsize": 9,
    "font.family": "sans-serif",
})


# ══════════════════════════════════════════════════════════════════════════════
#  HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def save_csv(df: pd.DataFrame, name: str) -> None:
    """Write a DataFrame to the analysis tables folder."""
    path = OUTPUT / "tables" / f"{name}.csv"
    df.to_csv(path, index=False)
    print(f"  > {path.name}  ({len(df):,} rows)")


def save_fig(fig: plt.Figure, name: str) -> None:
    """Save a matplotlib figure and close it."""
    path = OUTPUT / "charts" / f"{name}.png"
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print(f"  > {path.name}")


def fmt(x: float) -> str:
    """Format large numbers compactly (e.g. 1.5M, 234K)."""
    if abs(x) >= 1e9:
        return f"{x/1e9:.2f}B"
    elif abs(x) >= 1e6:
        return f"{x/1e6:.1f}M"
    elif abs(x) >= 1e3:
        return f"{x/1e3:.0f}K"
    return f"{x:.0f}"


SEP = "=" * 70
SUB_SEP = "-" * 50

def section(title: str) -> None:
    """Print a marked section header."""
    print(f"\n{SEP}")
    print(f"      {title}")
    print(SEP)


# ══════════════════════════════════════════════════════════════════════════════
#  1.  TABLE OVERVIEW
# ══════════════════════════════════════════════════════════════════════════════

def table_overview(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Build a one-row-per-table summary: row count, column count, memory."""
    section("1.  TABLE OVERVIEW")

    rows = []
    for name, df in tables.items():
        rows.append({
            "table": name,
            "rows": len(df),
            "columns": df.shape[1],
            "memory_mb": df.memory_usage(deep=True).sum() / 1024 ** 2,
        })
    summary = pd.DataFrame(rows).sort_values("rows", ascending=False).reset_index(drop=True)
    save_csv(summary, "01_table_overview")
    print(summary.to_string(index=False))
    return summary


# ══════════════════════════════════════════════════════════════════════════════
#  2.  COLUMN PROFILES
# ══════════════════════════════════════════════════════════════════════════════

def column_profiles(tables: dict[str, pd.DataFrame]) -> None:
    """For every main table, show dtype, null count, unique count, sample values."""
    section("2.  COLUMN PROFILES")

    target_tables = ["clients", "factures", "commandes", "projets", "produits"]
    for name in target_tables:
        df = tables.get(name)
        if df is None or df.empty:
            continue
        rows = []
        for col in df.columns:
            non_null = df[col].dropna()
            rows.append({
                "column": col,
                "dtype": str(df[col].dtype),
                "nulls": int(df[col].isna().sum()),
                "null_pct": round(df[col].isna().mean() * 100, 1),
                "unique": int(df[col].nunique()),
                "sample_values": str(non_null.head(3).tolist())[:120],
            })
        prof = pd.DataFrame(rows).sort_values("nulls", ascending=False)
        save_csv(prof, f"02_profile_{name}")
        print(f"\n  {name}:")
        print(prof[["column", "dtype", "nulls", "null_pct", "unique"]].to_string(index=False))


# ══════════════════════════════════════════════════════════════════════════════
#  3.  MISSING VALUE MATRIX
# ══════════════════════════════════════════════════════════════════════════════

def missing_value_analysis(tables: dict[str, pd.DataFrame]) -> None:
    """Flatten missing-value counts across all tables into one CSV."""
    section("3.  MISSING VALUE ANALYSIS")

    rows = []
    for name, df in tables.items():
        for col in df.columns:
            n = int(df[col].isna().sum())
            if n > 0:
                rows.append({
                    "table": name,
                    "column": col,
                    "nulls": n,
                    "null_pct": round(n / len(df) * 100, 1),
                    "total_rows": len(df),
                })
    if not rows:
        print("  (no missing values in any table)")
        return
    mf = pd.DataFrame(rows).sort_values(["nulls", "null_pct"], ascending=False)
    save_csv(mf, "03_missing_values")

    # Print the top-20 worst offenders
    print(f"\n  Top-20 columns by missing-value count:")
    print(mf.head(20).to_string(index=False))


# ══════════════════════════════════════════════════════════════════════════════
#  4.  NUMERIC DISTRIBUTIONS
# ══════════════════════════════════════════════════════════════════════════════

def numeric_distributions(tables: dict[str, pd.DataFrame]) -> None:
    """For key numeric columns: describe + histogram with outlier annotation."""
    section("4.  NUMERIC DISTRIBUTIONS")

    targets: list[tuple[str, list[str]]] = [
        ("factures", ["montant", "montant_ttc", "montant_tva", "montant_remise", "pu"]),
        ("clients", ["solde_terme", "solde_avance"]),
        ("projets", ["MONTANT", "BESOIN_ACCORDE", "TOT_QT_PROGRAMMEE", "TOT_QT_LIVREE"]),
        ("commandes", ["qt_sac", "qt_vrac", "qt_clinker"]),
    ]

    for table_name, cols in targets:
        df = tables.get(table_name)
        if df is None or df.empty:
            continue
        # Only keep columns that actually exist in the dataframe
        cols = [c for c in cols if c in df.columns]
        if not cols:
            continue
        stats = df[cols].describe(percentiles=[0.5, 0.75, 0.9, 0.95, 0.99]).T
        stats["skew"] = df[cols].skew()
        stats["nulls"] = df[cols].isna().sum()
        save_csv(stats.reset_index().rename(columns={"index": "column"}),
                 f"04_stats_{table_name}")

        # ── Histograms ─────────────────────────────────────────────────
        fig, axes = plt.subplots(2, (len(cols) + 1) // 2, figsize=(12, 6))
        axes = axes.flatten()
        for ax, col in zip(axes, cols):
            vals = df[col].dropna()
            if vals.empty:
                ax.set_title(f"{col} (no data)")
                continue
            p99 = vals.quantile(0.99)
            vals.plot.hist(ax=ax, bins=80, color="steelblue", edgecolor="none")
            ax.axvline(p99, color="crimson", ls="--", lw=1, label=f"P99={fmt(p99)}")
            ax.set_title(f"{table_name}.{col}")
            ax.set_ylabel("")
            ax.legend(fontsize=7)
            # Switch to log scale for highly skewed columns
            if vals.max() / (vals.median() + 1) > 100:
                ax.set_xscale("symlog")

        # Hide unused subplot slots
        for ax in axes[len(cols):]:
            ax.set_visible(False)

        fig.suptitle(f"{table_name} — Numeric Distributions", fontsize=12, y=1.01)
        fig.tight_layout()
        save_fig(fig, f"04_hist_{table_name}")


# ══════════════════════════════════════════════════════════════════════════════
#  5.  REVENUE ANALYSIS
# ══════════════════════════════════════════════════════════════════════════════

def revenue_analysis(factures: pd.DataFrame) -> None:
    """Break down revenue by delivery form, payment mode, and time."""
    section("5.  REVENUE ANALYSIS")
    df = factures.copy()
    total_rev = df["montant_ttc"].sum()
    n = len(df)
    print(f"  Total revenue: {fmt(total_rev)} DZD  ({n:,} invoices)")

    # ── By delivery form ──────────────────────────────────────────────
    forms: list[tuple[str, str]] = [
        ("sac", "qt_sac"), ("vrac", "qt_vrac"), ("clinker", "qt_clinker"),
    ]
    rev_rows = []
    for label, col in forms:
        mask = df[col] > 0
        rev_rows.append({
            "form": label.upper(),
            "invoices": int(mask.sum()),
            "invoice_pct": round(mask.mean() * 100, 1),
            "revenue_dzd": round(df.loc[mask, "montant_ttc"].sum(), 2),
        })
    # None form (no quantity recorded)
    none_mask = (df[["qt_sac", "qt_vrac", "qt_clinker"]] == 0).all(axis=1)
    rev_rows.append({
        "form": "NONE",
        "invoices": int(none_mask.sum()),
        "invoice_pct": round(none_mask.mean() * 100, 1),
        "revenue_dzd": round(df.loc[none_mask, "montant_ttc"].sum(), 2),
    })
    rev_df = pd.DataFrame(rev_rows).sort_values("revenue_dzd", ascending=False)
    rev_df["revenue_pct"] = round(rev_df["revenue_dzd"] / total_rev * 100, 1)
    save_csv(rev_df, "05_revenue_by_form")
    print(f"\n  Revenue by delivery form:\n{rev_df.to_string(index=False)}")

    # ── By payment mode ───────────────────────────────────────────────
    if "mode_paiement" in df.columns:
        pm = df.groupby("mode_paiement").agg(
            invoices=("facture_id", "count"),
            revenue=("montant_ttc", "sum"),
            avg_amount=("montant_ttc", "mean"),
        ).reset_index().sort_values("revenue", ascending=False)
        pm["revenue_pct"] = round(pm["revenue"] / total_rev * 100, 1)
        save_csv(pm, "05_revenue_by_payment")
        print(f"\n  Revenue by payment mode:\n{pm.to_string(index=False)}")

    # ── Top clients ───────────────────────────────────────────────────
    top = df.groupby("client_id")["montant_ttc"].agg(["sum", "mean", "count"])
    top.columns = ["total_revenue", "avg_invoice", "invoice_count"]
    top = top.sort_values("total_revenue", ascending=False).reset_index()
    top["revenue_pct"] = round(top["total_revenue"] / total_rev * 100, 2)
    top["cumulative_pct"] = top["revenue_pct"].cumsum()
    save_csv(top.head(50), "05_top50_clients")
    print(f"\n  Top-10 clients represent {top.head(10)['revenue_pct'].sum():.1f}% of revenue")

    # ── Revenue concentration curve (bar + cumulative line) ───────────
    fig, ax1 = plt.subplots()
    x = range(1, min(101, len(top) + 1))
    top100 = top.head(100)
    ax1.bar(x, top100["total_revenue"], width=0.7, color="steelblue", alpha=0.7)
    ax1.set_ylabel("Revenue (DZD)", fontsize=9)
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: fmt(v)))

    ax2 = ax1.twinx()
    ax2.plot(x, top100["cumulative_pct"].values[:len(x)], "crimson", lw=2, marker=".")
    ax2.set_ylabel("Cumulative % of total", fontsize=9)
    ax2.set_ylim(0, 105)
    ax2.axhline(80, color="gray", ls=":", lw=0.8)

    ax1.set_title("Top 100 Clients — Revenue Concentration")
    ax1.set_xlabel("Client rank")
    fig.tight_layout()
    save_fig(fig, "05_revenue_concentration")


# ══════════════════════════════════════════════════════════════════════════════
#  6.  TEMPORAL ANALYSIS
# ══════════════════════════════════════════════════════════════════════════════

def temporal_analysis(factures: pd.DataFrame) -> None:
    """Revenue trend by month and year; seasonality patterns."""
    section("6.  TEMPORAL ANALYSIS")

    df = factures.copy()
    if "date_facture" not in df.columns or df["date_facture"].isna().all():
        print("  (no valid invoice dates)")
        return

    df = df.dropna(subset=["date_facture"]).copy()
    df["year"] = df["date_facture"].dt.year
    df["month"] = df["date_facture"].dt.month
    df["ym"] = df["date_facture"].dt.to_period("M")

    # ── Yearly revenue ────────────────────────────────────────────────
    yearly = df.groupby("year").agg(
        revenue=("montant_ttc", "sum"),
        invoices=("facture_id", "count"),
        clients=("client_id", "nunique"),
    ).reset_index()
    save_csv(yearly, "06_revenue_yearly")

    # ── Monthly revenue ───────────────────────────────────────────────
    monthly = df.groupby("ym").agg(
        revenue=("montant_ttc", "sum"),
        invoices=("facture_id", "count"),
    ).reset_index()
    monthly["ym_str"] = monthly["ym"].astype(str)
    save_csv(monthly, "06_revenue_monthly")

    # ── Monthly bar chart ─────────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(14, 4))
    monthly_plot = monthly.tail(36)  # last 3 years
    ax.bar(range(len(monthly_plot)), monthly_plot["revenue"] / 1e6,
           color="steelblue", width=0.8)
    ax.set_xticks(range(len(monthly_plot)))
    ax.set_xticklabels(monthly_plot["ym_str"], rotation=45, ha="right", fontsize=6)
    ax.set_ylabel("Revenue (Millions DZD)")
    ax.set_title("Monthly Revenue (Last 36 Months)")
    fig.tight_layout()
    save_fig(fig, "06_monthly_revenue")

    # ── Seasonality boxplot ───────────────────────────────────────────
    monthly["month_num"] = monthly["ym_str"].str[-2:].str.lstrip("0").str.zfill(2).astype(int)
    fig, ax = plt.subplots()
    df["month_name"] = df["date_facture"].dt.month_name()
    month_order = ["January", "February", "March", "April", "May", "June",
                   "July", "August", "September", "October", "November", "December"]
    df_box = df[df["year"] >= df["year"].max() - 4]  # last 5 years
    data_by_month = [df_box.loc[df_box["month"] == i + 1, "montant_ttc"] / 1e6
                     for i in range(12)]
    bp = ax.boxplot(data_by_month, patch_artist=True, widths=0.6)
    for patch in bp["boxes"]:
        patch.set_facecolor("steelblue")
        patch.set_alpha(0.5)
    ax.set_xticklabels([m[:3] for m in month_order], rotation=30)
    ax.set_ylabel("Revenue (Million DZD)")
    ax.set_title("Monthly Seasonality — Revenue Distribution (last 5 years)")
    # Trim extreme outliers from view for readability
    ax.set_ylim(0, df_box["montant_ttc"].quantile(0.95) / 1e6 * 1.5)
    fig.tight_layout()
    save_fig(fig, "06_seasonality")


# ══════════════════════════════════════════════════════════════════════════════
#  7.  CLIENT ANALYSIS
# ══════════════════════════════════════════════════════════════════════════════

def client_analysis(clients: pd.DataFrame, factures: pd.DataFrame) -> None:
    """Client demographics, status flags, balance indicators."""
    section("7.  CLIENT ANALYSIS")

    # ── Status flags ──────────────────────────────────────────────────
    flags = []
    for col, label in [("blocked", "Blocked"), ("exonhored", "Exonhored")]:
        if col in clients.columns:
            cnt = int(clients[col].sum())
            flags.append({"status": label, "count": cnt, "pct": round(cnt / len(clients) * 100, 2)})
    flag_df = pd.DataFrame(flags)
    save_csv(flag_df, "07_client_status")
    print(f"\n  Client status flags:\n{flag_df.to_string(index=False)}")

    # ── Nature distribution ───────────────────────────────────────────
    if "nature" in clients.columns:
        nat = clients["nature"].value_counts(dropna=False).reset_index()
        nat.columns = ["nature", "count"]
        nat["pct"] = round(nat["count"] / len(clients) * 100, 1)
        save_csv(nat, "07_client_nature")
        print(f"\n  Nature distribution:\n{nat.to_string(index=False)}")

    # ── Balance indicators ────────────────────────────────────────────
    if "solde_terme" in clients.columns:
        bal = clients[["solde_terme", "solde_avance"]].describe(percentiles=[0.5, 0.75, 0.9, 0.95, 0.99]).T
        save_csv(bal.reset_index().rename(columns={"index": "balance"}), "07_balance_stats")

    # ── Client activity distribution ──────────────────────────────────
    if factures is not None and not factures.empty:
        activity = factures.groupby("client_id").agg(
            invoices=("facture_id", "nunique"),
            total_revenue=("montant_ttc", "sum"),
        ).reset_index()

        # Bucket clients by invoice count
        bins = [0, 1, 5, 20, 50, 100, np.inf]
        labels = ["1 invoice", "2-5", "6-20", "21-50", "51-100", "100+"]
        activity["activity_bucket"] = pd.cut(activity["invoices"], bins=bins, labels=labels, right=True)
        bucket = activity.groupby("activity_bucket", observed=False).agg(
            clients=("client_id", "count"),
            total_revenue=("total_revenue", "sum"),
        ).reset_index()
        bucket["clients_pct"] = round(bucket["clients"] / bucket["clients"].sum() * 100, 1)
        bucket["revenue_pct"] = round(bucket["total_revenue"] / bucket["total_revenue"].sum() * 100, 1)
        save_csv(bucket, "07_client_activity_buckets")
        print(f"\n  Client activity buckets:\n{bucket.to_string(index=False)}")

        # ── Revenue concentration tier ────────────────────────────────────
        active = activity.sort_values("total_revenue", ascending=False).reset_index(drop=True)
        active["cum_rev_pct"] = active["total_revenue"].cumsum() / active["total_revenue"].sum() * 100
        active["client_rank_pct"] = (active.index + 1) / len(active) * 100

        # Find thresholds
        def find_threshold(pct: float) -> int:
            return int(active["client_rank_pct"].searchsorted(pct))
        print(f"\n  Revenue concentration:")
        for threshold_pct, label in [(20, "20%"), (50, "50%"), (80, "80%")]:
            idx = find_threshold(threshold_pct)
            print(f"    Top {threshold_pct}% of revenue comes from top {idx + 1} clients "
                  f"({(idx+1)/len(active)*100:.1f}% of client base)")


# ══════════════════════════════════════════════════════════════════════════════
#  8.  DISCOUNT ANALYSIS
# ══════════════════════════════════════════════════════════════════════════════

def discount_analysis(factures: pd.DataFrame) -> None:
    """Discount frequency, size, rate distribution."""
    section("8.  DISCOUNT ANALYSIS")

    df = factures.copy()
    if "montant_remise" not in df.columns:
        print("  (no discount column)")
        return

    has_disc = df["montant_remise"] > 0
    print(f"  Invoices with discounts: {has_disc.sum():,} / {len(df):,} "
          f"({has_disc.mean() * 100:.1f}%)")
    print(f"  Total discount amount: {fmt(df['montant_remise'].sum())} DZD")

    if has_disc.any():
        disc = df[has_disc].copy()
        disc["discount_rate"] = np.where(
            disc["montant"] > 0,
            (disc["montant_remise"] / disc["montant"] * 100).clip(0, 100),
            0.0,
        )

        # Stats
        stats = disc["discount_rate"].describe(percentiles=[0.5, 0.75, 0.9, 0.95, 0.99]).to_frame().T
        save_csv(stats, "08_discount_rates")
        print(f"\n  Discount rate % (when applied):")
        print(f"    Mean: {disc['discount_rate'].mean():.2f}%  "
              f"Median: {disc['discount_rate'].median():.2f}%  "
              f"P95: {disc['discount_rate'].quantile(0.95):.2f}%")

        # Histogram
        fig, ax = plt.subplots()
        disc["discount_rate"].clip(0, disc["discount_rate"].quantile(0.95)).hist(
            ax=ax, bins=60, color="forestgreen", edgecolor="none", alpha=0.7)
        ax.set_xlabel("Discount rate (%)")
        ax.set_ylabel("Number of invoices")
        ax.set_title("Discount Rate Distribution (capped at P95)")
        fig.tight_layout()
        save_fig(fig, "08_discount_histogram")

        # By payment mode
        if "mode_paiement" in df.columns:
            by_pm = disc.groupby("mode_paiement").agg(
                invoices=("montant_remise", "count"),
                avg_discount_rate=("discount_rate", "mean"),
                total_discount=("montant_remise", "sum"),
            ).reset_index().sort_values("total_discount", ascending=False)
            save_csv(by_pm, "08_discount_by_payment")


# ══════════════════════════════════════════════════════════════════════════════
#  9.  CATEGORICAL PIE CHARTS
# ══════════════════════════════════════════════════════════════════════════════

def categorical_pie_charts(tables: dict[str, pd.DataFrame]) -> None:
    """Pie charts for the requested categorical columns across tables."""
    section("9.  CATEGORICAL PIE CHARTS")

    specs: list[tuple[str, str]] = [
        # (table_name, column_name)
        ("clients",    "exonhored"),
        ("clients",    "blocked"),
        ("factures",   "annulle"),
        ("factures",   "type_facture"),
        ("factures",   "mode_paiement"),
        ("commandes",  "mode_paiement"),
        ("factures",   "fact_ristourne"),
        ("projets",    "VALIDE"),
    ]

    COLORS = [
        "#4C72B0", "#DD8452", "#55A868", "#C44E52",
        "#8172B3", "#937860", "#DA8BC3", "#8C8C8C",
        "#CCB974", "#64B5CD",
    ]

    for table_name, column in specs:
        df = tables.get(table_name)
        if df is None or df.empty or column not in df.columns:
            print(f"  (skip) {table_name}.{column} - not found")
            continue

        # Build value counts
        vc = df[column].value_counts(dropna=False).reset_index()
        vc.columns = [column, "count"]
        vc["pct"] = round(vc["count"] / len(df) * 100, 1)
        save_csv(vc, f"09_pie_{table_name}_{column}")

        # ── Pie chart ─────────────────────────────────────────────────
        data = df[column].dropna().value_counts()
        if data.empty:
            print(f"  (skip) {table_name}.{column} - no non-null data")
            continue

        # Build readable labels: "value  (N,  X.X%)"
        total = len(df)
        labels = [
            f"{k}\n({v:,},  {v / total * 100:.1f}%)"
            for k, v in data.items()
        ]

        # Truncate to top-N slices + "Other" to keep the chart readable
        MAX_SLICES = 8
        if len(data) > MAX_SLICES:
            top = data.head(MAX_SLICES - 1)
            other_count = data.iloc[MAX_SLICES - 1:].sum()
            other_label = f"Other ({len(data) - MAX_SLICES + 1} values)\n({other_count:,},  {other_count / total * 100:.1f}%)"
            plot_data = pd.concat([top, pd.Series({"other": other_count})])
            plot_labels = labels[:MAX_SLICES - 1] + [other_label]
        else:
            plot_data = data
            plot_labels = labels

        fig, ax = plt.subplots(figsize=(6.5, 5.5))
        wedges, texts, autotexts = ax.pie(
            plot_data.values,
            labels=plot_labels,
            colors=COLORS[:len(plot_data)],
            autopct="",
            startangle=90,
            pctdistance=0.75,
            wedgeprops={"linewidth": 1, "edgecolor": "white"},
            textprops={"fontsize": 8},
        )
        ax.set_title(f"{table_name}.{column}  (n={total:,})", fontsize=11, pad=12)
        fig.tight_layout()
        save_fig(fig, f"09_pie_{table_name}_{column}")


# ══════════════════════════════════════════════════════════════════════════════
#  10.  DETAILED DISTRIBUTION PLOTS (requested columns)
# ══════════════════════════════════════════════════════════════════════════════

def _histogram_with_ranges(ax, vals, col, n_total, n_null, zero_count, pct_zero):
    """Draw a clean histogram with labelled ranges — Excel-style."""
    # Determine number of bins based on data size
    nb_bins = 12 if len(vals) < 5000 else 15 if len(vals) < 50000 else 20

    # Build bins — for positive-skewed data use quantile-based spacing
    uniq = vals.nunique()
    if uniq < nb_bins * 2:
        # Few unique values: bar per distinct value
        counts = vals.value_counts().sort_index()
        bars = ax.bar(counts.index.astype(str), counts.values,
                      color="steelblue", edgecolor="white", linewidth=0.8)
        ax.set_xticks(range(len(counts)))
        ax.set_xticklabels(counts.index, rotation=45, ha="right", fontsize=7)
        # Label each bar
        for bar, cnt in zip(bars, counts.values):
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height(),
                    f"{cnt:,}", ha="center", va="bottom", fontsize=6)
        ax.set_xlabel(col, fontsize=9)
        ax.set_ylabel("Count", fontsize=9)
        ax.set_title(f"{col}  |  {n_total:,} rows, "
                     f"{n_null:,} nulls, {zero_count:,} zeros ({pct_zero:.0f}%)",
                     fontsize=9, fontweight="bold")
        return

    # ── Continuous data: histogram with range labels ──────────────────
    lo, hi = vals.min(), vals.max()
    if hi == lo:
        ax.text(0.5, 0.5, f"Constant value: {lo:,.0f}",
                transform=ax.transAxes, ha="center", va="center", fontsize=12)
        ax.set_title(f"{col}  (constant)", fontsize=9)
        return

    # If very skewed, log the x-axis
    use_log = hi / max(vals.median(), 1) > 100 and hi > 0
    # If there are zeros and the data is positive, shift by 1 to include them
    if zero_count > 0 and (vals >= 0).all() and not use_log:
        pass  # keep as-is, zero bin will show them

    # Compute edges
    if use_log and (vals > 0).all():
        # Log-spaced bins for heavy skew
        bins = np.logspace(np.log10(max(lo, 0.01)), np.log10(hi), nb_bins)
    else:
        # Linear bins
        if zero_count > 0 and lo > 0:
            # Force a bin starting at 0 so zeros are visible
            edges = np.linspace(0, hi, nb_bins)
        else:
            edges = np.linspace(lo, hi, nb_bins)
        # If data is all integers, use integer bin boundaries
        if vals.dtype.kind in ("i", "u") or (hi - lo < 100 and uniq < 100):
            edges = np.arange(max(0, int(lo)), int(hi) + 2, max(1, int((hi - lo + 1) / nb_bins)))
        bins = edges

    counts, bin_edges = np.histogram(vals, bins=bins)
    bar_width = np.diff(bin_edges)

    # Draw bars
    bars = ax.bar(bin_edges[:-1], counts, width=bar_width * 0.85,
                  align="edge", color="steelblue", edgecolor="white",
                  linewidth=0.6)

    # Build range labels for x ticks
    n_ticks = min(len(bin_edges) - 1, 15)
    tick_positions = []
    tick_labels = []
    step = max(1, (len(bin_edges) - 1) // n_ticks)
    for i in range(0, len(bin_edges) - 1, step):
        left = bin_edges[i]
        right = bin_edges[i + 1]
        tick_positions.append((left + right) / 2)
        # Format label
        if abs(left) >= 1e6:
            l_str = f"{left/1e6:.1f}M"
            r_str = f"{right/1e6:.1f}M"
        elif abs(left) >= 1e3:
            l_str = f"{left/1e3:.0f}K"
            r_str = f"{right/1e3:.0f}K"
        elif left == int(left):
            l_str = str(int(left))
            r_str = str(int(right))
        else:
            l_str = f"{left:.2g}"
            r_str = f"{right:.2g}"
        tick_labels.append(f"{l_str} - {r_str}")

    ax.set_xticks(tick_positions)
    ax.set_xticklabels(tick_labels, rotation=35, ha="right", fontsize=6)
    ax.set_xlabel(col, fontsize=9)
    ax.set_ylabel("Count", fontsize=9)
    ax.set_title(f"{col}  |  {n_total:,} rows, "
                 f"{n_null:,} nulls, {zero_count:,} zeros ({pct_zero:.0f}%)",
                 fontsize=9, fontweight="bold")

    # Label tallest bars
    max_count = counts.max()
    for bar, cnt in zip(bars, counts):
        if cnt >= max_count * 0.3:  # only label bars with significant counts
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height(),
                    f"{cnt:,}", ha="center", va="bottom", fontsize=5.5)

    if use_log:
        ax.set_xscale("symlog")
        ax.set_xlabel(f"{col}  [symlog scale]", fontsize=9)


def detailed_distributions(tables: dict[str, pd.DataFrame]) -> None:
    """Simple histograms with clear bin ranges for a curated list of columns."""
    section("10.  DETAILED DISTRIBUTION PLOTS")

    # (table, column) pairs in the order the user requested
    specs: list[tuple[str, str]] = [
        ("clients",    "solde_terme"),
        ("clients",    "solde_avance"),
        ("commandes",  "qt_vrac"),
        ("commandes",  "qt_sac"),
        ("commandes",  "qt_vracl"),
        ("commandes",  "qt_sacl"),
        ("factures",   "fact_bonus"),
        ("factures",   "montant_remise"),
        ("factures",   "pu"),
        ("projets",    "MONTANT"),
        ("projets",    "BESOIN_EXPRIME_CLINKER"),
        ("projets",    "BESOIN_ACCORDE_CLINKER"),
        ("projets",    "DELAIS"),
        ("projets",    "BESOIN_ACCORDE"),
        ("projets",    "BESOIN_EXPRIME"),
        ("projets",    "RISTOURNE"),
    ]

    from itertools import groupby
    for table_name, group in groupby(specs, key=lambda x: x[0]):
        columns = [c for _, c in group]
        df = tables.get(table_name)
        if df is None or df.empty:
            for c in columns:
                print(f"  (skip) {table_name}.{c} - table not found")
            continue

        for col in columns:
            if col not in df.columns:
                print(f"  (skip) {table_name}.{col} - column not found")
                continue

            vals = df[col].dropna()
            if vals.empty:
                print(f"  (skip) {table_name}.{col} - all null")
                continue

            n_total = len(df)
            n_null = int(df[col].isna().sum())
            zero_count = int((vals == 0).sum())
            pct_zero = zero_count / n_total * 100 if n_total > 0 else 0

            # Save CSV stats
            desc = vals.describe(percentiles=[0.5, 0.75, 0.9, 0.95, 0.99])
            stats = desc.to_frame().T
            stats.insert(0, "column", col)
            stats.insert(0, "table", table_name)
            stats["nulls"] = n_null
            stats["null_pct"] = round(n_null / n_total * 100, 1) if n_total else 0
            stats["zeros"] = zero_count
            stats["zeros_pct"] = round(pct_zero, 1)
            save_csv(stats, f"10_dist_{table_name}_{col}")

            # ── Plot ─────────────────────────────────────────────────────
            fig, ax = plt.subplots(figsize=(10, 5))
            _histogram_with_ranges(ax, vals, col, n_total, n_null,
                                   zero_count, pct_zero)
            fig.tight_layout()
            save_fig(fig, f"10_dist_{table_name}_{col}")


# ══════════════════════════════════════════════════════════════════════════════
#  11.  DATA QUALITY SUMMARY
# ══════════════════════════════════════════════════════════════════════════════

def data_quality_summary(tables: dict[str, pd.DataFrame],
                         cleaned: dict[str, pd.DataFrame],
                         cleaning_report: dict) -> None:
    """Compare before/after for key metrics: null counts, outliers, row counts."""
    section("11.  DATA QUALITY & CLEANING SUMMARY")

    # ── Row count stability ───────────────────────────────────────────
    rows_rows = []
    for name in tables:
        before_n = len(tables[name])
        after_n = len(cleaned.get(name, tables[name]))
        rows_rows.append({
            "table": name,
            "rows_before": before_n,
            "rows_after": after_n,
            "dropped": before_n - after_n,
        })
    rows_df = pd.DataFrame(rows_rows)
    save_csv(rows_df, "11_row_counts")
    total_dropped = rows_df["dropped"].sum()
    print(f"  Total rows dropped across all tables: {total_dropped}")
    if total_dropped == 0:
        print("    (all rows preserved - cleaning only fills/replaces in place)")

    # ── Null reduction ────────────────────────────────────────────────
    null_rows = []
    for name in tables:
        b = tables[name]
        a = cleaned.get(name, b)
        for col in b.columns:
            if col not in a.columns:
                null_rows.append({
                    "table": name,
                    "column": col,
                    "nulls_before": int(b[col].isna().sum()),
                    "nulls_after": 0,
                    "filled": 0,
                    "note": "column was dropped",
                })
                continue
            bn = int(b[col].isna().sum())
            an = int(a[col].isna().sum())
            if bn != an:
                null_rows.append({
                    "table": name,
                    "column": col,
                    "nulls_before": bn,
                    "nulls_after": an,
                    "filled": bn - an,
                })
    if null_rows:
        null_df = pd.DataFrame(null_rows).sort_values("filled", ascending=False)
        save_csv(null_df, "11_nulls_filled")
        print(f"\n  Nulls filled (across {len(null_df)} column(s)):")
        print(null_df.head(20).to_string(index=False))
    else:
        print("\n  (no nulls were filled - all rules already matched clean data)")

    # ── Outlier capping effect ─────────────────────────────────────────
    cap_rows = []
    for table_name, caps in {"factures": ["montant", "montant_ttc", "montant_tva", "pu"],
                              "clients": ["solde_terme", "solde_avance"],
                              "projets": ["MONTANT", "BESOIN_ACCORDE"]}.items():
        b = tables.get(table_name)
        a = cleaned.get(table_name)
        if b is None or a is None:
            continue
        for col in caps:
            if col not in b.columns or col not in a.columns:
                continue
            b_max = b[col].max()
            a_max = a[col].max()
            if pd.isna(b_max) or pd.isna(a_max):
                continue
            diff = int((b[col] > a_max).sum()) if a_max < b_max else 0
            if diff > 0:
                cap_rows.append({
                    "table": table_name,
                    "column": col,
                    "before_max": round(float(b_max), 2),
                    "after_max": round(float(a_max), 2),
                    "capped": diff,
                })
    if cap_rows:
        cap_df = pd.DataFrame(cap_rows)
        save_csv(cap_df, "11_outliers_capped")
        print(f"\n  Outlier capping:\n{cap_df.to_string(index=False)}")

    # ── Run metadata ──────────────────────────────────────────────────
    meta = {
        "run_timestamp": cleaning_report.get("run_timestamp", str(datetime.now())),
        "tables_processed": list(tables.keys()),
        "cleaning_rules_applied": sum(
            1 for t in cleaning_report.get("tables", {}).values()
            for c in t.get("columns", {}).values()
            if isinstance(c, dict) and c.get("filled", 0) > 0
        ),
    }
    pd.DataFrame([meta]).to_csv(OUTPUT / "tables" / "11_metadata.csv", index=False)


# ══════════════════════════════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════════════════════════════

def main() -> None:
    start = datetime.now()
    print(f"{'=' * 70}")
    print(f"  DATA ANALYSIS - GICA Commercial Data")
    print(f"  Run: {start.isoformat()}")
    print(f"  Output: {OUTPUT}")
    print(f"{'=' * 70}")

    # ── Load ──────────────────────────────────────────────────────────
    section("LOADING DATA")
    tables = load_all_csvs(DATA_DIR)
    print(f"  Loaded {len(tables)} tables")

    # ── Analyses ──────────────────────────────────────────────────────
    overview = table_overview(tables)               # 1
    column_profiles(tables)                          # 2
    missing_value_analysis(tables)                   # 3
    numeric_distributions(tables)                    # 4
    revenue_analysis(tables["factures"])              # 5
    temporal_analysis(tables["factures"])             # 6
    client_analysis(tables["clients"], tables["factures"])  # 7
    discount_analysis(tables["factures"])             # 8
    categorical_pie_charts(tables)                    # 9
    detailed_distributions(tables)                    # 10

    # ── Clean & compare ───────────────────────────────────────────────
    section("CLEANING & QUALITY COMPARISON")
    cleaned, report = clean_and_report(tables, outlier_cols={
        "factures": ["montant", "montant_ttc", "montant_tva", "pu"],
        "clients": ["solde_terme", "solde_avance"],
        "projets": ["montant", "besoin_accorde"],
    })
    data_quality_summary(tables, cleaned, report)    # 11

    # ── Done ──────────────────────────────────────────────────────────
    elapsed = (datetime.now() - start).total_seconds()
    print(f"\n{'=' * 70}")
    print(f"  DONE  -  {elapsed:.1f} seconds")
    print(f"  Files written to {OUTPUT}")
    cs = list((OUTPUT / "tables").glob("*.csv"))
    ps = list((OUTPUT / "charts").glob("*.png"))
    print(f"  {len(cs)} CSV tables, {len(ps)} charts")
    print(f"{'=' * 70}")


if __name__ == "__main__":
    main()
