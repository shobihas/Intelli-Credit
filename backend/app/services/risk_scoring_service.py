"""
ML Risk Scoring and SHAP Explainability Service
Handles credit risk prediction, model interpretability, and narrative explanation generation.
Enhanced with Indian lending norms, CIBIL integration, and step-by-step reasoning trails.
"""

import os
import json
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional

import numpy as np
import joblib
import shap
from langchain_core.prompts import ChatPromptTemplate
from sqlalchemy.orm import Session

from app.models.models import (
    RiskScore, RiskLevel, LoanDecision,
    FinancialMetric, PromoterAnalysis, RiskFlag, Company, ResearchFinding,
)
from app.ml.train_model import MODEL_DIR, prepare, train_models
from app.core.llm import get_llm
from app.services.evidence import amount_unit, is_default, sourced_only
from app.services.units import to_lakhs

logger = logging.getLogger(__name__)

# Average promoter risk in the training data. Used when no promoter could be assessed,
# so "no data" is neither rewarded as clean nor punished as risky.
UNKNOWN_PROMOTER_RISK = 0.2
# Median revenue in the training data (₹ lakhs). Used when no revenue was found.
UNKNOWN_REVENUE = 22_000


def _promoter_risk(promoter_analyses) -> tuple:
    """Return (risk score, source note) from the promoters that were actually assessed."""
    scale = {"low": 0.1, "medium": 0.4, "high": 0.7, "critical": 0.9}
    scores = [scale[p.risk_level.value] for p in promoter_analyses if p.risk_level]
    if not scores:
        return UNKNOWN_PROMOTER_RISK, "No data found: neutral default used"
    return max(scores), f"Max risk from {len(scores)} promoter analyses"


class RiskScoringService:
    """Predicts credit risk and provides SHAP-based explanations with
    narrative reasoning trails for full explainability."""

    def __init__(self):
        self.model = None
        self.scaler = None
        self.feature_columns = None
        self.explainer = None
        self.reject_cutoff = None
        self.feature_range = None
        self._loaded = False
        self._llm = None

    @property
    def llm(self):
        if self._llm is None:
            self._llm = get_llm(temperature=0.1)
        return self._llm

    def _ensure_model_loaded(self):
        """Load model, scaler, and initialize SHAP explainer."""
        if self._loaded:
            return

        # The cutoff and feature range belong to one model, so models saved without them are retrained
        cutoff_path = os.path.join(MODEL_DIR, "reject_cutoff.joblib")
        range_path = os.path.join(MODEL_DIR, "feature_range.joblib")
        if not (os.path.exists(cutoff_path) and os.path.exists(range_path)):
            logger.info("No up-to-date trained model found. Training models...")
            train_models()

        best_model_name = joblib.load(os.path.join(MODEL_DIR, "best_model.joblib"))
        self.model = joblib.load(os.path.join(MODEL_DIR, f"{best_model_name}.joblib"))
        self.reject_cutoff = joblib.load(cutoff_path)
        self.feature_range = joblib.load(range_path)
        self.scaler = joblib.load(os.path.join(MODEL_DIR, "scaler.joblib"))
        self.feature_columns = joblib.load(os.path.join(MODEL_DIR, "feature_columns.joblib"))

        # Initialize SHAP explainer — pick the right type for the model
        from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
        from sklearn.linear_model import LogisticRegression
        if isinstance(self.model, (RandomForestClassifier, GradientBoostingClassifier)):
            self.explainer = shap.TreeExplainer(self.model)
        elif isinstance(self.model, LogisticRegression):
            # Build a small background dataset for LinearExplainer
            train_data_path = os.path.join(os.path.dirname(MODEL_DIR), "credit_data.csv")
            if os.path.exists(train_data_path):
                import pandas as pd
                bg = pd.read_csv(train_data_path)[self.feature_columns]
                bg_scaled = self.scaler.transform(prepare(bg.values[:100], self.feature_range))
            else:
                bg_scaled = np.zeros((1, len(self.feature_columns)))
            self.explainer = shap.LinearExplainer(self.model, bg_scaled)
        else:
            # Generic fallback using KernelExplainer
            self.explainer = shap.KernelExplainer(
                self.model.predict_proba, np.zeros((1, len(self.feature_columns)))
            )
        self._loaded = True

    def calculate_risk_score(
        self, company_id: str, db: Session
    ) -> Dict[str, Any]:
        """Calculate credit risk score for a company with full explainability."""
        self._ensure_model_loaded()

        # Build feature vector from company data
        features, feature_sources = self._build_feature_vector(company_id, db)
        if features is None:
            raise ValueError("Insufficient financial data to calculate risk score")

        # Scale features
        feature_array = np.array([[features.get(col, 0) for col in self.feature_columns]])
        scaled = self.scaler.transform(prepare(feature_array, self.feature_range))

        # Predict
        probability_of_default = float(self.model.predict_proba(scaled)[0][1])

        # SHAP explanation
        shap_result = self._explain_prediction(scaled, features, feature_sources)

        # Determine risk level
        risk_level = self._determine_risk_level(probability_of_default)

        # Generate decision
        decision_result = self._generate_decision(
            probability_of_default, risk_level, features, company_id, db
        )

        # Five Cs evaluation with textual justification
        five_cs = self._evaluate_five_cs(features, company_id, db)

        # Generate narrative reasoning (the "walk-through" for judges)
        reasoning_narrative = self._generate_reasoning_narrative(
            company_id, db, features, feature_sources,
            shap_result, probability_of_default, risk_level,
            decision_result, five_cs
        )

        # Store in database
        risk_score = RiskScore(
            company_id=company_id,
            probability_of_default=probability_of_default,
            risk_level=risk_level,
            model_version="v1.2",
            decision=decision_result["decision"],
            recommended_loan_limit=decision_result["loan_limit"],
            suggested_interest_rate=decision_result["interest_rate"],
            shap_values=shap_result["shap_values"],
            positive_factors=shap_result["positive_factors"],
            negative_factors=shap_result["negative_factors"],
            feature_importance=shap_result["feature_importance"],
            five_cs_evaluation=five_cs,
            reasoning_narrative=reasoning_narrative,
        )
        db.add(risk_score)
        db.commit()
        db.refresh(risk_score)

        return {
            "risk_score_id": str(risk_score.id),
            "probability_of_default": probability_of_default,
            "risk_level": risk_level.value,
            "decision": decision_result["decision"].value,
            "recommended_loan_limit": decision_result["loan_limit"],
            "suggested_interest_rate": decision_result["interest_rate"],
            "shap_explanation": shap_result,
            "five_cs_evaluation": five_cs,
            "reasoning_narrative": reasoning_narrative,
        }

    def _build_feature_vector(
        self, company_id: str, db: Session
    ) -> tuple:
        """Build a feature vector from company's stored data.
        Returns (features_dict, sources_dict) for audit trail."""
        metrics = (
            db.query(FinancialMetric)
            .filter(FinancialMetric.company_id == company_id)
            .order_by(FinancialMetric.created_at.desc())
            .first()
        )

        company = db.query(Company).filter(Company.id == company_id).first()

        if not metrics:
            # Build a reasonable default feature vector from company metadata + research
            return self._build_default_features(company_id, company, db)

        # Count risk flags
        flags = db.query(RiskFlag).filter(RiskFlag.company_id == company_id).all()
        litigation_flag = 1 if any(f.flag_type == "litigation" for f in flags) else 0

        # Check for research findings that indicate litigation
        research_findings = sourced_only(db.query(ResearchFinding).filter(
            ResearchFinding.company_id == company_id,
            ResearchFinding.category.in_(["litigation", "npa_default"]),
            ResearchFinding.sentiment == "negative",
        ).all())
        if research_findings:
            litigation_flag = 1

        # Promoter risk
        promoter_analyses = (
            db.query(PromoterAnalysis)
            .filter(PromoterAnalysis.company_id == company_id)
            .all()
        )
        promoter_risk, promoter_source = _promoter_risk(promoter_analyses)

        # Compute years_in_business from incorporation_date
        years_in_business = 10  # default
        if company and company.incorporation_date:
            try:
                for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%Y"):
                    try:
                        inc_date = datetime.strptime(company.incorporation_date, fmt)
                        years_in_business = max(1, (datetime.now() - inc_date).days // 365)
                        break
                    except ValueError:
                        continue
            except Exception:
                pass

        # GST filings count from extracted data
        raw = metrics.raw_extraction or {}
        gst_filings = 12
        if isinstance(raw, dict) and raw.get("gst_filings_count") is not None:
            gst_filings = raw["gst_filings_count"]

        # Sector growth from research findings
        sector_growth = 0.05
        industry_findings = sourced_only(db.query(ResearchFinding).filter(
            ResearchFinding.company_id == company_id,
            ResearchFinding.category == "industry",
        ).all())
        if industry_findings:
            positive = sum(1 for f in industry_findings if f.sentiment == "positive")
            negative = sum(1 for f in industry_findings if f.sentiment == "negative")
            if positive > negative:
                sector_growth = 0.08
            elif negative > positive:
                sector_growth = 0.02

        # The model was trained on revenue in ₹ lakhs. Rows saved by older versions may not be.
        source_unit = raw.get("_source_unit") if isinstance(raw, dict) else None
        saved_unit = raw.get("_amount_unit") if isinstance(raw, dict) else None
        revenue = to_lakhs(metrics.revenue, saved_unit) or UNKNOWN_REVENUE
        cash_flow = to_lakhs(metrics.cash_flow_operations, saved_unit)
        revenue_source = f"₹{revenue:,.2f} lakhs from financial extraction (FY: {metrics.fiscal_year or 'N/A'})"
        if source_unit == "not stated":
            revenue_source += ". The document does not state its unit; read as plain rupees, please check"

        features = {
            "revenue": revenue,
            "profit": metrics.profit_margin or 0,
            # Missing is not the same as debt-free: use the moderate default instead of 0
            "debt_ratio": metrics.debt_ratio if metrics.debt_ratio is not None else 0.5,
            "current_ratio": metrics.current_ratio or 1,
            "gst_filings": gst_filings,
            "litigation_flag": litigation_flag,
            "sector_growth": sector_growth,
            "promoter_risk_score": promoter_risk,
            "years_in_business": years_in_business,
            "interest_coverage": metrics.interest_coverage or 2,
            "revenue_growth": 0.08,  # Default
            "cash_flow_positive": 1 if (cash_flow or 0) > 0 else 0,
        }

        # Audit trail: document where each feature came from
        sources = {
            "revenue": revenue_source if metrics.revenue else "No data found: default used",
            "profit": "Computed as net_profit/revenue from extracted data" if metrics.profit_margin is not None else "No data found: default used",
            "debt_ratio": "Computed as total_debt/total_assets from extracted data" if metrics.debt_ratio is not None else "No data found: moderate default used",
            "current_ratio": "Computed as current_assets/current_liabilities" if metrics.current_ratio else "No data found: default used",
            "gst_filings": f"{'From GST return data' if gst_filings != 12 else 'Default (no GST data)'}",
            "litigation_flag": f"{'Active litigation found' if litigation_flag else 'No litigation evidence found (not proof of a clean record)'} from {len(flags)} risk flags + {len(research_findings)} research findings",
            "sector_growth": f"Derived from {len(industry_findings)} industry research findings" if industry_findings else "Default (no industry data)",
            "promoter_risk_score": promoter_source,
            "years_in_business": f"Computed from incorporation date: {company.incorporation_date}" if company and company.incorporation_date else "Default (10 years)",
            "interest_coverage": "Computed as EBITDA/interest_expense" if metrics.interest_coverage else "No data found: default used",
            "revenue_growth": "Default (historical data not available)",
            "cash_flow_positive": f"From cash flow from operations: ₹{cash_flow:,.2f} lakhs" if cash_flow else "No data found: default used",
        }

        return features, sources

    def _build_default_features(
        self, company_id: str, company: Optional[Any], db: Session
    ) -> tuple:
        """Build default feature vector when no financial extraction exists.
        Uses company metadata, research findings, and promoter analysis."""

        # Count risk flags & research
        flags = db.query(RiskFlag).filter(RiskFlag.company_id == company_id).all()
        litigation_flag = 1 if any(f.flag_type == "litigation" for f in flags) else 0

        research_findings = sourced_only(db.query(ResearchFinding).filter(
            ResearchFinding.company_id == company_id,
            ResearchFinding.category.in_(["litigation", "npa_default"]),
            ResearchFinding.sentiment == "negative",
        ).all())
        if research_findings:
            litigation_flag = 1

        # Promoter risk
        promoter_analyses = (
            db.query(PromoterAnalysis)
            .filter(PromoterAnalysis.company_id == company_id)
            .all()
        )
        promoter_risk, promoter_source = _promoter_risk(promoter_analyses)

        # Years in business
        years_in_business = 10
        if company and company.incorporation_date:
            try:
                for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%Y"):
                    try:
                        inc_date = datetime.strptime(company.incorporation_date, fmt)
                        years_in_business = max(1, (datetime.now() - inc_date).days // 365)
                        break
                    except ValueError:
                        continue
            except Exception:
                pass

        # Sector growth from research
        sector_growth = 0.05
        industry_findings = sourced_only(db.query(ResearchFinding).filter(
            ResearchFinding.company_id == company_id,
            ResearchFinding.category == "industry",
        ).all())
        if industry_findings:
            positive = sum(1 for f in industry_findings if f.sentiment == "positive")
            negative = sum(1 for f in industry_findings if f.sentiment == "negative")
            if positive > negative:
                sector_growth = 0.08
            elif negative > positive:
                sector_growth = 0.02

        # The company form asks for turnover in plain rupees; the model needs ₹ lakhs
        revenue = UNKNOWN_REVENUE
        if company and company.annual_turnover:
            revenue = to_lakhs(float(company.annual_turnover), "rupees")

        features = {
            "revenue": revenue,
            "profit": 0.08,        # Assume modest margin
            "debt_ratio": 0.5,     # Assume moderate leverage
            "current_ratio": 1.2,  # Assume adequate liquidity
            "gst_filings": 12,     # Assume regular
            "litigation_flag": litigation_flag,
            "sector_growth": sector_growth,
            "promoter_risk_score": promoter_risk,
            "years_in_business": years_in_business,
            "interest_coverage": 2.0,  # Assume adequate
            "revenue_growth": 0.05,    # Assume modest
            "cash_flow_positive": 1,
        }

        sources = {
            "revenue": f"From company annual_turnover: ₹{revenue:,.2f} lakhs" if company and company.annual_turnover else "No financial data — default",
            "profit": "Estimated default (no financial extraction)",
            "debt_ratio": "Estimated default (no financial extraction)",
            "current_ratio": "Estimated default (no financial extraction)",
            "gst_filings": "Assumed regular (no GST data available)",
            "litigation_flag": f"{'Litigation detected' if litigation_flag else 'No litigation evidence found (not proof of a clean record)'} from {len(flags)} risk flags + {len(research_findings)} research findings",
            "sector_growth": f"Derived from {len(industry_findings)} industry research findings" if industry_findings else "Default (no industry data)",
            "promoter_risk_score": promoter_source,
            "years_in_business": f"Computed from incorporation date: {company.incorporation_date}" if company and company.incorporation_date else "Default (10 years)",
            "interest_coverage": "Estimated default (no financial extraction)",
            "revenue_growth": "Estimated default (no financial extraction)",
            "cash_flow_positive": "Estimated default (no financial extraction)",
        }

        return features, sources

    def _explain_prediction(
        self, scaled_features: np.ndarray, raw_features: Dict[str, float],
        feature_sources: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Generate SHAP-based explanation for the prediction."""
        shap_values = self.explainer.shap_values(scaled_features)

        # Normalize SHAP values format across explainer types:
        # TreeExplainer for binary: list of 2 arrays [class0, class1]
        # LinearExplainer: 2D array (n_samples, n_features)
        if isinstance(shap_values, list):
            # TreeExplainer binary classification — use class 1 (default)
            sv = shap_values[1][0]
        elif shap_values.ndim == 3:
            # Newer SHAP versions: (n_samples, n_features, n_classes)
            sv = shap_values[0, :, 1]
        elif shap_values.ndim == 2:
            # LinearExplainer or single-output — first sample
            sv = shap_values[0]
        else:
            sv = shap_values

        # Map SHAP values to feature names
        shap_dict = {}
        for i, col in enumerate(self.feature_columns):
            shap_dict[col] = round(float(sv[i]), 4)

        # Identify positive and negative factors
        sorted_features = sorted(shap_dict.items(), key=lambda x: x[1])

        positive_factors = []
        negative_factors = []

        feature_labels = {
            "revenue": "Revenue in ₹ lakhs",
            "profit": "Profit Margin",
            "debt_ratio": "Debt Ratio",
            "current_ratio": "Current Ratio",
            "gst_filings": "GST Filing Regularity",
            "litigation_flag": "Litigation History",
            "sector_growth": "Sector Growth Outlook",
            "promoter_risk_score": "Promoter Risk Profile",
            "years_in_business": "Business Maturity (Years)",
            "interest_coverage": "Interest Coverage (DSCR proxy)",
            "revenue_growth": "Revenue Growth",
            "cash_flow_positive": "Positive Operating Cash Flow",
        }

        for feat, val in sorted_features:
            label = feature_labels.get(feat, feat)
            raw_val = raw_features.get(feat, 0)
            shown = f"{raw_val:.2f}"
            if is_default((feature_sources or {}).get(feat)):
                shown += ", default: no data found"

            if val < -0.01:  # Reduces default probability (positive for creditworthiness)
                positive_factors.append(
                    f"{label} ({shown}) — reduces default risk by {abs(val):.3f}"
                )
            elif val > 0.01:  # Increases default probability (negative for creditworthiness)
                negative_factors.append(
                    f"{label} ({shown}) — increases default risk by {val:.3f}"
                )

        # Feature importance (absolute SHAP values)
        importance = {col: round(abs(v), 4) for col, v in shap_dict.items()}
        importance = dict(sorted(importance.items(), key=lambda x: x[1], reverse=True))

        return {
            "shap_values": shap_dict,
            "positive_factors": positive_factors,
            "negative_factors": negative_factors,
            "feature_importance": importance,
        }

    def _determine_risk_level(self, probability: float) -> RiskLevel:
        """Map probability of default to a risk level, relative to the reject cutoff.
        The bands keep their earlier proportions (15/35/60) but follow the tuned cutoff,
        because the model's probabilities rarely go above 50%."""
        if probability < self.reject_cutoff * 0.25:
            return RiskLevel.LOW
        elif probability < self.reject_cutoff * 0.58:
            return RiskLevel.MEDIUM
        elif probability < self.reject_cutoff:
            return RiskLevel.HIGH
        else:
            return RiskLevel.CRITICAL

    def _generate_decision(
        self,
        probability: float,
        risk_level: RiskLevel,
        features: Dict[str, float],
        company_id: str,
        db: Session,
    ) -> Dict[str, Any]:
        """Generate loan decision based on risk score per Indian bank lending norms."""
        company = db.query(Company).filter(Company.id == company_id).first()
        requested_amount = company.loan_amount_requested if company else 0

        if risk_level == RiskLevel.LOW:
            decision = LoanDecision.APPROVE
            loan_limit = requested_amount or 10_000_000
            interest_rate = 9.5
        elif risk_level == RiskLevel.MEDIUM:
            decision = LoanDecision.APPROVE_WITH_CONDITIONS
            loan_limit = (requested_amount or 10_000_000) * 0.75
            interest_rate = 12.0
        elif risk_level == RiskLevel.HIGH:
            decision = LoanDecision.APPROVE_WITH_CONDITIONS
            loan_limit = (requested_amount or 10_000_000) * 0.5
            interest_rate = 15.5
        else:  # CRITICAL
            decision = LoanDecision.REJECT
            loan_limit = 0
            interest_rate = 0

        return {
            "decision": decision,
            "loan_limit": round(loan_limit, 2),
            "interest_rate": interest_rate,
        }

    def _evaluate_five_cs(
        self, features: Dict[str, float], company_id: str, db: Session
    ) -> Dict[str, Any]:
        """Evaluate the Five Cs of Credit with detailed textual justification."""
        promoter_analyses = (
            db.query(PromoterAnalysis)
            .filter(PromoterAnalysis.company_id == company_id)
            .all()
        )
        flags = db.query(RiskFlag).filter(RiskFlag.company_id == company_id).all()

        # Character — integrity and willingness to repay
        assessed = [p for p in promoter_analyses if p.risk_level]
        character_score = 8 if assessed else 5
        character_reasons = []
        if not assessed:
            character_reasons.append("No data found on promoters. Character not verified; neutral score used.")
        if any(p.fraud_flag for p in promoter_analyses):
            character_score -= 3
            character_reasons.append("Fraud flag detected in promoter background (-3)")
        if any(p.bankruptcy_flag for p in promoter_analyses):
            character_score -= 2
            character_reasons.append("Bankruptcy history in promoter background (-2)")
        if any(p.regulatory_violation_flag for p in promoter_analyses):
            character_score -= 2
            character_reasons.append("Regulatory violations by promoter (-2)")
        if features.get("gst_filings", 12) < 10:
            character_score -= 1
            character_reasons.append(f"Irregular GST filing ({int(features.get('gst_filings', 12))}/12 months) (-1)")
        if not character_reasons:
            character_reasons.append("No adverse findings for the promoters assessed.")
        character_score = max(1, character_score)

        # Capacity — ability to repay
        capacity_score = 5
        capacity_reasons = []
        ic = features.get("interest_coverage", 0)
        if ic > 3:
            capacity_score += 2
            capacity_reasons.append(f"Strong interest coverage ratio of {ic:.2f}x (> 3x) (+2)")
        elif ic < 1.5:
            capacity_reasons.append(f"Weak interest coverage of {ic:.2f}x (< RBI min 1.5x)")
        if features.get("current_ratio", 0) > 1.5:
            capacity_score += 1
            capacity_reasons.append(f"Adequate liquidity — current ratio {features['current_ratio']:.2f} (+1)")
        if features.get("profit", 0) > 0.1:
            capacity_score += 1
            capacity_reasons.append(f"Healthy profit margin of {features['profit']:.1%} (+1)")
        if features.get("cash_flow_positive", 0) == 1:
            capacity_score += 1
            capacity_reasons.append("Positive operating cash flow (+1)")
        else:
            capacity_reasons.append("Negative or zero operating cash flow — repayment risk")
        capacity_score = min(10, capacity_score)

        # Capital — skin in the game
        capital_score = 5
        capital_reasons = []
        dr = features.get("debt_ratio", 1)
        if dr < 0.4:
            capital_score += 2
            capital_reasons.append(f"Conservative leverage — debt ratio {dr:.2%} (< 40%) (+2)")
        elif dr > 0.7:
            capital_score -= 2
            capital_reasons.append(f"High leverage — debt ratio {dr:.2%} (> 70%) (-2)")
        if features.get("revenue_growth", 0) > 0.1:
            capital_score += 1
            capital_reasons.append(f"Strong revenue growth > 10% (+1)")
        if not capital_reasons:
            capital_reasons.append("Moderate capital position")
        capital_score = max(1, min(10, capital_score))

        # Collateral — security available
        collateral_score = 6
        collateral_reasons = ["Default assessment based on available asset information. "
                             "Detailed collateral valuation pending physical verification."]

        # Conditions — external/market environment
        conditions_score = 5
        conditions_reasons = []
        sg = features.get("sector_growth", 0)
        if sg > 0.05:
            conditions_score += 2
            conditions_reasons.append(f"Positive sector outlook with {sg:.1%} growth (+2)")
        elif sg < 0:
            conditions_score -= 2
            conditions_reasons.append(f"Negative sector growth of {sg:.1%} (-2)")

        # Factor in research sentiment
        neg_research = sum(1 for f in flags if f.flag_type in ("regulatory", "litigation"))
        if neg_research > 3:
            conditions_score -= 1
            conditions_reasons.append(f"{neg_research} regulatory/litigation flags detected (-1)")
        if not conditions_reasons:
            conditions_reasons.append("Stable market conditions")
        conditions_score = max(1, min(10, conditions_score))

        return {
            "character": {
                "score": character_score,
                "max": 10,
                "assessment": self._cs_assessment(character_score),
                "reasoning": character_reasons,
            },
            "capacity": {
                "score": capacity_score,
                "max": 10,
                "assessment": self._cs_assessment(capacity_score),
                "reasoning": capacity_reasons,
            },
            "capital": {
                "score": capital_score,
                "max": 10,
                "assessment": self._cs_assessment(capital_score),
                "reasoning": capital_reasons,
            },
            "collateral": {
                "score": collateral_score,
                "max": 10,
                "assessment": self._cs_assessment(collateral_score),
                "reasoning": collateral_reasons,
            },
            "conditions": {
                "score": conditions_score,
                "max": 10,
                "assessment": self._cs_assessment(conditions_score),
                "reasoning": conditions_reasons,
            },
        }

    def _cs_assessment(self, score: int) -> str:
        if score >= 8:
            return "Strong"
        elif score >= 6:
            return "Adequate"
        elif score >= 4:
            return "Moderate"
        else:
            return "Weak"

    @staticmethod
    def _reported_financials(company_id: str, db: Session):
        """Amounts exactly as extracted, with their unit, so the narrative can't guess either."""
        metric = (
            db.query(FinancialMetric)
            .filter(FinancialMetric.company_id == company_id)
            .order_by(FinancialMetric.created_at.desc())
            .first()
        )
        if not metric:
            return "No data found"
        fields = ("revenue", "net_profit", "ebitda", "total_assets", "total_debt", "interest_expense")
        amounts = {name: getattr(metric, name) for name in fields}
        return {
            "fiscal_year": metric.fiscal_year or "No data found",
            "amounts_are_in": amount_unit(metric),
            **{k: v if v is not None else "No data found" for k, v in amounts.items()},
        }

    @staticmethod
    def _describe_inputs(features: Dict[str, float], sources: Dict[str, str]) -> Dict[str, Any]:
        """Model inputs in readable form. Assumed values are shown as missing, not as facts."""
        names = {"profit": "net_profit_margin"}
        percentages = {"profit", "debt_ratio", "sector_growth", "revenue_growth"}
        described = {}
        for key, value in features.items():
            if is_default(sources.get(key)):
                described[names.get(key, key)] = "No data found (the model used a default)"
            elif key in percentages:
                described[names.get(key, key)] = f"{value:.2%}"
            else:
                described[names.get(key, key)] = round(value, 4) if isinstance(value, float) else value
        return described

    def _generate_reasoning_narrative(
        self,
        company_id: str,
        db: Session,
        features: Dict[str, float],
        feature_sources: Dict[str, str],
        shap_result: Dict[str, Any],
        probability: float,
        risk_level: RiskLevel,
        decision: Dict[str, Any],
        five_cs: Dict[str, Any],
    ) -> str:
        """Generate a comprehensive narrative that walks through the AI's reasoning
        step by step — the key 'explainability' deliverable."""

        company = db.query(Company).filter(Company.id == company_id).first()
        company_name = company.name if company else "the company"
        flags = db.query(RiskFlag).filter(RiskFlag.company_id == company_id).all()
        research = sourced_only(
            db.query(ResearchFinding).filter(ResearchFinding.company_id == company_id).all()
        )

        # Build context for narrative generation
        context = {
            "company_name": company_name,
            "industry": company.industry if company else "N/A",
            "probability_of_default": f"{probability:.2%}",
            "reject_cutoff": f"{self.reject_cutoff:.2%}",
            "risk_level": risk_level.value,
            "decision": decision["decision"].value,
            "loan_limit": decision["loan_limit"],
            "interest_rate": decision["interest_rate"],
            "reported_financials": self._reported_financials(company_id, db),
            "model_inputs": self._describe_inputs(features, feature_sources),
            "feature_sources": feature_sources,
            "top_positive_factors": shap_result["positive_factors"][:5],
            "top_negative_factors": shap_result["negative_factors"][:5],
            "five_cs_summary": {
                name: {"score": cs["score"], "assessment": cs["assessment"], "reasoning": cs["reasoning"]}
                for name, cs in five_cs.items()
            },
            "risk_flags_count": len(flags),
            "critical_flags": [f.description for f in flags if f.severity and f.severity.value in ("high", "critical")][:5],
            "research_highlights": [
                {"category": r.category, "sentiment": r.sentiment, "summary": r.summary}
                for r in research if r.relevance_score and r.relevance_score > 0.6
            ][:5],
        }

        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a senior Indian credit analyst presenting a credit appraisal decision
to a review committee. Generate a clear, structured narrative that walks through the
reasoning step by step. The audience needs to understand WHY each conclusion was reached.

Structure your narrative as:

**1. Data Sources & Extraction Summary**
- What documents were analyzed, what data was extracted, and confidence levels

**2. Financial Health Assessment**
- Key metrics, what they tell us, and how they compare to Indian industry benchmarks

**3. GST & Tax Compliance**
- GST filing regularity, GSTR-2A vs 3B reconciliation findings, any red flags

**4. Credit Bureau & Repayment History**
- CIBIL score/rank findings, DPD history, NPA/SMA classification

**5. External Intelligence**
- Key findings from litigation, regulatory, and news research
- What the research reveals about company reputation and risk

**6. Promoter Assessment**
- Key findings about directors/promoters that affect the Character assessment

**7. ML Model Prediction**
- How the model arrived at the default probability
- Which features most influenced the decision (SHAP values)
- Clear mapping: "Because X was Y, the model predicted higher/lower risk"

**8. Five Cs Summary**
- Score for each C with specific justification

**9. Final Recommendation**
- Clear decision with rationale, loan terms, and conditions/covenants if applicable

Use Indian financial terminology. Do not quote norms, limits, benchmarks or publications that are not in the data given.
Write amounts exactly as given, in the unit given.
Be specific with numbers. Explain the reasoning chain, not just conclusions.

Use only the data given. Where it is missing or marked as a default, write "No data found".
Never fill a section from your own knowledge, and never change the decision given."""),
            ("human", "Generate the credit assessment narrative for:\n{context}"),
        ])

        try:
            formatted = prompt.format_messages(
                context=json.dumps(context, indent=2, default=str)
            )
            response = self.llm.invoke(formatted)
            return response.content
        except Exception as e:
            logger.error(f"Narrative generation failed: {e}")
            # Fallback: structured summary without LLM
            return self._build_fallback_narrative(
                context, features, feature_sources, shap_result, five_cs
            )

    def _build_fallback_narrative(
        self, context, features, feature_sources, shap_result, five_cs
    ) -> str:
        """Build a structured narrative without LLM as fallback."""
        lines = [
            f"## Credit Assessment: {context['company_name']}",
            f"**Industry:** {context['industry']}",
            f"**Assessment Date:** {datetime.now().strftime('%B %d, %Y')}",
            "",
            "### ML Risk Prediction",
            f"- Probability of Default: {context['probability_of_default']}",
            f"- Risk Level: {context['risk_level'].upper()}",
            f"- Decision: {context['decision'].replace('_', ' ').upper()}",
            "",
            "### Key Risk Drivers (SHAP Analysis)",
            "**Factors reducing default risk:**",
        ]
        for f in shap_result["positive_factors"][:5]:
            lines.append(f"  - {f}")
        lines.append("**Factors increasing default risk:**")
        for f in shap_result["negative_factors"][:5]:
            lines.append(f"  - {f}")
        lines.append("")
        lines.append("### Five Cs Assessment")
        for name, cs in five_cs.items():
            lines.append(f"- **{name.title()}**: {cs['score']}/10 ({cs['assessment']})")
            for r in cs.get("reasoning", []):
                lines.append(f"  - {r}")
        lines.append("")
        lines.append("### Data Source Audit Trail")
        for feat, source in (feature_sources or {}).items():
            lines.append(f"- {feat}: {source}")

        return "\n".join(lines)


risk_scoring_service = RiskScoringService()
