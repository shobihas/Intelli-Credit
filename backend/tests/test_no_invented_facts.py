"""When the web gives nothing, the app must say so and never ask the LLM to fill the gap."""
import json

import pytest

from app.models.models import PromoterAnalysis, ResearchFinding
from app.services import research_service
from app.services.crew_research_service import crew_research_service
from app.services.promoter_service import promoter_risk_service
from app.services.research_service import research_intelligence_service as research

PAGE = {"title": "Order", "link": "https://example.com/order", "snippet": "SEBI fined Testco."}


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    monkeypatch.setattr(research_service.time, "sleep", lambda s: None)
    monkeypatch.setattr(research, "_scrape_page", lambda url: None)


def use_search(monkeypatch, results):
    monkeypatch.setattr(research, "_search_web", lambda query: results)


def test_research_reports_no_data_when_search_is_empty(db, company, fake_llm, monkeypatch):
    use_search(monkeypatch, [])
    llm = fake_llm('[{"title": "Invented case", "summary": "x"}]')
    monkeypatch.setattr(research, "_llm", llm.runnable())

    result = research.run_research(company.name, company.id, db)

    assert result["status"] == "no_data" and result["findings"] == []
    assert result["empty_queries"] == result["total_queries"]
    assert llm.prompts == []
    assert db.query(ResearchFinding).count() == 0


def test_research_keeps_the_url_of_each_finding(db, company, fake_llm, monkeypatch):
    use_search(monkeypatch, [PAGE])
    reply = '{"summary": "Fined by SEBI", "sentiment": "negative", "relevance": 0.8}'
    monkeypatch.setattr(research, "_llm", fake_llm(reply).runnable())

    result = research.run_research(company.name, company.id, db)

    assert result["status"] == "ok"
    assert {f.source_url for f in db.query(ResearchFinding)} == {PAGE["link"]}


def test_news_research_reports_no_data_when_search_is_empty(db, company, fake_llm, monkeypatch):
    use_search(monkeypatch, [])
    llm = fake_llm('[{"source": 1, "title": "Invented news", "summary": "x"}]')
    monkeypatch.setattr(crew_research_service, "_llm", llm.runnable())

    result = crew_research_service.run_crew_research(company.name, "textiles", company.id, db)

    assert result["findings"] == [] and result["synthesis"]["status"] == "no_data"
    assert llm.prompts == []


def test_news_research_drops_findings_that_cite_no_real_source(db, company, fake_llm, monkeypatch):
    use_search(monkeypatch, [PAGE])
    reply = json.dumps([
        {"source": 1, "title": "Real", "summary": "x"},
        {"source": 9, "title": "Bad number", "summary": "x"},
        {"title": "No source", "summary": "x", "source_url": "https://made-up.example"},
    ])
    monkeypatch.setattr(crew_research_service, "_llm", fake_llm(reply).runnable())

    crew_research_service.run_crew_research(company.name, "textiles", company.id, db)

    saved = db.query(ResearchFinding).all()
    assert {f.title for f in saved} == {"Real"}
    assert {f.source_url for f in saved} == {PAGE["link"]}


def test_promoter_names_are_never_guessed(db, company, fake_llm, monkeypatch):
    llm = fake_llm('["Invented Person"]')
    monkeypatch.setattr(promoter_risk_service, "_llm", llm.runnable())

    assert promoter_risk_service.analyze_promoters(company.id, company.name, [], db) == []
    assert llm.prompts == []


@pytest.mark.parametrize("results, calls", [([], 0), ([PAGE], 1)])
def test_promoter_without_evidence_is_not_assessed(db, company, fake_llm, monkeypatch, results, calls):
    use_search(monkeypatch, results)
    llm = fake_llm('{"risk_level": "unknown", "fraud_flag": true, "background_summary": "Invented"}')
    monkeypatch.setattr(promoter_risk_service, "_llm", llm.runnable())

    promoter_risk_service.analyze_promoters(company.id, company.name, ["A Person"], db)

    saved = db.query(PromoterAnalysis).one()
    assert saved.risk_level is None and saved.fraud_flag is False
    assert "No data found" in saved.background_summary
    assert len(llm.prompts) == calls


def test_unchecked_page_is_not_saved_when_the_llm_fails(db, company, fake_llm, monkeypatch):
    use_search(monkeypatch, [PAGE])
    monkeypatch.setattr(research, "_llm", fake_llm("not json").runnable())
    assert research.run_research(company.name, company.id, db)["status"] == "no_data"
