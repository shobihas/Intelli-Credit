"""
Indian documents state amounts in rupees, thousands, lakhs, millions or crores.
Everything after extraction (scores, checks, reports) uses one unit: ₹ lakhs.
"""

import re
from collections import Counter
from typing import Any, Dict, Optional

# How many lakhs one of each unit is worth
LAKHS_PER = {
    "rupees": 1e-5, "thousands": 0.01, "lakhs": 1, "millions": 10, "crores": 100, "billions": 10_000,
}

AMOUNT_FIELDS = (
    "revenue", "net_profit", "gross_profit", "ebitda", "total_assets", "total_liabilities",
    "total_debt", "current_assets", "current_liabilities", "shareholders_equity",
    "cash_flow_operations", "interest_expense", "gst_turnover", "gstr3b_tax_liability",
    "gstr2a_itc_claimed", "gstr3b_itc_claimed", "related_party_transactions",
    "contingent_liabilities",
)

UNIT_WORD = r"(crores?|cr|lakhs?|lacs?|millions?|mn|billions?|bn|thousands?|'?000s?|rupees)\b"
_CURRENCY = r"(?:₹|\brs\b\.?|\binr\b|\brupees\b|\bindian\s+rupees\b)"
# A heading that sets the unit for a whole table: "(₹ in lakhs)", "Amount in Rs. crores"
_HEADING = re.compile(
    rf"(?:{_CURRENCY}\s*,?\s*(?:in\s+)?|\b(?:amounts?|figures|values?)\s*(?:are\s+)?\(?\s*(?:expressed\s+|stated\s+)?in\s+(?:{_CURRENCY}\s*(?:in\s+)?)?)"
    rf"{UNIT_WORD}|(?:^|\s)\(?in\s+(crores|lakhs|lacs|millions?)\)?\s*$", re.IGNORECASE | re.MULTILINE)
_PLAIN_RUPEES = re.compile(
    r"\(?\b(?:amounts?|figures)\s*(?:are\s+)?\(?\s*in\s+(?:₹|rs\b\.?|inr\b|rupees\b)\s*(?=[).,\n]|$)",
    re.IGNORECASE | re.MULTILINE)


def unit_name(word: Optional[str]) -> Optional[str]:
    """'Cr', 'lacs', 'INR million' and so on -> the names used in LAKHS_PER."""
    word = (word or "").lower()
    for pattern, name in (
        (r"\bcr\b|crore", "crores"), (r"lakh|lac\b|lacs\b", "lakhs"), (r"million|\bmn\b", "millions"),
        (r"billion|\bbn\b", "billions"), (r"thousand|000", "thousands"),
        (r"rupee|absolute|₹|\brs\b|\binr\b", "rupees"),
    ):
        if re.search(pattern, word):
            return name
    return None


def detect_unit(text: str) -> Optional[str]:
    """The unit most table headings in the text declare, or None if none does."""
    found = Counter(unit_name(m.group(1) or m.group(2)) for m in _HEADING.finditer(text))
    found["rupees"] += len(_PLAIN_RUPEES.findall(text))
    unit, count = found.most_common(1)[0]
    return unit if count else None


def to_lakhs(amount: Optional[float], unit: Optional[str]) -> Optional[float]:
    """Convert one amount. With no stated unit, a number is read as plain rupees."""
    if amount is None:
        return None
    return round(amount * LAKHS_PER[unit_name(unit) or "rupees"], 6)


def convert_to_lakhs(data: Dict[str, Any], unit: Optional[str]) -> Dict[str, Any]:
    """Convert every amount in an extraction and record what unit the document used."""
    found = [field for field in AMOUNT_FIELDS if data.get(field) is not None]
    for field in found:
        data[field] = to_lakhs(data[field], unit)
    data["_amount_unit"] = "lakhs"
    data["_source_unit"] = unit or ("not stated" if found else None)
    return data
