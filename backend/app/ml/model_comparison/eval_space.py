"""
A single, neutral evaluation feature space used to score BOTH models'
cluster labels under identical conditions.

Silhouette/Calinski-Harabasz/Davies-Bouldin are all sensitive to the space
they're computed in. Scoring ASC's labels in Our Model's optimized fused
space (or vice versa) would bias the comparison toward whichever model's
representation happens to be used. This module builds one fixed,
model-agnostic representation - standardized numeric features concatenated
50/50 with an SVD-reduced TF-IDF text embedding - purely for evaluation,
independent of the feature spaces each model actually clusters in.
"""

import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD


def build_common_eval_space(X_numeric: np.ndarray, texts: list, svd_components: int, random_state: int) -> np.ndarray:
    Xn = StandardScaler().fit_transform(X_numeric)

    tfidf = TfidfVectorizer(max_features=150)
    tfidf_matrix = tfidf.fit_transform(texts)
    n_components = min(svd_components, tfidf_matrix.shape[1] - 1)
    Xt = TruncatedSVD(n_components=n_components, random_state=random_state).fit_transform(tfidf_matrix)
    Xt = StandardScaler().fit_transform(Xt)

    return np.hstack([0.5 * Xn, 0.5 * Xt])
