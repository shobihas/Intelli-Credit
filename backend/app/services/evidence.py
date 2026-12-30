"""
Evidence rules shared by the services.
A research finding counts as evidence only if it links to the web page it came from.
Rows saved by older versions could be written from the LLM's own knowledge; they have
no such link, so these helpers also keep them out of scores and reports.
"""

from typing import Iterable, List, Optional


def is_web_source(url: Optional[str]) -> bool:
    return bool(url) and url.lower().startswith(("http://", "https://"))


def sourced_only(findings: Iterable) -> List:
    """Keep only findings that link to a web page."""
    return [f for f in findings if is_web_source(f.source_url)]


def is_default(source: Optional[str]) -> bool:
    """True if a feature's source note says its value was assumed, not read from a document."""
    text = (source or "").lower()
    return any(word in text for word in ("default", "assumed", "no data found"))


def amount_unit(metric) -> str:
    """The unit the saved amounts are in. New extractions are always saved in ₹ lakhs."""
    raw = metric.raw_extraction if isinstance(metric.raw_extraction, dict) else {}
    unit = raw.get("_amount_unit")
    return f"₹ {unit}" if unit in ("lakhs", "crores") else "₹ (unit not stated in the document)"
