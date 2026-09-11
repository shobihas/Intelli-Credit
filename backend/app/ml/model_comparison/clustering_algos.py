"""
Clustering back-ends used for the robustness test (paper Section 4.2.2:
"we perform robustness tests on all representative clustering methods -
specifically k-means, k-medians, and k-medoids").

scikit-learn ships k-means only; k-medians and k-medoids are implemented
here as small, self-contained Lloyd's-style algorithms (no external
dependency such as scikit-learn-extra, which is not installed in this
project's environment).
"""

import numpy as np
from sklearn.cluster import KMeans
from scipy.spatial.distance import cdist


def kmeans_labels(X: np.ndarray, k: int, seed: int) -> np.ndarray:
    model = KMeans(n_clusters=k, n_init=10, random_state=seed)
    return model.fit_predict(X)


def kmedians_labels(X: np.ndarray, k: int, seed: int, max_iter: int = 100) -> np.ndarray:
    """Lloyd's algorithm with the component-wise median as the centroid update
    and Manhattan (L1) assignment distance, matching the median's optimality
    under L1."""
    rng = np.random.RandomState(seed)
    n = X.shape[0]
    centers = X[rng.choice(n, size=k, replace=False)].copy()

    labels = np.zeros(n, dtype=int)
    for _ in range(max_iter):
        dist = cdist(X, centers, metric="cityblock")
        new_labels = dist.argmin(axis=1)

        new_centers = centers.copy()
        for c in range(k):
            mask = new_labels == c
            if mask.any():
                new_centers[c] = np.median(X[mask], axis=0)
            else:
                new_centers[c] = X[rng.randint(n)]

        converged = np.array_equal(new_labels, labels) and np.allclose(new_centers, centers)
        labels, centers = new_labels, new_centers
        if converged:
            break
    return labels


def kmedoids_labels(X: np.ndarray, k: int, seed: int, max_iter: int = 30) -> np.ndarray:
    """Alternating (Voronoi-iteration) k-medoids: assign to nearest medoid,
    then re-pick each cluster's medoid as the in-cluster point minimizing
    total intra-cluster distance. Cheaper than full PAM (which evaluates all
    |S| x |D| swaps) while converging to the same style of solution."""
    rng = np.random.RandomState(seed)
    n = X.shape[0]
    medoid_idx = rng.choice(n, size=k, replace=False)

    labels = np.zeros(n, dtype=int)
    for _ in range(max_iter):
        dist_to_medoids = cdist(X, X[medoid_idx], metric="euclidean")
        new_labels = dist_to_medoids.argmin(axis=1)

        new_medoid_idx = medoid_idx.copy()
        for c in range(k):
            members = np.where(new_labels == c)[0]
            if members.size == 0:
                new_medoid_idx[c] = rng.randint(n)
                continue
            sub = X[members]
            intra = cdist(sub, sub, metric="euclidean").sum(axis=1)
            new_medoid_idx[c] = members[intra.argmin()]

        converged = np.array_equal(new_labels, labels) and np.array_equal(new_medoid_idx, medoid_idx)
        labels, medoid_idx = new_labels, new_medoid_idx
        if converged:
            break
    return labels


ALGORITHMS = {
    "kmeans": kmeans_labels,
    "kmedians": kmedians_labels,
    "kmedoids": kmedoids_labels,
}
