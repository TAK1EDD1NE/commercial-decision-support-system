"""Client segmentation — RFM scoring + K-Means behavioral clustering."""

import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
import joblib
from pathlib import Path

from ml_pipeline.config import MODELS_DIR, TIER_THRESHOLDS
from ml_pipeline.models.base import save_run_summary


def compute_rfm_scores(features: pd.DataFrame) -> pd.DataFrame:
    """Compute Recency, Frequency, Monetary scores (1-100 scale).

    Adds columns: rfm_score (weighted composite), growth_trend.
    """
    df = features.copy()

    # Recency score: lower recency = higher score
    if "recency_months" in df.columns:
        max_rec = df["recency_months"].quantile(0.95)
        df["recency_score"] = (
            (1 - df["recency_months"].clip(0, max_rec) / max_rec) * 100
        ).fillna(0)
    else:
        df["recency_score"] = 50

    # Frequency score: higher frequency = higher score
    if "frequency" in df.columns:
        max_freq = df["frequency"].quantile(0.95)
        df["frequency_score"] = (
            df["frequency"].clip(0, max_freq) / max_freq * 100
        ).fillna(0)
    else:
        df["frequency_score"] = 50

    # Monetary score: higher revenue = higher score
    if "total_revenue" in df.columns:
        max_mon = df["total_revenue"].quantile(0.95)
        df["monetary_score"] = (
            df["total_revenue"].clip(0, max_mon) / max_mon * 100
        ).fillna(0)
    else:
        df["monetary_score"] = 50

    # Weighted composite (R=1, F=1, M=2 — revenue twice as important)
    df["rfm_score"] = (
        df["recency_score"] * 0.25
        + df["frequency_score"] * 0.25
        + df["monetary_score"] * 0.5
    ).clip(0, 100)

    return df


def compute_growth_trend(features: pd.DataFrame) -> pd.DataFrame:
    """Classify clients by revenue growth trend: increasing, stable, or declining.

    Requires invoice data with timestamps to compute per-client trend.
    Falls back to comparing total_revenue vs avg_invoice_amount as a proxy.
    """
    df = features.copy()
    if "total_revenue" not in df.columns or "invoice_count" not in df.columns:
        df["growth_trend"] = "unknown"
        return df

    # Simple heuristic: avg revenue per invoice as growth proxy
    df["avg_rev_per_invoice"] = np.where(
        df["invoice_count"] > 0,
        df["total_revenue"] / df["invoice_count"],
        0,
    )
    median_avg = df["avg_rev_per_invoice"].median()
    df["growth_trend"] = np.select(
        [
            (df["avg_rev_per_invoice"] > median_avg * 1.2),
            (df["avg_rev_per_invoice"] < median_avg * 0.8),
        ],
        ["increasing", "declining"],
        default="stable",
    )
    return df


def compute_behavioral_clusters(features: pd.DataFrame, n_clusters: int = 5) -> pd.DataFrame:
    """Apply K-Means clustering on normalized behavioral features.

    Returns DataFrame with behavioral_cluster label and optional cluster name.
    """
    cluster_features = [
        "invoice_count", "avg_invoice_amount", "total_volume",
        "pct_cash_payment", "delivery_ratio", "recency_months",
    ]
    available = [c for c in cluster_features if c in features.columns]

    if len(available) < 3:
        features["behavioral_cluster"] = "unclustered"
        features["behavioral_cluster_id"] = -1
        return features

    df = features[available].copy()
    df = df.fillna(df.median())

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(df)

    # Optional PCA
    pca = PCA(n_components=min(5, len(available)))
    X_pca = pca.fit_transform(X_scaled)

    # K-Means
    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    cluster_ids = kmeans.fit_predict(X_pca)

    features["behavioral_cluster_id"] = cluster_ids
    features["behavioral_cluster"] = features["behavioral_cluster_id"].map(
        _label_cluster(X_pca, cluster_ids)
    )

    # Save artifacts
    joblib.dump(scaler, MODELS_DIR / "cluster_scaler.pkl")
    joblib.dump(pca, MODELS_DIR / "cluster_pca.pkl")
    joblib.dump(kmeans, MODELS_DIR / "cluster_kmeans.pkl")

    return features


def _label_cluster(X: np.ndarray, labels: np.ndarray) -> dict:
    """Generate human-readable labels for each cluster based on centroid position."""
    from sklearn.metrics import pairwise_distances_argmin_min

    centroids = np.array([X[labels == i].mean(axis=0) for i in np.unique(labels)])
    # Higher centroid score on first PC = higher revenue/volume
    pc1_rank = np.argsort(centroids[:, 0])  # ascending
    names = ["Low-activity", "Occasional buyers", "Regular clients", "High-value clients", "Top clients"]
    return {i: names[min(idx, len(names) - 1)] for idx, i in enumerate(pc1_rank)}


def run_segmentation(client_features: pd.DataFrame, output_dir: str | Path = None) -> pd.DataFrame:
    """Run full segmentation pipeline: RFM + value tiers + behavioral clusters.

    Returns DataFrame with all segment columns added and saves CSV.
    """
    output_dir = Path(output_dir) if output_dir else MODELS_DIR.parent / "outputs" / "segments"
    output_dir.mkdir(parents=True, exist_ok=True)

    df = client_features.copy()

    # 1. Value tiers (already assigned in client_features, but re-apply here)
    if "value_tier" not in df.columns:
        from ml_pipeline.preprocessing.client_features import _assign_value_tier
        if "total_revenue" in df.columns:
            df["value_tier"] = _assign_value_tier(df, "total_revenue")

    # 2. RFM scores
    df = compute_rfm_scores(df)

    # 3. Growth trend
    df = compute_growth_trend(df)

    # 4. Behavioral clusters
    df = compute_behavioral_clusters(df)

    # Select output columns
    output_cols = [
        "client_id", "value_tier", "behavioral_cluster", "rfm_score",
        "growth_trend", "total_revenue", "total_volume", "invoice_count",
        "recency_months", "frequency",
    ]
    output_cols = [c for c in output_cols if c in df.columns]
    result = df[output_cols].copy()

    result.to_csv(output_dir / "client_segments_latest.csv", index=False)

    save_run_summary(output_dir, {
        "model": "client_segmentation",
        "n_clients": len(result),
        "tier_distribution": result["value_tier"].value_counts().to_dict(),
        "cluster_distribution": result["behavioral_cluster"].value_counts().to_dict(),
    })

    return result
