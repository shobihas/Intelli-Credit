"""
Generates evaluation PNG plots for the trained credit risk models:
ROC curves, confusion matrix, feature importance, and a SHAP summary plot.
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import RocCurveDisplay, ConfusionMatrixDisplay, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from app.ml.train_model import FEATURE_COLUMNS

PLOTS_DIR = os.path.join(os.path.dirname(__file__), "plots")

# Mirrors app/ml/train_model.py hyperparameters. Trained in-memory here
# (rather than loading the checked-in joblib files) because trained_models/
# is root-owned and its pickles predate the installed scikit-learn version.
MODEL_SPECS = {
    "random_forest": RandomForestClassifier(n_estimators=200, max_depth=10, random_state=42, n_jobs=-1),
    "logistic_regression": LogisticRegression(max_iter=1000, random_state=42, C=1.0),
    "gradient_boosting": GradientBoostingClassifier(n_estimators=200, max_depth=5, learning_rate=0.1, random_state=42),
}


def _load_and_split():
    data_path = os.path.join(os.path.dirname(__file__), "credit_data.csv")
    df = pd.read_csv(data_path)
    X = df[FEATURE_COLUMNS]
    y = df["loan_default"]

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    X_train, X_test, y_train, y_test = train_test_split(
        X_scaled, y, test_size=0.2, random_state=42, stratify=y
    )
    return X_train, X_test, y_train, y_test


def _train_models(X_train, y_train):
    models = {}
    for name, spec in MODEL_SPECS.items():
        spec.fit(X_train, y_train)
        models[name] = spec
    return models


def plot_roc_curves(models: dict, X_test, y_test):
    fig, ax = plt.subplots(figsize=(7, 6))
    for name, model in models.items():
        RocCurveDisplay.from_estimator(model, X_test, y_test, ax=ax, name=name.replace("_", " ").title())
    ax.plot([0, 1], [0, 1], linestyle="--", color="gray", label="Chance")
    ax.set_title("ROC Curves — Credit Risk Models")
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(os.path.join(PLOTS_DIR, "roc_curves.png"), dpi=150)
    plt.close(fig)


def plot_confusion_matrix(best_name: str, best_model, X_test, y_test):
    fig, ax = plt.subplots(figsize=(5, 5))
    ConfusionMatrixDisplay.from_estimator(
        best_model, X_test, y_test, ax=ax,
        display_labels=["No Default", "Default"], cmap="Blues",
    )
    ax.set_title(f"Confusion Matrix — {best_name.replace('_', ' ').title()}")
    fig.tight_layout()
    fig.savefig(os.path.join(PLOTS_DIR, "confusion_matrix.png"), dpi=150)
    plt.close(fig)


def plot_feature_importance(best_name: str, best_model):
    if hasattr(best_model, "feature_importances_"):
        importances = best_model.feature_importances_
    elif hasattr(best_model, "coef_"):
        importances = np.abs(best_model.coef_[0])
    else:
        return

    order = np.argsort(importances)
    labels = [FEATURE_COLUMNS[i] for i in order]
    values = importances[order]

    fig, ax = plt.subplots(figsize=(8, 6))
    ax.barh(labels, values, color="#0f766e")
    ax.set_title(f"Feature Importance — {best_name.replace('_', ' ').title()}")
    ax.set_xlabel("Importance")
    fig.tight_layout()
    fig.savefig(os.path.join(PLOTS_DIR, "feature_importance.png"), dpi=150)
    plt.close(fig)


def plot_shap_summary(best_name: str, best_model, X_test):
    X_test_df = pd.DataFrame(X_test, columns=FEATURE_COLUMNS)

    if best_name in ("random_forest", "gradient_boosting"):
        explainer = shap.TreeExplainer(best_model)
    else:
        explainer = shap.LinearExplainer(best_model, X_test_df)

    shap_values = explainer.shap_values(X_test_df)
    if isinstance(shap_values, list):
        shap_values = shap_values[1]  # positive class

    fig = plt.figure(figsize=(8, 6))
    shap.summary_plot(shap_values, X_test_df, show=False)
    fig = plt.gcf()
    fig.tight_layout()
    fig.savefig(os.path.join(PLOTS_DIR, "shap_summary.png"), dpi=150, bbox_inches="tight")
    plt.close(fig)


def generate_all_plots():
    os.makedirs(PLOTS_DIR, exist_ok=True)

    X_train, X_test, y_train, y_test = _load_and_split()
    models = _train_models(X_train, y_train)

    best_name = max(
        models, key=lambda name: roc_auc_score(y_test, models[name].predict_proba(X_test)[:, 1])
    )
    best_model = models[best_name]

    print(f"Best model: {best_name} (AUC={roc_auc_score(y_test, best_model.predict_proba(X_test)[:, 1]):.4f})")

    plot_roc_curves(models, X_test, y_test)
    plot_confusion_matrix(best_name, best_model, X_test, y_test)
    plot_feature_importance(best_name, best_model)
    plot_shap_summary(best_name, best_model, X_test)

    print(f"Saved plots to {PLOTS_DIR}")


if __name__ == "__main__":
    generate_all_plots()
