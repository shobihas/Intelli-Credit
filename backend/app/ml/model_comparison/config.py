"""Shared configuration for the Our Model vs ASC clustering comparison."""

import os

RANDOM_STATE = 42

ML_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(ML_DIR, "credit_data.csv")
PLOTS_DIR = os.path.join(ML_DIR, "plots", "model_comparison")
REPORT_JSON_PATH = os.path.join(PLOTS_DIR, "comparison_report.json")
REPORT_MD_PATH = os.path.join(PLOTS_DIR, "comparison_report.md")

NUMERIC_FEATURES = [
    "revenue", "profit", "debt_ratio", "current_ratio", "gst_filings",
    "litigation_flag", "sector_growth", "promoter_risk_score",
    "years_in_business", "interest_coverage", "revenue_growth",
    "cash_flow_positive",
]

# k search range for both models (number of clusters)
K_RANGE = range(2, 9)

# ASC: lambda grid for the numeric/text similarity fusion weight (paper Eq. 7, 0.05 steps)
LAMBDA_GRID_STEP = 0.05

# Our Model: numeric/text fusion weight grid
ALPHA_GRID_STEP = 0.1

# Text feature settings
ASC_VOCAB_SIZE = 25          # mirrors the paper's "top-20 entities" (we use 25)
OUR_MODEL_TFIDF_FEATURES = 120
OUR_MODEL_SVD_COMPONENTS = 10

# Robustness testing
ROBUSTNESS_ALGORITHMS = ["kmeans", "kmedians", "kmedoids"]
ROBUSTNESS_SEEDS = [0, 1, 2, 3, 4]

# Runtime benchmarking
RUNTIME_REPEATS = 3

# ---- Design-system palette (validated categorical slots 1 & 2, plus status colors) ----
COLOR_OUR_MODEL = "#2a78d6"     # categorical slot 1 (blue)
COLOR_ASC = "#eb6834"           # categorical slot 2 (orange)
COLOR_GOOD = "#0ca30c"          # status: good / winner
COLOR_CRITICAL = "#d03b3b"      # status: critical
COLOR_INK_PRIMARY = "#0b0b0b"
COLOR_INK_SECONDARY = "#52514e"
COLOR_INK_MUTED = "#898781"
COLOR_GRIDLINE = "#e1e0d9"
COLOR_SURFACE = "#fcfcfb"
COLOR_BASELINE = "#c3c2b7"

CLUSTER_PALETTE = [
    "#2a78d6", "#eb6834", "#1baf7a", "#eda100",
    "#e87ba4", "#4a3aa7", "#e34948", "#008300",
]
