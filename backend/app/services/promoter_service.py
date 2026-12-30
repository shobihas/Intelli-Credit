"""
Promoter Risk Analysis Service
Searches for promoter background and identifies risk factors.
"""

import json
import re
import logging
from typing import List, Dict, Any

from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.models import PromoterAnalysis, RiskLevel, FinancialMetric
from app.services.research_service import research_intelligence_service

logger = logging.getLogger(__name__)
settings = get_settings()


class PromoterRiskService:
    """Analyzes promoter/director risk profiles."""

    def __init__(self):
        self._llm = None

    @property
    def llm(self):
        if self._llm is None:
            self._llm = ChatGroq(
                model="llama-3.1-8b-instant",
                temperature=0,
                api_key=settings.groq_api_key,
            )
        return self._llm

    def analyze_promoters(
        self,
        company_id: str,
        company_name: str,
        promoter_names: List[str],
        db: Session,
    ) -> List[Dict[str, Any]]:
        """Run promoter risk analysis for all identified promoters."""
        # If no promoter names provided, try to get from extracted financials
        if not promoter_names:
            promoter_names = self._get_promoter_names_from_db(company_id, db)

        # Names come only from the user or the uploaded documents. The LLM is never
        # asked to guess them: a wrong name would run checks on an unrelated person.
        if not promoter_names:
            logger.warning(f"No promoter names found for company {company_id}")
            return []

        results = []
        for name in promoter_names:
            try:
                analysis = self._analyze_single_promoter(name, company_name)
                promoter_record = PromoterAnalysis(
                    company_id=company_id,
                    promoter_name=name,
                    designation=analysis.get("designation"),
                    background_summary=analysis.get("background_summary"),
                    bankruptcy_flag=analysis.get("bankruptcy_flag", False),
                    fraud_flag=analysis.get("fraud_flag", False),
                    regulatory_violation_flag=analysis.get("regulatory_violation_flag", False),
                    associated_companies=analysis.get("associated_companies"),
                    risk_summary=analysis.get("risk_summary"),
                    risk_level=analysis.get("risk_level"),
                    sources=analysis.get("sources"),
                )
                db.add(promoter_record)
                results.append(analysis)
            except Exception as e:
                logger.error(f"Promoter analysis failed for {name}: {e}")

        db.commit()
        return results

    def _get_promoter_names_from_db(self, company_id: str, db: Session) -> List[str]:
        """Retrieve promoter names from previously extracted financial data."""
        metrics = (
            db.query(FinancialMetric)
            .filter(FinancialMetric.company_id == company_id)
            .all()
        )
        names = set()
        for m in metrics:
            if m.director_names:
                for name in m.director_names:
                    names.add(name)
        return list(names)

    def _analyze_single_promoter(
        self, promoter_name: str, company_name: str
    ) -> Dict[str, Any]:
        """Analyze a single promoter's background and risk profile."""
        # Search web for promoter information
        search_results = research_intelligence_service._search_web(
            f'"{promoter_name}" director company fraud bankruptcy litigation'
        )

        # Collect snippets from search results
        web_context = ""
        sources = []
        for result in search_results[:5]:
            web_context += f"\nTitle: {result.get('title', '')}\n"
            web_context += f"Snippet: {result.get('snippet', '')}\n"
            sources.append(result.get("link", ""))

            # Try to scrape for more context
            content = research_intelligence_service._scrape_page(result.get("link", ""))
            if content:
                web_context += f"Content: {content[:2000]}\n"

        if not web_context.strip():
            return self._no_data_result(
                "No data found: web search returned nothing for this person.", sources
            )

        # Use GPT to analyze
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a corporate due diligence analyst. Analyze the background of a company promoter/director
for credit risk assessment. Based on the web research provided, generate a risk assessment.

Respond in JSON format:
{{
    "designation": "likely designation or role",
    "background_summary": "2-3 paragraph background summary",
    "bankruptcy_flag": true/false,
    "fraud_flag": true/false,
    "regulatory_violation_flag": true/false,
    "associated_companies": ["list of associated companies"],
    "risk_summary": "1-2 sentence risk summary",
    "risk_level": "low" or "medium" or "high" or "critical" or "unknown"
}}

Use only the web research provided, never your own knowledge. Only flag risks that are supported
by that evidence and clearly refer to this person. Use null for anything the evidence does not state.
If the evidence is about this person and contains nothing negative, indicate low risk.
If none of the evidence is about this person, set "risk_level" to "unknown"."""),
            ("human", """Promoter Name: {promoter_name}
Company: {company_name}

Web Research Results:
{web_context}"""),
        ])

        try:
            formatted = prompt.format_messages(
                promoter_name=promoter_name,
                company_name=company_name,
                web_context=web_context[:8000],
            )
            response = self.llm.invoke(formatted)
            raw = response.content.strip()
            # Strip markdown code fences
            json_match = re.search(r'```(?:json)?\s*([\s\S]*?)```', raw)
            if json_match:
                raw = json_match.group(1).strip()
            analysis = json.loads(raw)
            analysis["sources"] = sources

            # Map risk_level string to enum
            risk_map = {
                "low": RiskLevel.LOW,
                "medium": RiskLevel.MEDIUM,
                "high": RiskLevel.HIGH,
                "critical": RiskLevel.CRITICAL,
            }
            # None means "not assessed". It must not be read as low risk.
            analysis["risk_level"] = risk_map.get(
                str(analysis.get("risk_level") or "").lower()
            )
            for flag in ("bankruptcy_flag", "fraud_flag", "regulatory_violation_flag"):
                analysis[flag] = analysis.get(flag) is True
            if analysis["risk_level"] is None:
                return self._no_data_result(
                    "No data found: search results were not about this person.", sources
                )
            return analysis
        except Exception as e:
            logger.error(f"GPT analysis failed for promoter {promoter_name}: {e}")
            return self._no_data_result("Analysis could not be completed.", sources)

    @staticmethod
    def _no_data_result(reason: str, sources: List[str]) -> Dict[str, Any]:
        """Result for a promoter who could not be assessed. No risk level is assigned."""
        return {
            "designation": None,
            "background_summary": reason,
            "bankruptcy_flag": False,
            "fraud_flag": False,
            "regulatory_violation_flag": False,
            "associated_companies": [],
            "risk_summary": "Not assessed: insufficient data. This is not a clean record.",
            "risk_level": None,
            "sources": sources,
        }


promoter_risk_service = PromoterRiskService()
