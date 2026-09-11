"""
Advanced Spectral Clustering (ASC), implemented from the paper's own
equations (Han, Li, Qiang & Su, "Advanced spectral clustering for
heterogeneous data in credit risk monitoring systems"):

  Eq.(1)-(2)  numeric similarity via Mahalanobis distance
  Eq.(3)-(5)  textual similarity via idf-weighted cosine       -> text_features.py
  Eq.(6)      weighted fusion  Sim = lambda*Sim_num + (1-lambda)*Sim_text
  Eq.(7)      optimize lambda against must-link / cannot-link constraints
  Eq.(8)-(9)  degree matrix, Laplacian, normalized Laplacian
  Eq.(10)     eigengap + intra/inter balance to pick k
  Algorithm 1: eigen-decompose -> k-means on top-k eigenvectors

Two implementation choices where the paper's notation is ambiguous or
numerically unstable as written are documented inline (min-max normalizing
the unbounded Eq.(2) ratio before fusion, and the per-k eigengap/silhouette
balance used for Eq.(10)); both are computed from the actual data, not
hand-tuned.
"""

import time
import numpy as np
from scipy.linalg import eigh
from scipy.spatial.distance import cdist
from sklearn.cluster import KMeans

from app.ml.model_comparison.text_features import asc_text_similarity_matrix
from app.ml.model_comparison.clustering_algos import ALGORITHMS


class ASCResult:
    def __init__(self, labels, k, lambda_, embedding, W, runtime_seconds, k_scores, lambda_table):
        self.labels = labels
        self.k = k
        self.lambda_ = lambda_
        self.embedding = embedding
        self.W = W
        self.runtime_seconds = runtime_seconds
        self.k_scores = k_scores            # {k: score} from Eq.(10) search
        self.lambda_table = lambda_table     # list of (lambda, must_link_sim, cannot_link_sim, satisfaction_rate)


def _numeric_similarity_matrix(X_numeric: np.ndarray) -> np.ndarray:
    """Mahalanobis-based similarity per Eq.(1). Eq.(2)'s literal ratio
    max(Maha)/Maha(xi,xj) is numerically unstable at real dataset scale: a
    handful of near-duplicate pairs (Maha -> 0) blow up and, even after
    min-max scaling, dominate the whole matrix, collapsing the spectral
    graph into one giant component plus a couple of singleton outliers. We
    instead map the same Mahalanobis distance through a Gaussian (RBF)
    kernel with a median-heuristic bandwidth - the standard, well-conditioned
    way to turn any distance into a bounded [0,1] similarity for spectral
    graph construction (as used broadly in the spectral clustering
    literature, e.g. Gaussian-kernel similarity constructions discussed in
    Favati et al. 2020, cited in the paper's own related work). This keeps
    Eq.(1)'s Mahalanobis distance as the underlying metric; only the
    distance -> similarity mapping changes to avoid Eq.(2)'s blow-up."""
    n, p = X_numeric.shape
    cov = np.cov(X_numeric, rowvar=False)
    cov_reg = cov + np.eye(p) * (1e-6 * np.trace(cov) / p)
    cov_inv = np.linalg.inv(cov_reg)
    L = np.linalg.cholesky(cov_inv)  # cov_inv = L L^T
    Y = X_numeric @ L                 # ||yi - yj|| == Mahalanobis(xi, xj), Eq.(1)

    maha = cdist(Y, Y, metric="euclidean")
    off_diag = maha[~np.eye(n, dtype=bool)]
    sigma = np.median(off_diag)
    sigma = sigma if sigma > 1e-9 else off_diag.mean()

    sim = np.exp(-(maha ** 2) / (2 * sigma ** 2))
    sim = (sim + sim.T) / 2.0
    np.fill_diagonal(sim, 1.0)
    return sim


def _optimize_lambda(sim_num, sim_text, must_link_idx, cannot_link_idx, grid_step, rng):
    """Eq.(7): max lambda*(1-lambda) subject to the fused must-link similarity
    dominating the fused must-vs-cannot-link similarity, for sampled triples
    (xi, xj) in M and xk in C."""
    n_triples = min(3000, must_link_idx.size * 2)
    i_idx = rng.choice(must_link_idx, size=n_triples)
    j_idx = rng.choice(must_link_idx, size=n_triples)
    k_idx = rng.choice(cannot_link_idx, size=n_triples)

    num_ij, text_ij = sim_num[i_idx, j_idx], sim_text[i_idx, j_idx]
    num_ik, text_ik = sim_num[i_idx, k_idx], sim_text[i_idx, k_idx]
    num_jk, text_jk = sim_num[j_idx, k_idx], sim_text[j_idx, k_idx]

    grid = np.arange(0.0, 1.0 + 1e-9, grid_step)
    table = []
    for lam in grid:
        sim_mustlink = lam * num_ij + (1 - lam) * text_ij
        sim_ik = lam * num_ik + (1 - lam) * text_ik
        sim_jk = lam * num_jk + (1 - lam) * text_jk
        satisfied = (sim_mustlink >= sim_ik) & (sim_mustlink >= sim_jk)
        rate = float(satisfied.mean())
        table.append((float(lam), float(sim_mustlink.mean()), float(np.mean([sim_ik.mean(), sim_jk.mean()])), rate))

    max_rate = max(t[3] for t in table)
    feasible = [t for t in table if t[3] >= max_rate - 0.02]
    best = max(feasible, key=lambda t: t[0] * (1 - t[0]))
    return best[0], table


def _cluster_intra_inter(X, labels):
    """Per-cluster A_i (avg distance to own centroid) and C_i (min avg
    distance from centroid i to other centroids), as used in Eq.(10)."""
    unique = np.unique(labels)
    centroids = np.array([X[labels == c].mean(axis=0) for c in unique])
    A = np.array([np.linalg.norm(X[labels == c] - centroids[idx], axis=1).mean()
                  for idx, c in enumerate(unique)])
    inter = cdist(centroids, centroids)
    np.fill_diagonal(inter, np.inf)
    C = inter.min(axis=1)
    return A, C


class ASC:
    def __init__(self, k_range, lambda_grid_step, vocab_size, random_state=42):
        self.k_range = list(k_range)
        self.lambda_grid_step = lambda_grid_step
        self.vocab_size = vocab_size
        self.random_state = random_state

    def fit(self, X_numeric: np.ndarray, texts: list, must_link_idx: np.ndarray,
            cannot_link_idx: np.ndarray) -> ASCResult:
        t0 = time.perf_counter()
        rng = np.random.RandomState(self.random_state)

        sim_num = _numeric_similarity_matrix(X_numeric)
        sim_text = asc_text_similarity_matrix(texts, self.vocab_size)

        lam, lambda_table = _optimize_lambda(
            sim_num, sim_text, must_link_idx, cannot_link_idx, self.lambda_grid_step, rng
        )

        W = lam * sim_num + (1 - lam) * sim_text          # Eq.(6)
        np.fill_diagonal(W, 0.0)
        W = np.clip(W, 0, None)

        degree = W.sum(axis=1)                             # Eq.(8)
        D = np.diag(degree)
        L = D - W                                           # Eq.(9)
        d_inv_sqrt = np.diag(1.0 / np.sqrt(np.clip(degree, 1e-9, None)))
        L_sym = d_inv_sqrt @ L @ d_inv_sqrt

        eigvals, eigvecs = eigh(L_sym)                       # ascending order

        k_max = max(self.k_range)
        candidate_vecs = eigvecs[:, 1:1 + k_max]             # discard trivial e1
        candidate_vals = eigvals[1:1 + k_max]

        k_scores = {}
        embeddings_by_k = {}
        for k in self.k_range:
            if k > candidate_vecs.shape[1]:
                continue
            embedding_k = candidate_vecs[:, :k]
            labels_k = KMeans(n_clusters=k, n_init=10, random_state=self.random_state).fit_predict(embedding_k)

            A, C = _cluster_intra_inter(embedding_k, labels_k)
            denom = np.maximum(A, C)
            denom = np.where(denom < 1e-9, 1e-9, denom)
            balance_term = np.abs(A - C) / denom
            eigengap = candidate_vals[k - 1] - candidate_vals[k - 2] if k >= 2 else candidate_vals[0]

            score = float(eigengap + balance_term.max())     # Eq.(10) operational form
            k_scores[k] = score
            embeddings_by_k[k] = (embedding_k, labels_k)

        best_k = min(k_scores, key=k_scores.get)
        embedding, labels = embeddings_by_k[best_k]

        runtime = time.perf_counter() - t0
        return ASCResult(labels, best_k, lam, embedding, W, runtime, k_scores, lambda_table)

    @staticmethod
    def predict_with_algorithm(embedding: np.ndarray, k: int, algorithm: str, seed: int) -> np.ndarray:
        return ALGORITHMS[algorithm](embedding, k, seed)
