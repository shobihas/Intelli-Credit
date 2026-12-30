import pytest

from app.services.extraction_service import financial_extraction_service as service


@pytest.mark.parametrize("text, field, expected", [
    ("Revenue from operations   21   6,310.40   5,870.00", "revenue", 6310.4),
    ("Net profit / (loss)   (62.35)", "net_profit", -62.35),
    ("Total Assets - 31,400.00", "total_assets", 31400),
    ("Net profit margin was 6.2%", "net_profit", None),
    ("The borrower had no revenue disputes in 2023.", "revenue", None),
    ("NPA history: Nil", "npa_classification", None),
])
def test_fallback_reads_values_without_inventing(text, field, expected):
    assert service._fallback_extraction(text).get(field) == expected


def test_fallback_computes_ratios():
    data = service._fallback_extraction("Total debt: 1,310.00\nTotal assets: 3,905.00")
    assert data["debt_ratio"] == pytest.approx(0.3355, abs=0.0001)
