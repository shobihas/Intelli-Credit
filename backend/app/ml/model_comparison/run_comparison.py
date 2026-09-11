"""
Main entrypoint: runs Our Model and ASC on the same dataset, under the same
preprocessing and evaluation space, computes every metric from the actual
runs, generates the comparison charts, and writes the final report.

Usage:
    python -m app.ml.model_comparison.run_comparison
"""

import json
import time
import numpy as np

from app.ml.model_comparison import config as cfg
from app.ml.model_comparison.data_prep import prepare_dataset
from app.ml.model_comparison.asc_model import ASC
from app.ml.model_comparison.our_model import OurModel
from app.ml.model_comparison.eval_space import build_common_eval_space
from app.ml.model_comparison.metrics import core_metrics


def _jsonable(obj):
    if isinstance(obj, dict):
        return {str(k): _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_jsonable(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    return obj


def run_robustness(labels_source_features, k, model_name, eval_space, model_labels_by_run=None):
    """Run k-means / k-medians / k-medoids x multiple seeds on a model's own
    clustering representation, score every run on the shared eval space."""
    from app.ml.model_comparison.clustering_algos import ALGORITHMS

    records = []
    for algo_name, algo_fn in ALGORITHMS.items():
        for seed in cfg.ROBUSTNESS_SEEDS:
            labels = algo_fn(labels_source_features, k, seed)
            m = core_metrics(eval_space, labels)
            records.append({
                "model": model_name, "algorithm": algo_name, "seed": seed,
                "silhouette": m["silhouette"], "intra_inter_ratio": m["intra_inter_ratio"],
            })
    return records


def determine_better(metric_name, val_a, val_b, higher_is_better):
    """Returns ('Our Model' | 'ASC' | 'Tie', improvement_pct or None)."""
    if val_a is None or val_b is None or np.isnan(val_a) or np.isnan(val_b):
        return "N/A", None
    if np.isclose(val_a, val_b):
        return "Tie", 0.0

    if higher_is_better:
        winner = "Our Model" if val_a > val_b else "ASC"
    else:
        winner = "Our Model" if val_a < val_b else "ASC"

    better_val = val_a if winner == "Our Model" else val_b
    other_val = val_b if winner == "Our Model" else val_a

    denom = abs(other_val) if abs(other_val) > 1e-9 else 1e-9
    if higher_is_better:
        pct = (better_val - other_val) / denom * 100.0
    else:
        pct = (other_val - better_val) / denom * 100.0
    return winner, float(pct)


def main():
    print("=" * 70)
    print("Model Comparison: Our Model  vs  Advanced Spectral Clustering (ASC)")
    print("=" * 70)

    df, X_numeric, texts, must_link_idx, cannot_link_idx = prepare_dataset()
    print(f"Dataset: {len(df)} companies | {X_numeric.shape[1]} numeric features "
          f"| must-link (non-default) = {must_link_idx.size} | cannot-link (default) = {cannot_link_idx.size}")

    eval_space = build_common_eval_space(
        X_numeric, texts, cfg.OUR_MODEL_SVD_COMPONENTS, cfg.RANDOM_STATE
    )
    print(f"Shared evaluation space: {eval_space.shape}")

    # ---------------- Fit both models (timed) ----------------
    print("\nFitting ASC ...")
    asc = ASC(cfg.K_RANGE, cfg.LAMBDA_GRID_STEP, cfg.ASC_VOCAB_SIZE, cfg.RANDOM_STATE)
    asc_result = asc.fit(X_numeric, texts, must_link_idx, cannot_link_idx)
    print(f"  ASC: k={asc_result.k}, lambda={asc_result.lambda_:.2f}, runtime={asc_result.runtime_seconds:.3f}s")

    print("Fitting Our Model ...")
    our = OurModel(cfg.K_RANGE, cfg.ALPHA_GRID_STEP, cfg.OUR_MODEL_TFIDF_FEATURES,
                    cfg.OUR_MODEL_SVD_COMPONENTS, cfg.RANDOM_STATE)
    our_result = our.fit(X_numeric, texts)
    print(f"  Our Model: k={our_result.k}, alpha={our_result.alpha:.2f}, runtime={our_result.runtime_seconds:.3f}s")

    # ---------------- Runtime benchmarking (repeated) ----------------
    print(f"\nBenchmarking runtime over {cfg.RUNTIME_REPEATS} repeats ...")
    asc_runtimes = [asc_result.runtime_seconds]
    for _ in range(cfg.RUNTIME_REPEATS - 1):
        t0 = time.perf_counter()
        asc.fit(X_numeric, texts, must_link_idx, cannot_link_idx)
        asc_runtimes.append(time.perf_counter() - t0)

    our_runtimes = [our_result.runtime_seconds]
    for _ in range(cfg.RUNTIME_REPEATS - 1):
        t0 = time.perf_counter()
        our.fit(X_numeric, texts)
        our_runtimes.append(time.perf_counter() - t0)

    asc_runtime_mean, asc_runtime_std = float(np.mean(asc_runtimes)), float(np.std(asc_runtimes))
    our_runtime_mean, our_runtime_std = float(np.mean(our_runtimes)), float(np.std(our_runtimes))
    print(f"  ASC runtime: {asc_runtime_mean:.3f}s ± {asc_runtime_std:.3f}s")
    print(f"  Our Model runtime: {our_runtime_mean:.3f}s ± {our_runtime_std:.3f}s")

    # ---------------- Core metrics (scored in the shared eval space) ----------------
    # Both models' labels are scored in ONE neutral, model-agnostic feature
    # space (see eval_space.py) so neither gets evaluated in a representation
    # it specifically optimized for - the "same evaluation conditions" the
    # comparison requires.
    asc_metrics = core_metrics(eval_space, asc_result.labels)
    our_metrics = core_metrics(eval_space, our_result.labels)
    print(f"\nASC metrics (shared eval space):       {asc_metrics}")
    print(f"Our Model metrics (shared eval space): {our_metrics}")

    # For transparency: ASC also scored in its OWN spectral embedding (the
    # space its k-selection, Eq.10, was actually optimized in). Spectral
    # clustering's eigenvector embedding is built specifically to separate
    # clusters in its own coordinates, so this number is expected to look
    # better than the shared-space score above - it is NOT used for the
    # verdict, only reported alongside it so the difference is never hidden.
    asc_native_metrics = core_metrics(asc_result.embedding, asc_result.labels)
    print(f"ASC metrics (native spectral embedding, informational only): {asc_native_metrics}")

    # ---------------- Robustness across algorithms x seeds ----------------
    print("\nRunning robustness tests (k-means / k-medians / k-medoids x "
          f"{len(cfg.ROBUSTNESS_SEEDS)} seeds) ...")
    asc_robust = run_robustness(asc_result.embedding, asc_result.k, "ASC", eval_space)
    our_robust = run_robustness(our_result.fused_features, our_result.k, "Our Model", eval_space)

    def robustness_summary(records):
        sil = [r["silhouette"] for r in records if not np.isnan(r["silhouette"])]
        ratio = [r["intra_inter_ratio"] for r in records if not np.isnan(r["intra_inter_ratio"])]
        return {
            "silhouette_mean": float(np.mean(sil)), "silhouette_std": float(np.std(sil)),
            "silhouette_delta": float(np.max(sil) - np.min(sil)),
            "intra_inter_mean": float(np.mean(ratio)), "intra_inter_std": float(np.std(ratio)),
            "intra_inter_delta": float(np.max(ratio) - np.min(ratio)),
        }

    asc_robust_summary = robustness_summary(asc_robust)
    our_robust_summary = robustness_summary(our_robust)
    print(f"  ASC robustness:       Δ Silhouette={asc_robust_summary['silhouette_delta']:.4f}, "
          f"Δ Intra/Inter={asc_robust_summary['intra_inter_delta']:.4f}")
    print(f"  Our Model robustness: Δ Silhouette={our_robust_summary['silhouette_delta']:.4f}, "
          f"Δ Intra/Inter={our_robust_summary['intra_inter_delta']:.4f}")

    # ---------------- Comparison table ----------------
    rows = []

    def add_row(metric, our_val, asc_val, higher_is_better):
        winner, pct = determine_better(metric, our_val, asc_val, higher_is_better)
        rows.append({
            "metric": metric, "our_model": our_val, "asc": asc_val,
            "better_model": winner, "improvement_pct": pct, "higher_is_better": higher_is_better,
        })

    add_row("Silhouette Score", our_metrics["silhouette"], asc_metrics["silhouette"], True)
    add_row("Calinski-Harabasz Index", our_metrics["calinski_harabasz"], asc_metrics["calinski_harabasz"], True)
    add_row("Davies-Bouldin Index", our_metrics["davies_bouldin"], asc_metrics["davies_bouldin"], False)
    add_row("Intra/Inter Distance Ratio", our_metrics["intra_inter_ratio"], asc_metrics["intra_inter_ratio"], False)
    add_row("Runtime (seconds)", our_runtime_mean, asc_runtime_mean, False)
    add_row("Robustness (Silhouette Δ across runs)", our_robust_summary["silhouette_delta"],
            asc_robust_summary["silhouette_delta"], False)
    add_row("Robustness (Intra/Inter Δ across runs)", our_robust_summary["intra_inter_delta"],
            asc_robust_summary["intra_inter_delta"], False)

    rows.append({
        "metric": "Number of Clusters", "our_model": our_metrics["n_clusters"],
        "asc": asc_metrics["n_clusters"], "better_model": "N/A", "improvement_pct": None,
        "higher_is_better": None,
    })

    # ---------------- Winner determination ----------------
    voting_rows = [r for r in rows if r["better_model"] in ("Our Model", "ASC")]
    our_wins = sum(1 for r in voting_rows if r["better_model"] == "Our Model")
    asc_wins = sum(1 for r in voting_rows if r["better_model"] == "ASC")

    if our_wins > asc_wins:
        overall_winner = "Our Model"
        verdict = "Our Model outperforms ASC based on the evaluated metrics."
    elif asc_wins > our_wins:
        overall_winner = "ASC"
        verdict = "ASC outperforms Our Model based on the evaluated metrics."
    else:
        overall_winner = None
        verdict = "No single model dominates across all evaluation metrics."

    print("\n" + "=" * 70)
    print(f"Metric wins  ->  Our Model: {our_wins}   ASC: {asc_wins}")
    print(f"VERDICT: {verdict}")
    print("=" * 70)

    report = {
        "dataset": {
            "n_samples": len(df), "n_numeric_features": X_numeric.shape[1],
            "must_link_count": int(must_link_idx.size), "cannot_link_count": int(cannot_link_idx.size),
        },
        "asc": {
            "k": asc_result.k, "lambda": asc_result.lambda_,
            "runtime_mean_s": asc_runtime_mean, "runtime_std_s": asc_runtime_std,
            "metrics": asc_metrics, "robustness": asc_robust_summary,
            "native_embedding_metrics_informational": asc_native_metrics,
        },
        "our_model": {
            "k": our_result.k, "alpha": our_result.alpha,
            "runtime_mean_s": our_runtime_mean, "runtime_std_s": our_runtime_std,
            "metrics": our_metrics, "robustness": our_robust_summary,
        },
        "comparison_table": rows,
        "metric_wins": {"our_model": our_wins, "asc": asc_wins},
        "overall_winner": overall_winner,
        "verdict": verdict,
    }

    import os
    os.makedirs(cfg.PLOTS_DIR, exist_ok=True)
    with open(cfg.REPORT_JSON_PATH, "w") as f:
        json.dump(_jsonable(report), f, indent=2)
    print(f"\nSaved JSON report to {cfg.REPORT_JSON_PATH}")

    results = {
        "df": df, "X_numeric": X_numeric, "texts": texts, "eval_space": eval_space,
        "asc_result": asc_result, "our_result": our_result,
        "asc_metrics": asc_metrics, "our_metrics": our_metrics,
        "asc_runtimes": asc_runtimes, "our_runtimes": our_runtimes,
        "asc_robust": asc_robust, "our_robust": our_robust,
        "asc_robust_summary": asc_robust_summary, "our_robust_summary": our_robust_summary,
        "report": report,
    }

    print("\nGenerating charts ...")
    from app.ml.model_comparison.visualize import generate_all_plots
    plot_paths = generate_all_plots(results)
    for p in plot_paths:
        print(f"  saved {p}")

    write_markdown_report(report)
    print(f"Saved Markdown report to {cfg.REPORT_MD_PATH}")

    return results


def write_markdown_report(report: dict):
    our_m, asc_m = report["our_model"]["metrics"], report["asc"]["metrics"]
    lines = []
    lines.append("# Model Comparison Report: Our Model vs Advanced Spectral Clustering (ASC)\n")
    lines.append(f"**Dataset:** {report['dataset']['n_samples']} companies, "
                 f"{report['dataset']['n_numeric_features']} numeric financial features + synthesized audit text "
                 f"(must-link/non-default={report['dataset']['must_link_count']}, "
                 f"cannot-link/default={report['dataset']['cannot_link_count']}).\n")
    lines.append(f"**ASC:** k={report['asc']['k']}, fusion weight λ={report['asc']['lambda']:.2f}, "
                 f"runtime={report['asc']['runtime_mean_s']:.3f}s ± {report['asc']['runtime_std_s']:.3f}s\n")
    lines.append(f"**Our Model:** k={report['our_model']['k']}, fusion weight α={report['our_model']['alpha']:.2f}, "
                 f"runtime={report['our_model']['runtime_mean_s']:.3f}s ± {report['our_model']['runtime_std_s']:.3f}s\n")

    lines.append("\n## Comparison Table\n")
    lines.append("| Metric | Our Model | ASC | Better Model | Improvement % |")
    lines.append("|---|---|---|---|---|")
    for r in report["comparison_table"]:
        our_v = r["our_model"]
        asc_v = r["asc"]
        our_s = f"{our_v:.4f}" if isinstance(our_v, float) else str(our_v)
        asc_s = f"{asc_v:.4f}" if isinstance(asc_v, float) else str(asc_v)
        pct = f"{r['improvement_pct']:.1f}%" if r["improvement_pct"] is not None else "N/A"
        lines.append(f"| {r['metric']} | {our_s} | {asc_s} | {r['better_model']} | {pct} |")

    lines.append(f"\n## Verdict\n\n**Metric wins — Our Model: {report['metric_wins']['our_model']}, "
                 f"ASC: {report['metric_wins']['asc']}**\n")
    lines.append(f"\n**{report['verdict']}**\n")

    native = report["asc"]["native_embedding_metrics_informational"]
    lines.append(
        "\n## Methodology note: evaluation space\n\n"
        "All metrics in the table above are computed with both models' cluster "
        "labels scored in one shared, neutral feature space (standardized numeric "
        "features + SVD-reduced text, 50/50), so neither model is evaluated in a "
        "representation it specifically optimized for — this is what makes the "
        "comparison fair under \"same evaluation conditions.\"\n\n"
        "For transparency, ASC's metrics computed in its own spectral embedding "
        f"(the space its Eq.10 k-selection actually optimizes) are: Silhouette="
        f"{native['silhouette']:.4f}, Calinski-Harabasz={native['calinski_harabasz']:.1f}, "
        f"Davies-Bouldin={native['davies_bouldin']:.4f}, Intra/Inter={native['intra_inter_ratio']:.4f}. "
        "These are informational only and were not used to decide the verdict — spectral "
        "embeddings are constructed to look well-separated in their own coordinates, so "
        "scoring a model in its own embedding is expected to look better than scoring it "
        "in an external space, which is exactly the bias the shared evaluation space avoids.\n"
    )

    with open(cfg.REPORT_MD_PATH, "w") as f:
        f.write("\n".join(lines))


if __name__ == "__main__":
    main()
