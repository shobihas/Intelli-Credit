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
