"""
Finds the financial statements inside a long report.
Annual reports run to hundreds of pages and the statements are often after page 90, so
sending only the start of the text to the LLM would miss them.
"""

import re
from typing import Dict, List

# Shorter documents are sent whole
WHOLE_DOCUMENT_CHARS = 15_000
# Room for four statement pages, within Groq's free limit of 8,000 tokens a minute
STATEMENT_CHARS = 8_500
# Statements of one set sit next to each other
NEARBY_PAGES = 9

# Statement lines that never hold a figure we read. Dropped only when space is short.
_RARELY_NEEDED = re.compile(
    r"remeasurement|fair val|comprehensive|per (?:equity )?share|\(in ₹\)|accounting polic|accompanying notes|deferred|"
    r"intangible|goodwill|right-of-use|capital work|associates|dividend|bad debts|doubtful|disposal|lease|"
    r"exchange (?:rate|diff|loss|gain)|share based|reversal|impairment|modif|on hand|accounts|deposits", re.IGNORECASE)

_AMOUNT = re.compile(r"\d[\d,]*,\d{2,3}(?:\.\d+)?|\d+\.\d{2}\b")
_PAGE = re.compile(r"^--- Page (\d+) ---$", re.MULTILINE)
# What every page of that kind contains
_MARKERS = {
    "profit_and_loss": (r"revenue from|total income|total revenue", r"finance costs?", r"total expenses",
                        r"profit\W*(?:\(?loss\)?)?\s*(?:before|after|for the)"),
    "assets": (r"inventor|trade receivables", r"cash and cash equivalents", r"non[- ]?current assets|current assets|equipment",
               r"total assets|\btotal\b"),
    "liabilities": (r"equity and liabilities|liabilities", r"trade payables", r"other equity|reserves", r"current liabilities"),
    "cash_flow": (r"operating activities", r"investing activities|working capital", r"depreciation", r"finance costs?|interest"),
}
_HEADINGS = {
    "profit_and_loss": r"statement of profit and loss|profit (?:and|&) loss (?:statement|account)",
    "assets": r"balance sheet", "liabilities": r"balance sheet", "cash_flow": r"cash flow",
}
_NOT_A_STATEMENT = re.compile(r"(?:five|ten|5|10)[- ]year|highlights|at a glance|changes in equity|key ratios", re.IGNORECASE)


def split_pages(text: str) -> Dict[int, str]:
    """Page number -> text, from the page marks the PDF reader adds."""
    text = text.split("--- Extracted Tables ---")[0]
    parts = _PAGE.split(text)
    return {int(number): body for number, body in zip(parts[1::2], parts[2::2])}


def _score(page: str, kind: str) -> float:
    """How much a page looks like this statement; 0 means it is not one."""
    lower = page.lower()
    amounts = len(_AMOUNT.findall(page))
    if amounts < 12 or not all(re.search(marker, lower) for marker in _MARKERS[kind]):
        return 0
    top = lower[:600]
    score = 1 + min(amounts / 40, 1)
    score += 1.5 if re.search(_HEADINGS[kind], top) else 0
    score += 1.5 if "consolidated" in lower else 0
    score -= 2 if _NOT_A_STATEMENT.search(top) else 0
    return max(score, 0)


def find_statement_pages(pages: Dict[int, str]) -> List[int]:
    """Pages holding one set of statements. Consolidated is preferred over standalone."""
    scores = {kind: {n: s for n, page in pages.items() if (s := _score(page, kind))} for kind in _MARKERS}
    if not scores["profit_and_loss"]:
        return sorted({max(found, key=found.get) for found in scores.values() if found})

    def support(number):
        """A real statement has the balance sheet and cash flow beside it."""
        near = sum(
            max((s for n, s in scores[kind].items() if abs(n - number) <= NEARBY_PAGES), default=0)
            for kind in ("assets", "liabilities", "cash_flow"))
        return scores["profit_and_loss"][number] + near

    anchor = max(scores["profit_and_loss"], key=support)
    chosen = {anchor}
    for kind in ("assets", "liabilities", "cash_flow"):
        near = {n: s for n, s in scores[kind].items() if abs(n - anchor) <= NEARBY_PAGES}
        if near:
            chosen.add(max(near, key=near.get))
    return sorted(chosen)


def _compact(page: str) -> str:
    """Drop lines that hold no figures and no headings, such as signatures."""
    keep = re.compile(r"liabilit|equity|asset|total|balance sheet|profit|cash|lakh|crore|million|₹|consolidated|year ended|as at", re.I)
    drop = re.compile(r"\bDIN\b|membership no|firm.{0,20}reg|\bCIN\b|\bUDIN\b|\bPAN\b", re.I)
    lines = [line.strip() for line in page.splitlines()]
    return "\n".join(line for line in lines if line and not drop.search(line) and (re.search(r"\d", line) or keep.search(line)))


def select_text(text: str) -> Dict:
    """The part of a document to read figures from, and the pages it came from (None = all)."""
    if len(text) <= WHOLE_DOCUMENT_CHARS:
        return {"text": text, "pages": None}
    pages = split_pages(text)
    chosen = find_statement_pages(pages)
    if not chosen:
        return {"text": text[:WHOLE_DOCUMENT_CHARS], "pages": []}
    share = STATEMENT_CHARS // len(chosen)
    compacted = {n: _compact(pages[n]) for n in chosen}
    if sum(map(len, compacted.values())) > STATEMENT_CHARS:
        # Not on balance sheets: some print two columns side by side, so one line holds two items
        compacted = {n: body if re.search(r"total assets|equity and liabilities", body, re.IGNORECASE) else "\n".join(line for line in body.splitlines()
                                  if not _RARELY_NEEDED.search(line) or re.search(r"total|borrowings", line, re.IGNORECASE))
                     for n, body in compacted.items()}
    # Space a short page leaves unused goes to the longer ones
    spare = sum(max(share - len(body), 0) for body in compacted.values())
    longer = sum(len(body) > share for body in compacted.values()) or 1
    limit = share + spare // longer
    return {
        "text": "\n\n".join(f"--- Page {n} ---\n{body[:limit]}" for n, body in compacted.items()),
        "pages": chosen,
    }
