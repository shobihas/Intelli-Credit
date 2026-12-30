import numpy as np
import pytest

from app.ml.train_model import choose_reject_cutoff, evaluate_at
from app.models.models import (
    FinancialMetric, LoanDecision, PromoterAnalysis, ResearchFinding, RiskLevel, RiskScore,
)
from app.services import agent_orchestrator as agents
from app.services.risk_scoring_service import (
    UNKNOWN_PROMOTER_RISK, RiskScoringService, risk_scoring_service,
)


# ── Reject cutoff ──

def test_cutoff_separates_defaulters_when_they_are_separable():
    truth = np.array([0] * 90 + [1] * 10)
    probabilities = np.array([0.05] * 90 + [0.30] * 10)
    result = evaluate_at(truth, probabilities, choose_reject_cutoff(truth, probabilities))
    assert result["recall"] == 1.0 and result["good_loans_rejected"] == 0


def test_metrics_show_missed_defaulters_that_accuracy_hides():
    result = evaluate_at([0] * 92 + [1] * 8, [0.1] * 100, 0.5)
    assert result["accuracy"] == 0.92 and result["recall"] == 0.0
    assert result["defaulters_missed"] == 8


def test_risk_level_becomes_critical_exactly_at_the_cutoff(db, company):
    service = RiskScoringService()
    service.reject_cutoff = 0.10
    assert service._determine_risk_level(0.0999) == RiskLevel.HIGH
    assert service._determine_risk_level(0.10) == RiskLevel.CRITICAL
    decision = service._generate_decision(0.10, RiskLevel.CRITICAL, {}, company.id, db)
    assert decision["decision"] == LoanDecision.REJECT


# ── Unsourced data must not move the score ──

def add_finding(db, company, url):
    db.add(ResearchFinding(
        company_id=company.id, category="litigation", sentiment="negative", source_url=url,
    ))
    db.commit()


@pytest.mark.parametrize("url, expected", [
    ("GPT Knowledge Base", 0), ("", 0), (None, 0), ("https://example.com/case", 1),
])
def test_only_sourced_litigation_counts(db, company, url, expected):
    add_finding(db, company, url)
    features, _ = risk_scoring_service._build_feature_vector(company.id, db)
    assert features["litigation_flag"] == expected


def test_unassessed_promoter_is_neutral_not_clean(db, company):
    db.add(PromoterAnalysis(company_id=company.id, promoter_name="A Person", risk_level=None))
    db.commit()
    # An explicit None must survive the column default, or it would be saved as low risk
    features, sources = risk_scoring_service._build_feature_vector(company.id, db)
    assert features["promoter_risk_score"] == UNKNOWN_PROMOTER_RISK
    assert "No data found" in sources["promoter_risk_score"]
    five_cs = risk_scoring_service._evaluate_five_cs(features, company.id, db)
    assert five_cs["character"]["score"] == 5


def test_missing_debt_ratio_is_not_read_as_debt_free(db, company):
    db.add(FinancialMetric(company_id=company.id, revenue=100, debt_ratio=None))
    db.commit()
    features, sources = risk_scoring_service._build_feature_vector(company.id, db)
    assert features["debt_ratio"] == 0.5 and "No data found" in sources["debt_ratio"]


def test_narrative_gets_real_units_and_no_assumed_values(db, company, fake_llm, monkeypatch):
    db.add(FinancialMetric(
        company_id=company.id, revenue=4520.75, net_profit=268.4, profit_margin=0.0594,
        raw_extraction={"_amount_unit": "lakhs"},
    ))
    db.commit()
    llm = fake_llm("narrative")
    monkeypatch.setattr(risk_scoring_service, "_llm", llm.runnable())
    result = risk_scoring_service.calculate_risk_score(company.id, db)

    context = llm.prompts[0]
    assert "lakhs" in context and '"net_profit": 268.4' in context
    assert '"net_profit_margin": "5.94%"' in context
    assert '"current_ratio": "No data found' in context
    factors = result["shap_explanation"]["positive_factors"] + result["shap_explanation"]["negative_factors"]
    assert all("default: no data found" in f for f in factors if f.startswith("Current Ratio"))


# ── One verdict ──

def add_score(db, company, decision=LoanDecision.REJECT, level=RiskLevel.CRITICAL):
    db.add(RiskScore(
        company_id=company.id, probability_of_default=0.31, risk_level=level, decision=decision,
        negative_factors=["Debt Ratio (0.80)"], positive_factors=[],
    ))
    db.commit()


def run_final_agent(db, company, llm, monkeypatch):
    monkeypatch.setattr(agents, "_get_llm", lambda: llm.runnable())
    state = {"company_id": company.id, "company_name": company.name, "industry": "textiles"}
    return agents.risk_verdict_agent(state, db)["risk_summary"]


def test_final_agent_sees_the_ml_score_and_cannot_overrule_it(db, company, fake_llm, monkeypatch):
    add_score(db, company)
    llm = fake_llm('{"credit_verdict": "approve", "risk_rating": "low"}')
    verdict = run_final_agent(db, company, llm, monkeypatch)

    assert "0.31" in llm.prompts[0] and "Debt Ratio (0.80)" in llm.prompts[0]
    assert verdict["credit_verdict"] == "reject" and verdict["risk_rating"] == "critical"
    assert verdict["agent_opinion"] == "approve" and verdict["needs_human_review"] is True


def test_agreement_needs_no_review(db, company, fake_llm, monkeypatch):
    add_score(db, company)
    verdict = run_final_agent(db, company, fake_llm('{"credit_verdict": "Reject"}'), monkeypatch)
    assert verdict["credit_verdict"] == "reject" and verdict["needs_human_review"] is False


def test_unreadable_reply_is_sent_to_a_person(db, company, fake_llm, monkeypatch):
    add_score(db, company, LoanDecision.APPROVE, RiskLevel.LOW)
    verdict = run_final_agent(db, company, fake_llm("not json"), monkeypatch)
    assert verdict["credit_verdict"] == "approve" and verdict["needs_human_review"] is True


def test_no_automatic_decision_without_an_ml_score(db, company, fake_llm, monkeypatch):
    def fail(*args):
        raise ValueError("no model")
    monkeypatch.setattr(risk_scoring_service, "calculate_risk_score", fail)
    verdict = run_final_agent(db, company, fake_llm('{"credit_verdict": "approve"}'), monkeypatch)
    assert verdict["credit_verdict"] == "needs_human_review"


def test_whole_pipeline_scores_a_company_that_has_no_score(db, company, fake_llm, monkeypatch):
    """Real model, SHAP and agent graph. Only the LLM is faked."""
    llm = fake_llm('{"credit_verdict": "approve"}')
    monkeypatch.setattr(agents, "_get_llm", lambda: llm.runnable())
    monkeypatch.setattr(risk_scoring_service, "_llm", llm.runnable())

    result = agents.agent_orchestrator.run_full_pipeline(company.id, db)

    saved = db.query(RiskScore).one()
    assert result["errors"] == []
    assert result["risk_summary"]["credit_verdict"] == saved.decision.value
    assert result["risk_summary"]["ml_score"]["risk_level"] == saved.risk_level.value


def test_failed_pipeline_is_not_reported_as_success(db, company, monkeypatch):
    from fastapi import HTTPException
    from app.api import routes
    from app.schemas.schemas import ResearchRequest

    monkeypatch.setattr(
        routes.agent_orchestrator, "run_full_pipeline", lambda **kwargs: {"errors": ["bad key"]}
    )
    with pytest.raises(HTTPException) as error:
        routes.run_agent_pipeline(ResearchRequest(company_id=company.id), db)
    assert error.value.status_code == 502
