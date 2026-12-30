"""
ML Model Training Script
Trains Random Forest, Logistic Regression, and Gradient Boosting classifiers
for corporate credit risk prediction.
"""

import json
import os
import logging
import joblib
import pandas as pd
import numpy as np
from sklearn.base import clone
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, confusion_matrix
)

logger = logging.getLogger(__name__)

FEATURE_COLUMNS = [
    "revenue", "profit", "debt_ratio", "current_ratio", "gst_filings",
    "litigation_flag", "sector_growth", "promoter_risk_score",
    "years_in_business", "interest_coverage", "revenue_growth",
    "cash_flow_positive",
]

MODEL_DIR = os.path.join(os.path.dirname(__file__), "trained_models")


METRICS_PATH = os.path.join(os.path.dirname(__file__), "plots", "model_metrics.json")

# Assumption, not measured from real loans: approving a borrower who defaults costs
# about 10x as much as turning away a good one (lost principal vs lost interest margin).
MISSED_DEFAULT_COST = 10
WRONG_REJECTION_COST = 1


def prepare(raw, feature_range) -> np.ndarray:
    """Raw features (revenue in ₹ lakhs) -> model inputs.
    Values are kept inside the range the model was trained on, because beyond it the model
    is only guessing. Revenue is then put on a log scale: 10x bigger is one step, not 10."""
    low, high = feature_range
    prepared = np.clip(np.asarray(raw, dtype=float), low, high)
    column = FEATURE_COLUMNS.index("revenue")
    prepared[:, column] = np.log10(prepared[:, column])
    return prepared


def choose_reject_cutoff(y_true, probabilities) -> float:
    """Return the default probability at or above which rejecting is cheapest overall."""
    y_true = np.asarray(y_true)
    probabilities = np.asarray(probabilities)

    def cost(cutoff):
        rejected = probabilities >= cutoff
        missed = np.sum(~rejected & (y_true == 1))
        wrongly_rejected = np.sum(rejected & (y_true == 0))
        return missed * MISSED_DEFAULT_COST + wrongly_rejected * WRONG_REJECTION_COST

    return float(min(np.arange(0.02, 0.61, 0.005), key=cost).round(3))


def evaluate_at(y_true, probabilities, cutoff: float) -> dict:
    """Metrics when every loan at or above the cutoff is rejected."""
    rejected = (np.asarray(probabilities) >= cutoff).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, rejected, labels=[0, 1]).ravel()
    return {
        "cutoff": cutoff,
        "accuracy": round(accuracy_score(y_true, rejected), 4),
        "recall": round(recall_score(y_true, rejected, zero_division=0), 4),
        "precision": round(precision_score(y_true, rejected, zero_division=0), 4),
        "f1": round(f1_score(y_true, rejected, zero_division=0), 4),
        "defaulters_caught": int(tp),
        "defaulters_missed": int(fn),
        "good_loans_rejected": int(fp),
        "good_loans_approved": int(tn),
    }


def fit_and_evaluate(data_path: str = None) -> dict:
    """Fit all candidates in memory. The best model and the reject cutoff are chosen by
    cross-validation on the training split; the test split is only used to report."""
    if data_path is None:
        data_path = os.path.join(os.path.dirname(__file__), "credit_data.csv")

    if not os.path.exists(data_path):
        # Generate data if it doesn't exist
        from app.ml.generate_data import generate_credit_dataset
        df = generate_credit_dataset()
        df.to_csv(data_path, index=False)
    else:
        df = pd.read_csv(data_path)

    X_train, X_test, y_train, y_test = train_test_split(
        df[FEATURE_COLUMNS].values, df["loan_default"].values,
        test_size=0.2, random_state=42, stratify=df["loan_default"],
    )

    feature_range = (X_train.min(axis=0), X_train.max(axis=0))
    X_train, X_test = prepare(X_train, feature_range), prepare(X_test, feature_range)

    candidates = {
        "random_forest": RandomForestClassifier(
            n_estimators=200, max_depth=10, random_state=42, n_jobs=-1
        ),
        "logistic_regression": LogisticRegression(
            max_iter=1000, random_state=42, C=1.0
        ),
        "gradient_boosting": GradientBoostingClassifier(
            n_estimators=200, max_depth=5, learning_rate=0.1, random_state=42
        ),
    }
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    # Scaler is fitted on training rows only, so nothing leaks from the test split
    scaler = StandardScaler().fit(X_train)
    models, cv_probabilities, metrics = {}, {}, {}
    for name, model in candidates.items():
        cv_probabilities[name] = cross_val_predict(
            make_pipeline(StandardScaler(), clone(model)), X_train, y_train,
            cv=folds, method="predict_proba",
        )[:, 1]
        models[name] = model.fit(scaler.transform(X_train), y_train)
        test_probabilities = model.predict_proba(scaler.transform(X_test))[:, 1]
        metrics[name] = {
            "auc_roc": round(roc_auc_score(y_test, test_probabilities), 4),
            "cv_auc": round(roc_auc_score(y_train, cv_probabilities[name]), 4),
            "at_default_cutoff": evaluate_at(y_test, test_probabilities, 0.5),
        }

    best = max(metrics, key=lambda name: metrics[name]["cv_auc"])
    cutoff = choose_reject_cutoff(y_train, cv_probabilities[best])
    X_test_scaled = scaler.transform(X_test)
    metrics[best]["at_reject_cutoff"] = evaluate_at(
        y_test, models[best].predict_proba(X_test_scaled)[:, 1], cutoff
    )

    return {
        "models": models, "scaler": scaler, "feature_range": feature_range, "best_model": best, "reject_cutoff": cutoff,
        "metrics": metrics, "X_test": X_test_scaled, "y_test": y_test,
    }


def train_models(data_path: str = None) -> dict:
    """Train all credit risk models and save to disk."""
    os.makedirs(MODEL_DIR, exist_ok=True)
    fitted = fit_and_evaluate(data_path)

    for name, model in fitted["models"].items():
        joblib.dump(model, os.path.join(MODEL_DIR, f"{name}.joblib"))
    joblib.dump(fitted["scaler"], os.path.join(MODEL_DIR, "scaler.joblib"))
    joblib.dump(fitted["feature_range"], os.path.join(MODEL_DIR, "feature_range.joblib"))
    joblib.dump(FEATURE_COLUMNS, os.path.join(MODEL_DIR, "feature_columns.joblib"))
    joblib.dump(fitted["best_model"], os.path.join(MODEL_DIR, "best_model.joblib"))
    joblib.dump(fitted["reject_cutoff"], os.path.join(MODEL_DIR, "reject_cutoff.joblib"))

    return {
        "data": "synthetic (app/ml/generate_data.py), not real loans",
        "best_model": fitted["best_model"],
        "reject_cutoff": fitted["reject_cutoff"],
        "cost_ratio": f"{MISSED_DEFAULT_COST}:{WRONG_REJECTION_COST}",
        "models": fitted["metrics"],
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    report = json.dumps(train_models(), indent=2)
    with open(METRICS_PATH, "w", encoding="utf-8") as f:
        f.write(report + "\n")
    print(report)
