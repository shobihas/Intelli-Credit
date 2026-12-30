"""
Multi-Agent News Intelligence Service
Uses LangChain multi-chain approach for autonomous research and news gathering.
Specialized LLM chains work together to find company news, sector analysis, and regulatory updates.
"""

import logging
import json
from typing import List, Dict, Any

from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.models import ResearchFinding
from app.services.evidence import is_web_source
from app.services.research_service import research_intelligence_service

logger = logging.getLogger(__name__)
settings = get_settings()

# Web searches that supply the evidence for each specialist
SEARCH_QUERIES = {
    "news": ['"{company}" news results India', '"{company}" fraud OR contract OR expansion India'],
    "regulatory": ['"{company}" SEBI OR RBI OR NCLT OR DRT order India', '"{company}" GST OR MCA penalty India'],
    "industry": ["{industry} sector outlook India credit risk"],
}

# ── Agent Prompt Templates ──
## Each prompt instructs the LLM to return ONLY a valid JSON array/object with specific fields for structured parsing.

NEWS_ANALYST_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You are a seasoned Indian business journalist with deep knowledge of "
     "corporate India. You specialize in tracking company developments, "
     "management changes, financial results, and market sentiment for mid-sized "
     "Indian corporates. You always reference news from Economic Times, Moneycontrol, "
     "LiveMint, Business Standard, and other Indian financial media."),
    ("human",
     "Research and compile the latest news about {company_name} from Indian business media. "
     "Look for: financial results, management changes, major contracts, expansions, "
     "controversies, fraud allegations, and market sentiment.\n\n"
     "Use only the numbered web sources below. Do not add facts from your own knowledge. "
     "Each finding must give the number of the source it came from in \"source\". "
     "If the sources contain nothing relevant, return [].\n\n"
     "WEB SOURCES:\n{sources}\n\n"
     "Return ONLY a valid JSON array of up to 5 findings:\n"
     '[{{"source": 1, "title": "...", "summary": "2-3 sentences", "sentiment": "positive/negative/neutral", '
     '"relevance": 0.0-1.0, "category": "news"}}]'),
])

REGULATORY_ANALYST_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You are an expert in Indian corporate regulations with deep knowledge of "
     "RBI circulars, SEBI orders, MCA/ROC filings, NCLT/NCLAT proceedings, "
     "DRT cases, GST/DGGI investigations, and NGT orders. You understand the "
     "credit risk implications of each regulatory finding."),
    ("human",
     "Investigate {company_name} for any regulatory actions, legal proceedings, or compliance issues in India. "
     "Check for: SEBI orders, RBI penalties, NCLT proceedings, DRT cases, GST demands, "
     "MCA defaults, wilful defaulter status, SARFAESI actions, and environmental violations.\n\n"
     "Use only the numbered web sources below. Do not add facts from your own knowledge. "
     "Each finding must give the number of the source it came from in \"source\". "
     "If the sources contain nothing relevant, return [].\n\n"
     "WEB SOURCES:\n{sources}\n\n"
     "Return ONLY a valid JSON array of up to 5 findings:\n"
     '[{{"source": 1, "title": "...", "summary": "2-3 sentences", "sentiment": "positive/negative/neutral", '
     '"relevance": 0.0-1.0, "category": "regulatory"}}]'),
])

SECTOR_ANALYST_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You are a sector research analyst at a top Indian bank. You track industry "
     "trends, government policies, commodity prices, and macroeconomic factors "
     "that affect corporate creditworthiness in India. You reference CRISIL, "
     "ICRA, and RBI reports."),
    ("human",
     "Analyze the {industry} sector in India and its implications for {company_name}'s creditworthiness. "
     "Cover: sector growth outlook, regulatory changes, competition, commodity price impact, "
     "government policy support/headwinds, and key risk factors.\n\n"
     "Use only the numbered web sources below. Do not add facts from your own knowledge. "
     "Each finding must give the number of the source it came from in \"source\". "
     "If the sources contain nothing relevant, return [].\n\n"
     "WEB SOURCES:\n{sources}\n\n"
     "Return ONLY a valid JSON array of up to 3 findings:\n"
     '[{{"source": 1, "title": "...", "summary": "2-3 sentences", "sentiment": "positive/negative/neutral", '
     '"relevance": 0.0-1.0, "category": "industry"}}]'),
])

SYNTHESIS_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You are a senior credit analyst at an Indian bank. You take news, regulatory, "
     "and sector research and distill it into actionable credit risk insights. "
     "You classify findings by severity and relate them to the Five Cs of credit. "
     "You are familiar with RBI IRAC norms and NPA classification. "
     "Use only the findings given. Where a section says 'No data found', say so."),
    ("human",
     "Review all research gathered about {company_name} and create a synthesized credit risk summary.\n\n"
     "NEWS FINDINGS:\n{news_findings}\n\n"
     "REGULATORY FINDINGS:\n{regulatory_findings}\n\n"
     "SECTOR FINDINGS:\n{sector_findings}\n\n"
     "Return ONLY valid JSON:\n"
     '{{"overall_sentiment": "positive/negative/neutral", '
     '"risk_level": "low/medium/high/critical", '
     '"top_concerns": ["..."], "top_positives": ["..."], '
     '"five_cs_mapping": {{"character": "...", "capacity": "...", "capital": "...", '
     '"collateral": "...", "conditions": "..."}}}}'),
])


def _parse_json_array(text: str) -> List[Dict[str, Any]]:
    """Extract and parse a JSON array from LLM output."""
    text = text.strip()
    start = text.find('[')
    end = text.rfind(']') + 1
    if start >= 0 and end > start:
        try:
            parsed = json.loads(text[start:end])
            if isinstance(parsed, list):
                return parsed
        except json.JSONDecodeError:
            pass
    # Try as single object
    start = text.find('{')
    end = text.rfind('}') + 1
    if start >= 0 and end > start:
        try:
            parsed = json.loads(text[start:end])
            if isinstance(parsed, dict):
                return [parsed]
        except json.JSONDecodeError:
            pass
    return []


def _parse_json_object(text: str) -> Dict[str, Any]:
    """Extract and parse a JSON object from LLM output."""
    text = text.strip()
    start = text.find('{')
    end = text.rfind('}') + 1
    if start >= 0 and end > start:
        try:
            return json.loads(text[start:end])
        except json.JSONDecodeError:
            pass
    return {}


class CrewAIResearchService:
    """Orchestrates multi-chain LLM research for company intelligence."""

    def __init__(self):
        self._llm = None

    def _get_llm(self):
        if self._llm is None:
            self._llm = ChatGroq(
                model="llama-3.1-8b-instant",
                temperature=0.1,
                api_key=settings.groq_api_key,
            )
        return self._llm

    def _run_chain(self, prompt_template, variables: dict) -> str:
        """Run a single LangChain prompt and return raw text."""
        chain = prompt_template | self._get_llm() | StrOutputParser()
        return chain.invoke(variables)

    def _collect_sources(self, category: str, company_name: str, industry: str) -> List[Dict[str, str]]:
        """Search the web for one specialist. Returns unique results that have a URL."""
        sources, seen = [], set()
        for template in SEARCH_QUERIES[category]:
            query = template.replace("{company}", company_name).replace("{industry}", industry)
            for result in research_intelligence_service._search_web(query):
                url = result.get("link", "")
                if not is_web_source(url) or url in seen or not result.get("snippet"):
                    continue
                seen.add(url)
                sources.append({
                    "url": url, "title": result.get("title", ""), "snippet": result["snippet"],
                })
        return sources[:8]

    def _run_specialist(
        self, prompt_template, category: str, sources: List[Dict[str, str]], variables: dict
    ) -> List[Dict[str, Any]]:
        """Run one specialist over its sources. Findings that don't cite one are dropped."""
        if not sources:
            return []
        listing = "\n".join(
            f"[{i}] {s['title']}: {s['snippet']}" for i, s in enumerate(sources, 1)
        )
        raw = self._run_chain(prompt_template, {**variables, "sources": listing})
        findings = []
        for item in _parse_json_array(raw):
            try:
                number = int(item.get("source"))
            except (TypeError, ValueError):
                number = 0
            if not 1 <= number <= len(sources):
                logger.warning(f"Dropped {category} finding without a valid source: {item.get('title')}")
                continue
            source = sources[number - 1]
            findings.append({
                "category": category,
                "title": item.get("title", ""),
                "summary": item.get("summary", ""),
                "source_url": source["url"],
                "sentiment": item.get("sentiment", "neutral"),
                "relevance_score": float(item.get("relevance", 0.5)),
                "raw_content": source["snippet"],
            })
        return findings

    def run_crew_research(
        self,
        company_name: str,
        industry: str,
        company_id: str,
        db: Session,
    ) -> Dict[str, Any]:
        """Run multi-chain research pipeline.
        Returns dict with 'findings' list and 'synthesis' dict."""

        result = {"findings": [], "synthesis": None}
        industry = industry or "general"

        try:
            logger.info(f"Starting multi-agent research for {company_name}")

            variables = {"company_name": company_name, "industry": industry}
            by_category = {}
            for category, template in (
                ("news", NEWS_ANALYST_PROMPT),
                ("regulatory", REGULATORY_ANALYST_PROMPT),
                ("industry", SECTOR_ANALYST_PROMPT),
            ):
                sources = self._collect_sources(category, company_name, industry)
                by_category[category] = self._run_specialist(template, category, sources, variables)

            for findings in by_category.values():
                for finding in findings:
                    record = {"company_id": company_id, **finding}
                    result["findings"].append(record)
                    db.add(ResearchFinding(**record))

            # ── Run synthesis chain, only over sourced findings ──
            if result["findings"]:
                def as_text(category):
                    items = by_category[category]
                    if not items:
                        return "No data found"
                    keys = ("title", "summary", "sentiment", "source_url")
                    return json.dumps([{k: f[k] for k in keys} for f in items], indent=2)

                synthesis_raw = self._run_chain(
                    SYNTHESIS_PROMPT,
                    {
                        "company_name": company_name,
                        "news_findings": as_text("news"),
                        "regulatory_findings": as_text("regulatory"),
                        "sector_findings": as_text("industry"),
                    },
                )
                result["synthesis"] = _parse_json_object(synthesis_raw) or {"summary": synthesis_raw[:500]}
            else:
                result["synthesis"] = {"status": "no_data", "summary": "No data found."}

            db.commit()
            logger.info(
                f"Multi-agent research complete for {company_name}: "
                f"{len(result['findings'])} findings"
            )

        except Exception as e:
            logger.error(f"Multi-agent research failed for {company_name}: {e}")
            db.rollback()
            # Rolled back, so don't report findings that were never saved
            result = {"findings": [], "synthesis": {"status": "error", "summary": "Research failed."}}

        return result


crew_research_service = CrewAIResearchService()
