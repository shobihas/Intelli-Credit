"""
Dataset preparation for the Our Model vs ASC comparison.

The ASC paper (Han et al.) clusters SMEs using two heterogeneous data
sources: (1) numerical financial ratios and (2) free-text quarterly audit
records. This project's `credit_data.csv` only has the numerical side (12
financial/operational features used by the existing credit-risk
classifiers). To run a genuine heterogeneous-data comparison, we synthesize
a short audit-style text record for every company, built deterministically
from that same company's numeric attributes (litigation flag, cash flow
sign, debt ratio, revenue growth, promoter risk, sector growth, etc.), so
the text carries real, attributable signal rather than random noise -
mirroring how the paper's own quarterly survey text reflects each firm's
actual condition. This is documented explicitly: every clustering metric
reported downstream is computed by running both models on this dataset,
never hand-entered.

`loan_default` is repurposed as the paper's approved/rejected labels to
build the must-link / cannot-link sets used by ASC's similarity-weight
optimization (Eq. 7): non-defaulting firms are treated as the "approved"
must-link set, defaulting firms as the "rejected" cannot-link set.
"""

import os
import numpy as np
import pandas as pd

from app.ml.model_comparison.config import DATA_PATH, NUMERIC_FEATURES, RANDOM_STATE


def load_raw_data() -> pd.DataFrame:
    if not os.path.exists(DATA_PATH):
        raise FileNotFoundError(f"credit_data.csv not found at {DATA_PATH}")
    return pd.read_csv(DATA_PATH)


def _bucket_terms(row: pd.Series, rng: np.random.RandomState, medians: pd.Series) -> list:
    """Deterministically derive a bag of audit-style terms from one company's numeric profile."""
    terms = []

    if row["litigation_flag"] == 1:
        terms += ["litigation", "legal dispute", "litigation pending"]
    else:
        terms += ["no litigation record"]

    if row["cash_flow_positive"] == 1:
        terms += ["steady cash flow", "timely payments", "healthy cash flow"]
    else:
        terms += ["cash flow strain", "delayed payment", "bill delinquency"]

    if row["debt_ratio"] > medians["debt_ratio"]:
        terms += ["debt restructuring", "high leverage concerns"]
    else:
        terms += ["conservative leverage"]

    if row["revenue_growth"] > 0.15:
        terms += ["expansion", "new product launch", "capacity expansion", "order growth"]
    elif row["revenue_growth"] < -0.05:
        terms += ["sales decline", "order slowdown", "consumer demand weak"]
    else:
        terms += ["stable order volume", "consumer demand steady"]

    if row["promoter_risk_score"] > medians["promoter_risk_score"]:
        terms += ["promoter concerns", "governance review", "boss not contacted"]
    else:
        terms += ["stable management", "boss available"]

    if row["years_in_business"] > 20:
        terms += ["established client base", "long-standing operations", "supplier network"]
    else:
        terms += ["recently expanded operations", "new supplier"]

    if row["sector_growth"] > medians["sector_growth"]:
        terms += ["social recruitment", "hiring drive", "increased headcount", "monthly salary raise"]
    else:
        terms += ["stable headcount", "employee retention"]

    if row["interest_coverage"] < 1.5:
        terms += ["interest coverage strain", "tax filing delay"]
    else:
        terms += ["interest coverage healthy", "tax filing on time"]

    if row["gst_filings"] < 6:
        terms += ["gst filing gap", "inventory review"]
    else:
        terms += ["gst filings current", "inventory turnover normal"]

    filler_pool = ["enterprise", "employee", "rent", "factory", "raw material",
                   "product", "price", "profit", "epidemic recovery", "water and electricity"]
    terms += list(rng.choice(filler_pool, size=3, replace=False))

    return terms


def synthesize_textual_records(df: pd.DataFrame) -> list:
    """Build one audit-style text record per row, seeded per-row for reproducibility."""
    medians = df[NUMERIC_FEATURES].median()
    texts = []
    for i, (_, row) in enumerate(df.iterrows()):
        rng = np.random.RandomState(RANDOM_STATE + i)
        terms = _bucket_terms(row, rng, medians)
        rng.shuffle(terms)
        texts.append(" ".join(terms))
    return texts


def prepare_dataset():
    """
    Returns:
        df: full dataframe (with loan_default)
        X_numeric: (n, p) numeric feature matrix (raw, unscaled)
        texts: list[str] of length n, synthesized audit text
        must_link_idx: indices of non-default ("approved") firms
        cannot_link_idx: indices of default ("rejected") firms
    """
    df = load_raw_data().reset_index(drop=True)
    X_numeric = df[NUMERIC_FEATURES].to_numpy(dtype=float)
    texts = synthesize_textual_records(df)

    must_link_idx = df.index[df["loan_default"] == 0].to_numpy()
    cannot_link_idx = df.index[df["loan_default"] == 1].to_numpy()

    return df, X_numeric, texts, must_link_idx, cannot_link_idx
