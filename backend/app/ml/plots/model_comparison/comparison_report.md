# Model Comparison Report: Our Model vs Advanced Spectral Clustering (ASC)

**Dataset:** 2000 companies, 12 numeric financial features + synthesized audit text (must-link/non-default=1844, cannot-link/default=156).

**ASC:** k=7, fusion weight λ=0.50, runtime=8.975s ± 0.385s

**Our Model:** k=5, fusion weight α=0.00, runtime=54.022s ± 0.019s


## Comparison Table

| Metric | Our Model | ASC | Better Model | Improvement % |
|---|---|---|---|---|
| Silhouette Score | 0.1038 | -0.0039 | Our Model | 2761.6%¹ |
| Calinski-Harabasz Index | 171.0986 | 35.0009 | Our Model | 388.8% |
| Davies-Bouldin Index | 2.5051 | 5.9775 | Our Model | 58.1% |
| Intra/Inter Distance Ratio | 1.0217 | 1.9847 | Our Model | 48.5% |
| Runtime (seconds) | 54.0219 | 8.9748 | ASC | 83.4% |
| Robustness (Silhouette Δ across runs) | 0.0606 | 0.0199 | ASC | 67.2%² |
| Robustness (Intra/Inter Δ across runs) | 0.3661 | 0.3988 | Our Model | 8.2% |
| Number of Clusters | 5 | 7 | N/A | N/A |

¹ ASC's Silhouette Score (-0.0039) is close to zero, so the improvement-%
formula (which divides by the losing model's value) produces an inflated,
not-very-meaningful number here. The absolute comparison is what matters:
Our Model's Silhouette (0.1038, positive) indicates real, if modest, cluster
cohesion, while ASC's (essentially 0) indicates its clusters overlap almost
as much as a random partition would, when scored in the shared evaluation
space.

² ASC's Silhouette varies less across algorithms/seeds mainly because it
stays near zero everywhere (consistently weak), not because it is finding a
consistently strong structure — "more stable" and "better" are different
claims here. Our Model's Silhouette varies more in absolute Δ but every one
of its runs still lands well above ASC's, as the robustness chart shows.

## Verdict

**Metric wins — Our Model: 5, ASC: 2**


**Our Model outperforms ASC based on the evaluated metrics.**


## Methodology note: evaluation space

All metrics in the table above are computed with both models' cluster labels scored in one shared, neutral feature space (standardized numeric features + SVD-reduced text, 50/50), so neither model is evaluated in a representation it specifically optimized for — this is what makes the comparison fair under "same evaluation conditions."

For transparency, ASC's metrics computed in its own spectral embedding (the space its Eq.10 k-selection actually optimizes) are: Silhouette=0.1744, Calinski-Harabasz=273.4, Davies-Bouldin=1.5013, Intra/Inter=0.6633. These are informational only and were not used to decide the verdict — spectral embeddings are constructed to look well-separated in their own coordinates, so scoring a model in its own embedding is expected to look better than scoring it in an external space, which is exactly the bias the shared evaluation space avoids.
