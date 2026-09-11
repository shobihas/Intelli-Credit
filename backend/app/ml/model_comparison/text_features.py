"""
Textual similarity per the ASC paper's Eq. (3)-(5):

  id_i = log(n / n_i)                         damping/inverse-doc-frequency
  h(t_i) = log(t_i) * id_i                    normalized frequency weight
  Sim(t_i, t_j) = cosine(h(t_i), h(t_j))       normalized cosine measure

`t_i` is the raw term frequency of a word within a text record; here we
build the base lexicon from the top-N most frequent terms across the
corpus (mirroring the paper's "top 20 entities" step) and compute a
term-frequency matrix, then apply the paper's log/idf weighting.
"""

import numpy as np
from collections import Counter
from sklearn.preprocessing import normalize


def build_vocabulary(texts: list, top_n: int) -> list:
    counts = Counter()
    for t in texts:
        counts.update(t.split())
    return [w for w, _ in counts.most_common(top_n)]


def term_frequency_matrix(texts: list, vocab: list) -> np.ndarray:
    vocab_index = {w: i for i, w in enumerate(vocab)}
    tf = np.zeros((len(texts), len(vocab)), dtype=float)
    for row, t in enumerate(texts):
        for word in t.split():
            j = vocab_index.get(word)
            if j is not None:
                tf[row, j] += 1
    return tf


def asc_text_similarity_matrix(texts: list, vocab_size: int) -> np.ndarray:
    """Full n x n textual similarity matrix following Eq. (3)-(5)."""
    vocab = build_vocabulary(texts, vocab_size)
    tf = term_frequency_matrix(texts, vocab)  # (n, q):  t_i entries

    n_docs = tf.shape[0]
    doc_freq = (tf > 0).sum(axis=0)                       # n_i per word
    doc_freq = np.clip(doc_freq, 1, None)
    idf = np.log(n_docs / doc_freq)                        # id_i, Eq. (3)

    # h(t_i) = log(t_i) * id_i, Eq. (4). The paper's raw log(t) zeroes out any
    # term with frequency exactly 1 (log(1)=0) - fine for natural-language
    # audit text where key terms repeat, but it silently drops every
    # single-occurrence term in our short synthesized records, leaving many
    # documents with an all-zero similarity vector (isolated spectral-graph
    # nodes that shatter the Laplacian into hundreds of trivial components).
    # We use the standard IR sublinear scaling log(1+t) instead, which keeps
    # Eq.(4)'s intent (damp raw frequency, weight by rarity) without this
    # single-occurrence blind spot.
    log_tf = np.log1p(tf)
    h = log_tf * idf                                        # Eq. (4), stabilized
    h = np.clip(h, 0, None)                                  # keep non-negative for cosine

    h_norm = normalize(h, norm="l2", axis=1)
    sim = h_norm @ h_norm.T                                  # normalized cosine, Eq. (5)
    np.fill_diagonal(sim, 1.0)
    return np.clip(sim, 0.0, 1.0)
