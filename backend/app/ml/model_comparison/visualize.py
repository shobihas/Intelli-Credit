"""
Matplotlib visualizations for the Our Model vs ASC comparison.
All figures read real numbers produced by run_comparison.main() - nothing
here is hand-plotted or invented.
"""

import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from sklearn.decomposition import PCA

from app.ml.model_comparison import config as cfg

plt.rcParams.update({
    "figure.facecolor": cfg.COLOR_SURFACE,
    "axes.facecolor": cfg.COLOR_SURFACE,
    "axes.edgecolor": cfg.COLOR_BASELINE,
    "axes.labelcolor": cfg.COLOR_INK_SECONDARY,
    "text.color": cfg.COLOR_INK_PRIMARY,
    "xtick.color": cfg.COLOR_INK_SECONDARY,
    "ytick.color": cfg.COLOR_INK_SECONDARY,
    "font.family": "sans-serif",
    "font.size": 11,
    "axes.titleweight": "bold",
    "axes.titlesize": 13,
    "grid.color": cfg.COLOR_GRIDLINE,
    "grid.linewidth": 0.8,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

OUR_LABEL = "Our Model"
ASC_LABEL = "ASC"


def _save(fig, filename):
    os.makedirs(cfg.PLOTS_DIR, exist_ok=True)
    path = os.path.join(cfg.PLOTS_DIR, filename)
    fig.savefig(path, dpi=180, bbox_inches="tight", facecolor=cfg.COLOR_SURFACE)
    plt.close(fig)
    return path


def _two_bar_chart(title, ylabel, our_val, asc_val, filename, higher_is_better,
                    value_fmt="{:.4f}", subtitle=None):
    winner = OUR_LABEL if (our_val > asc_val) == higher_is_better else ASC_LABEL
    fig, ax = plt.subplots(figsize=(6, 5.2))

    bars = ax.bar(
        [OUR_LABEL, ASC_LABEL], [our_val, asc_val],
        color=[cfg.COLOR_OUR_MODEL, cfg.COLOR_ASC], width=0.5,
        edgecolor="none", zorder=3,
    )

    for bar, val, name in zip(bars, [our_val, asc_val], [OUR_LABEL, ASC_LABEL]):
        is_winner = name == winner
        if is_winner:
            bar.set_edgecolor(cfg.COLOR_GOOD)
            bar.set_linewidth(2.5)
        height = bar.get_height()
        ax.annotate(
            value_fmt.format(val),
            xy=(bar.get_x() + bar.get_width() / 2, height),
            xytext=(0, 6), textcoords="offset points",
            ha="center", va="bottom", fontsize=12, fontweight="bold",
            color=cfg.COLOR_INK_PRIMARY,
        )
        if is_winner:
            ax.annotate(
                "WINNER",
                xy=(bar.get_x() + bar.get_width() / 2, height),
                xytext=(0, 26), textcoords="offset points",
                ha="center", va="bottom", fontsize=9.5, fontweight="bold",
                color=cfg.COLOR_GOOD,
            )

    direction = "higher is better" if higher_is_better else "lower is better"
    ax.set_title(title, pad=32)
    ax.text(0.5, 1.06, f"({direction})", transform=ax.transAxes, ha="center",
            fontsize=9.5, color=cfg.COLOR_INK_MUTED, style="italic")
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", zorder=0)
    ax.set_axisbelow(True)
    top = max(our_val, asc_val, 0)
    bottom = min(our_val, asc_val, 0)
    span = (top - bottom) or 1
    ax.set_ylim(bottom - span * 0.15, top + span * 0.35)
    if bottom < 0:
        ax.axhline(0, color=cfg.COLOR_BASELINE, linewidth=1, zorder=2)
    if subtitle:
        ax.text(0.5, -0.14, subtitle, transform=ax.transAxes, ha="center",
                fontsize=9, color=cfg.COLOR_INK_MUTED)

    return _save(fig, filename)


def plot_silhouette(our_val, asc_val):
    return _two_bar_chart(
        "Silhouette Score Comparison", "Silhouette Score",
        our_val, asc_val, "02_silhouette_comparison.png", higher_is_better=True,
    )


def plot_calinski_harabasz(our_val, asc_val):
    return _two_bar_chart(
        "Calinski-Harabasz Index Comparison", "Calinski-Harabasz Index",
        our_val, asc_val, "03_calinski_harabasz_comparison.png", higher_is_better=True,
        value_fmt="{:.1f}",
    )


def plot_davies_bouldin(our_val, asc_val):
    return _two_bar_chart(
        "Davies-Bouldin Index Comparison", "Davies-Bouldin Index",
        our_val, asc_val, "04_davies_bouldin_comparison.png", higher_is_better=False,
    )


def plot_intra_inter_ratio(our_val, asc_val):
    return _two_bar_chart(
        "Intra/Inter Distance Ratio Comparison", "Intra-cluster / Inter-cluster Ratio",
        our_val, asc_val, "05_intra_inter_ratio_comparison.png", higher_is_better=False,
    )


def plot_runtime(our_mean, our_std, asc_mean, asc_std):
    fig, ax = plt.subplots(figsize=(6, 5.2))
    values = [our_mean, asc_mean]
    errors = [our_std, asc_std]
    winner = OUR_LABEL if our_mean < asc_mean else ASC_LABEL

    bars = ax.bar(
        [OUR_LABEL, ASC_LABEL], values, yerr=errors, capsize=6,
        color=[cfg.COLOR_OUR_MODEL, cfg.COLOR_ASC], width=0.5, zorder=3,
        error_kw={"ecolor": cfg.COLOR_INK_SECONDARY, "elinewidth": 1.5},
    )
    for bar, val, name in zip(bars, values, [OUR_LABEL, ASC_LABEL]):
        if name == winner:
            bar.set_edgecolor(cfg.COLOR_GOOD)
            bar.set_linewidth(2.5)
        ax.annotate(f"{val:.2f}s", xy=(bar.get_x() + bar.get_width() / 2, val),
                    xytext=(0, 10), textcoords="offset points", ha="center",
                    fontsize=12, fontweight="bold")
        if name == winner:
            ax.annotate("WINNER", xy=(bar.get_x() + bar.get_width() / 2, val),
                        xytext=(0, 30), textcoords="offset points", ha="center",
                        fontsize=9.5, fontweight="bold", color=cfg.COLOR_GOOD)

    ax.set_title("Runtime Comparison", pad=32)
    ax.text(0.5, 1.06, "(lower is better, mean ± std across repeated fits)",
            transform=ax.transAxes, ha="center", fontsize=9.5,
            color=cfg.COLOR_INK_MUTED, style="italic")
    ax.set_ylabel("Wall-clock fit time (seconds)")
    ax.grid(axis="y", zorder=0)
    ax.set_axisbelow(True)
    ax.set_ylim(0, max(values) * 1.5)
    return _save(fig, "06_runtime_comparison.png")


def plot_metric_wins_overview(comparison_rows):
    """Headline chart: how many metrics each model wins."""
    voting = [r for r in comparison_rows if r["better_model"] in ("Our Model", "ASC")]
    our_wins = sum(1 for r in voting if r["better_model"] == "Our Model")
    asc_wins = sum(1 for r in voting if r["better_model"] == "ASC")

    fig, ax = plt.subplots(figsize=(7.5, 5.5))
    bars = ax.bar([OUR_LABEL, ASC_LABEL], [our_wins, asc_wins],
                  color=[cfg.COLOR_OUR_MODEL, cfg.COLOR_ASC], width=0.45, zorder=3)
    winner = OUR_LABEL if our_wins > asc_wins else (ASC_LABEL if asc_wins > our_wins else None)
    for bar, val, name in zip(bars, [our_wins, asc_wins], [OUR_LABEL, ASC_LABEL]):
        if name == winner:
            bar.set_edgecolor(cfg.COLOR_GOOD)
            bar.set_linewidth(3)
        ax.annotate(str(val), xy=(bar.get_x() + bar.get_width() / 2, val),
                    xytext=(0, 8), textcoords="offset points", ha="center",
                    fontsize=16, fontweight="bold")

    ax.set_title("Model Performance Overview\nMetrics Won", pad=14)
    ax.set_ylabel(f"Metrics won (out of {len(voting)} evaluated)")
    ax.set_ylim(0, len(voting) + 1)
    ax.set_yticks(range(0, len(voting) + 2))
    ax.grid(axis="y", zorder=0)
    ax.set_axisbelow(True)

    metric_names = "\n".join(f"• {r['metric']}: {r['better_model']}" for r in voting)
    ax.text(1.05, 0.5, metric_names, transform=ax.transAxes, fontsize=9,
            va="center", ha="left", color=cfg.COLOR_INK_SECONDARY)

    return _save(fig, "01_model_performance_overview.png")


def plot_cluster_pca(X_numeric, texts, our_labels, asc_labels, svd_components, random_state):
    from app.ml.model_comparison.eval_space import build_common_eval_space
    X_common = build_common_eval_space(X_numeric, texts, svd_components, random_state)
    coords = PCA(n_components=2, random_state=random_state).fit_transform(X_common)

    fig, axes = plt.subplots(1, 2, figsize=(13, 5.8))

    for ax, labels, title, color_seed in [
        (axes[0], our_labels, f"{OUR_LABEL} Clusters (k={np.unique(our_labels).size})", 0),
        (axes[1], asc_labels, f"{ASC_LABEL} Clusters (k={np.unique(asc_labels).size})", 0),
    ]:
        unique = np.unique(labels)
        for i, c in enumerate(unique):
            mask = labels == c
            ax.scatter(coords[mask, 0], coords[mask, 1], s=14, alpha=0.75,
                       color=cfg.CLUSTER_PALETTE[i % len(cfg.CLUSTER_PALETTE)],
                       label=f"Cluster {c}", edgecolors="none")
        ax.set_title(title)
        ax.set_xlabel("PCA Component 1")
        ax.set_ylabel("PCA Component 2")
        ax.grid(True, zorder=0)
        ax.set_axisbelow(True)
        ax.legend(loc="upper right", fontsize=8, framealpha=0.9, markerscale=1.4)

    fig.suptitle("Cluster Visualization (PCA Projection of Shared Evaluation Space)",
                 fontsize=14, fontweight="bold", y=1.02)
    return _save(fig, "07_cluster_visualization_pca.png")


def plot_cluster_size_distribution(our_labels, asc_labels):
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))

    for ax, labels, title, color in [
        (axes[0], our_labels, OUR_LABEL, cfg.COLOR_OUR_MODEL),
        (axes[1], asc_labels, ASC_LABEL, cfg.COLOR_ASC),
    ]:
        unique, counts = np.unique(labels, return_counts=True)
        bars = ax.bar([str(u) for u in unique], counts, color=color, width=0.6, zorder=3)
        for bar, c in zip(bars, counts):
            ax.annotate(str(c), xy=(bar.get_x() + bar.get_width() / 2, c),
                        xytext=(0, 5), textcoords="offset points", ha="center",
                        fontsize=10, fontweight="bold")
        ax.set_title(f"{title} — Cluster Sizes (k={unique.size})")
        ax.set_xlabel("Cluster")
        ax.set_ylabel("Number of Companies")
        ax.grid(axis="y", zorder=0)
        ax.set_axisbelow(True)

    fig.suptitle("Cluster Size Distribution", fontsize=14, fontweight="bold", y=1.03)
    fig.tight_layout()
    return _save(fig, "08_cluster_size_distribution.png")


def plot_robustness(our_robust_records, asc_robust_records):
    import pandas as pd
    df_our = pd.DataFrame(our_robust_records)
    df_asc = pd.DataFrame(asc_robust_records)

    algorithms = cfg.ROBUSTNESS_ALGORITHMS
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.8))

    for ax, metric, title, higher_is_better in [
        (axes[0], "silhouette", "Silhouette Score", True),
        (axes[1], "intra_inter_ratio", "Intra/Inter Ratio", False),
    ]:
        x = np.arange(len(algorithms))
        width = 0.35

        our_means = [df_our[df_our.algorithm == a][metric].mean() for a in algorithms]
        our_stds = [df_our[df_our.algorithm == a][metric].std() for a in algorithms]
        asc_means = [df_asc[df_asc.algorithm == a][metric].mean() for a in algorithms]
        asc_stds = [df_asc[df_asc.algorithm == a][metric].std() for a in algorithms]

        ax.bar(x - width / 2, our_means, width, yerr=our_stds, capsize=4,
               label=OUR_LABEL, color=cfg.COLOR_OUR_MODEL, zorder=3,
               error_kw={"ecolor": cfg.COLOR_INK_SECONDARY, "elinewidth": 1.2})
        ax.bar(x + width / 2, asc_means, width, yerr=asc_stds, capsize=4,
               label=ASC_LABEL, color=cfg.COLOR_ASC, zorder=3,
               error_kw={"ecolor": cfg.COLOR_INK_SECONDARY, "elinewidth": 1.2})

        ax.set_xticks(x)
        ax.set_xticklabels([a.replace("kmed", "K-med").replace("kmeans", "K-means") for a in algorithms])
        direction = "higher better" if higher_is_better else "lower better"
        ax.set_title(f"{title}\n({direction}, mean ± std over {len(cfg.ROBUSTNESS_SEEDS)} seeds)")
        ax.grid(axis="y", zorder=0)
        ax.set_axisbelow(True)
        ax.legend(fontsize=9)

    fig.suptitle("Robustness Across Clustering Algorithms & Random Seeds",
                 fontsize=14, fontweight="bold", y=1.04)
    fig.tight_layout()
    return _save(fig, "09_robustness_comparison.png")


def generate_all_plots(results: dict) -> list:
    paths = []
    report = results["report"]
    our_m, asc_m = report["our_model"]["metrics"], report["asc"]["metrics"]

    paths.append(plot_metric_wins_overview(report["comparison_table"]))
    paths.append(plot_silhouette(our_m["silhouette"], asc_m["silhouette"]))
    paths.append(plot_calinski_harabasz(our_m["calinski_harabasz"], asc_m["calinski_harabasz"]))
    paths.append(plot_davies_bouldin(our_m["davies_bouldin"], asc_m["davies_bouldin"]))
    paths.append(plot_intra_inter_ratio(our_m["intra_inter_ratio"], asc_m["intra_inter_ratio"]))
    paths.append(plot_runtime(
        report["our_model"]["runtime_mean_s"], report["our_model"]["runtime_std_s"],
        report["asc"]["runtime_mean_s"], report["asc"]["runtime_std_s"],
    ))
    paths.append(plot_cluster_pca(
        results["X_numeric"], results["texts"],
        results["our_result"].labels, results["asc_result"].labels,
        cfg.OUR_MODEL_SVD_COMPONENTS, cfg.RANDOM_STATE,
    ))
    paths.append(plot_cluster_size_distribution(results["our_result"].labels, results["asc_result"].labels))
    paths.append(plot_robustness(results["our_robust"], results["asc_robust"]))

    return paths
