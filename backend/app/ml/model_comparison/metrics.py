"""Clustering quality metrics, all computed from real cluster assignments -
none of these numbers are hand-entered."""

import numpy as np
from scipy.spatial.distance import cdist
from sklearn.metrics import silhouette_score, calinski_harabasz_score, davies_bouldin_score


def intra_inter_ratio(X: np.ndarray, labels: np.ndarray) -> float:
    """Mean intra-cluster distance (points to their own centroid) divided by
    the mean inter-centroid distance. Lower is better (tight, well-separated
    clusters). Mirrors the paper's Intra/Inter validation metric (Table 6)."""
    unique = np.unique(labels)
    if unique.size < 2:
        return float("nan")

    centroids = np.array([X[labels == c].mean(axis=0) for c in unique])

    intra_vals = []
    for i, c in enumerate(unique):
        members = X[labels == c]
        intra_vals.append(np.linalg.norm(members - centroids[i], axis=1).mean())
    intra = float(np.mean(intra_vals))

    inter_dist = cdist(centroids, centroids)
    iu = np.triu_indices(len(unique), k=1)
    inter = float(inter_dist[iu].mean())

    return intra / inter if inter > 0 else float("inf")


def core_metrics(X: np.ndarray, labels: np.ndarray) -> dict:
    """Silhouette, Calinski-Harabasz, Davies-Bouldin and Intra/Inter, guarded
    against degenerate clusterings (k<2 or a singleton cluster)."""
    n_clusters = int(np.unique(labels).size)
    if n_clusters < 2 or n_clusters >= len(labels):
        return {
            "silhouette": float("nan"),
            "calinski_harabasz": float("nan"),
            "davies_bouldin": float("nan"),
            "intra_inter_ratio": float("nan"),
            "n_clusters": n_clusters,
        }

    return {
        "silhouette": float(silhouette_score(X, labels)),
        "calinski_harabasz": float(calinski_harabasz_score(X, labels)),
        "davies_bouldin": float(davies_bouldin_score(X, labels)),
        "intra_inter_ratio": intra_inter_ratio(X, labels),
        "n_clusters": n_clusters,
    }
