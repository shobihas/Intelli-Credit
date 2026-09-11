"""
Our Model: a feature-fusion clustering pipeline for heterogeneous
(numeric + text) credit data, built independently of ASC's graph/spectral
formulation:

  1. Numeric features -> StandardScaler
  2. Text records -> TF-IDF -> TruncatedSVD (dense low-rank text embedding)
  3. Weighted concatenation of the two blocks, weight alpha in [0,1]
  4. Grid search over (alpha, k) maximizing Silhouette Score
  5. Final K-Means fit at the best (alpha, k)

Where ASC selects k via an eigengap/silhouette balance derived from graph
spectral theory and needs weak-supervision (must-link/cannot-link labels)
to pick the numeric/text fusion weight, Our Model is fully unsupervised
and standard scikit-learn/O(n) cost, trading spectral clustering's
non-convex cluster-shape flexibility for scalability and simplicity.
"""

import time
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

from app.ml.model_comparison.clustering_algos import ALGORITHMS


class OurModelResult:
    def __init__(self, labels, k, alpha, fused_features, runtime_seconds, grid_scores):
        self.labels = labels
        self.k = k
        self.alpha = alpha
        self.fused_features = fused_features
        self.runtime_seconds = runtime_seconds
        self.grid_scores = grid_scores  # {(alpha, k): silhouette}


class OurModel:
    def __init__(self, k_range, alpha_grid_step, tfidf_features, svd_components, random_state=42):
        self.k_range = list(k_range)
        self.alpha_grid_step = alpha_grid_step
        self.tfidf_features = tfidf_features
        self.svd_components = svd_components
        self.random_state = random_state

    def fit(self, X_numeric: np.ndarray, texts: list) -> OurModelResult:
        t0 = time.perf_counter()

        Xn = StandardScaler().fit_transform(X_numeric)

        tfidf = TfidfVectorizer(max_features=self.tfidf_features)
        tfidf_matrix = tfidf.fit_transform(texts)
        n_components = min(self.svd_components, tfidf_matrix.shape[1] - 1)
        svd = TruncatedSVD(n_components=n_components, random_state=self.random_state)
        Xt = svd.fit_transform(tfidf_matrix)
        Xt = StandardScaler().fit_transform(Xt)

        alphas = np.arange(0.0, 1.0 + 1e-9, self.alpha_grid_step)
        grid_scores = {}
        best = None  # (score, alpha, k, fused, labels)

        # Silhouette is O(n^2); during the (alpha, k) grid search we score on a
        # fixed random subsample for speed (standard practice for large-n model
        # selection). The FINAL reported/plotted metrics are recomputed exactly,
        # on the full dataset, by metrics.core_metrics() in run_comparison.py.
        n = fused_n = Xn.shape[0]
        sample_size = min(800, n) if n > 800 else None

        for alpha in alphas:
            fused = np.hstack([alpha * Xn, (1 - alpha) * Xt])
            for k in self.k_range:
                labels = KMeans(n_clusters=k, n_init=5, random_state=self.random_state).fit_predict(fused)
                if np.unique(labels).size < 2:
                    continue
                score = silhouette_score(fused, labels, sample_size=sample_size, random_state=self.random_state)
                grid_scores[(round(float(alpha), 2), k)] = float(score)
                if best is None or score > best[0]:
                    best = (score, float(alpha), k, fused, labels)

        # Refit the winning (alpha, k) with a fuller n_init for the final model.
        _, best_alpha, best_k, best_fused, _ = best
        best_labels = KMeans(n_clusters=best_k, n_init=10, random_state=self.random_state).fit_predict(best_fused)
        runtime = time.perf_counter() - t0

        return OurModelResult(best_labels, best_k, best_alpha, best_fused, runtime, grid_scores)

    @staticmethod
    def predict_with_algorithm(fused_features: np.ndarray, k: int, algorithm: str, seed: int) -> np.ndarray:
        return ALGORITHMS[algorithm](fused_features, k, seed)
