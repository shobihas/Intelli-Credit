import json

import pytest

from app.models.models import FinancialMetric
from app.services.extraction_service import financial_extraction_service as extraction
from app.services.risk_scoring_service import risk_scoring_service
from app.services.statement_pages import STATEMENT_CHARS, select_text
from app.services.units import detect_unit, to_lakhs

# One company, revenue ₹452 crore, written four ways
SAME_COMPANY = [
    ("(₹ in Crores)", 452, 45.2, 300),
    ("(Rs. in Lakhs)", 45_200, 4_520, 30_000),
    ("(Amount in ₹)", 4_520_000_000, 452_000_000, 3_000_000_000),
    ("(INR in Millions)", 4_520, 452, 3_000),
]


def score(company, db, fake_llm, monkeypatch, heading, revenue, profit, assets):
    reply = json.dumps({"amount_unit": None, "revenue": revenue, "net_profit": profit, "total_assets": assets})
    monkeypatch.setattr(extraction, "_llm", fake_llm(reply).runnable())
    monkeypatch.setattr(risk_scoring_service, "_llm", fake_llm("narrative").runnable())
    data = extraction.extract_financial_data(f"Balance Sheet {heading}\nRevenue {revenue}")
    db.query(FinancialMetric).delete()
    db.add(FinancialMetric(
        company_id=company.id, revenue=data["revenue"], net_profit=data["net_profit"],
        profit_margin=data["profit_margin"], raw_extraction=data,
    ))
    db.commit()
    return data, risk_scoring_service.calculate_risk_score(company.id, db)


def test_same_company_gets_same_decision_in_any_unit(db, company, fake_llm, monkeypatch):
    results = [score(company, db, fake_llm, monkeypatch, *row) for row in SAME_COMPANY]
    assert {round(data["revenue"], 2) for data, _ in results} == {45_200}
    assert {data["_amount_unit"] for data, _ in results} == {"lakhs"}
    assert len({round(r["probability_of_default"], 9) for _, r in results}) == 1
    assert len({r["decision"] for _, r in results}) == 1


def test_a_very_large_company_is_not_rejected_for_its_size(db, company, fake_llm, monkeypatch):
    _, small = score(company, db, fake_llm, monkeypatch, "(₹ in Crores)", 452, 45.2, 300)
    _, large = score(company, db, fake_llm, monkeypatch, "(₹ in Crores)", 900_000, 90_000, 600_000)
    assert large["probability_of_default"] < 2 * small["probability_of_default"]
    assert large["decision"] == small["decision"]


@pytest.mark.parametrize("text, unit", [
    ("(` in Lakhs)", "lakhs"),  # some fonts turn ₹ into a backtick
    ("(₹ in Lakhs)", "lakhs"),
    ("₹ Lakhs", "lakhs"),
    ("(In ₹ crore, except per equity share data)", "crores"),
    ("All amounts are in INR millions", "millions"),
    ("(Amount in Rs.)", "rupees"),
    ("Rupees in thousands", "thousands"),
    ("The company sold lakhs of units and served a crore customers.", None),
])
def test_detect_unit(text, unit):
    assert detect_unit(text) == unit


def test_missing_unit_is_flagged(fake_llm, monkeypatch):
    monkeypatch.setattr(extraction, "_llm", fake_llm('{"revenue": 12845.3}').runnable())
    data = extraction.extract_financial_data("Revenue from operations 12,845.30")
    assert data["_source_unit"] == "not stated"
    assert "does not state its unit" in data["_extraction_reasoning"]


def test_document_without_amounts_gets_no_unit_warning(fake_llm, monkeypatch):
    monkeypatch.setattr(extraction, "_llm", fake_llm('{"cibil_score": 781}').runnable())
    data = extraction.extract_financial_data("CIBIL score is 781")
    assert "unit" not in data["_extraction_reasoning"]


def test_mixed_units_in_one_document():
    data = extraction._fallback_extraction("Turnover was Rs. 452 crore. Net profit was Rs. 980 lakh.")
    assert to_lakhs(data["revenue"], data["_unit"]) == 45_200
    assert to_lakhs(data["net_profit"], data["_unit"]) == pytest.approx(980)


def long_report():
    """150 pages. Standalone statements on 60-62, consolidated on 120-122."""
    def statements(scope, revenue):
        filler = "\n".join(f"Other item {i} {i},234.50 {i},111.20" for i in range(1, 9))
        return [
            f"{scope} Balance Sheet (₹ in Lakhs)\nEquipment 9,000.00 8,000.00\nNon-current assets\nInventories 2,000.00 1,900.00\n"
            f"Cash and cash equivalents 500.00 400.00\nTotal assets 30,000.00 28,000.00\nEquity and liabilities\n"
            f"Other equity 12,000.00 11,000.00\nTrade payables 3,000.00 2,000.00\nTotal current liabilities 7,000.00 6,000.00\n{filler}",
            f"{scope} Statement of Profit and Loss (₹ in Lakhs)\nRevenue from operations {revenue} 41,000.00\n"
            f"Finance costs 470 284\nTotal expenses 40,000.00 38,000.00\nProfit after tax 4,520.00 3,900.00\n{filler}",
            f"{scope} Cash Flow Statement (₹ in Lakhs)\nDepreciation 700.00 650.00\nFinance costs 900.00 800.00\n"
            f"Net cash from operating activities 5,100.00 4,000.00\nNet cash used in investing activities 2,000.00 1,000.00\n{filler}",
        ]

    pages = [f"Our people and our purpose. Section {n}. " * 12 for n in range(1, 151)]
    pages[59:62] = statements("Standalone", "33,000.00")
    pages[119:122] = statements("Consolidated", "45,200.00")
    return "".join(f"\n--- Page {n} ---\n{body}" for n, body in enumerate(pages, 1))


def test_statements_deep_in_a_long_report_are_read():
    text = long_report()
    assert text.index("45,200.00") > 15_000  # the old limit cut this off
    selected = select_text(text)
    assert selected["pages"] == [120, 121, 122]
    assert len(selected["text"]) <= STATEMENT_CHARS + 200

    data = extraction._fallback_extraction(selected["text"])
    assert "Finance costs 470 284" in selected["text"]  # small whole numbers are kept too
    assert data["revenue"] == 45_200 and data["total_assets"] == 30_000


def test_short_documents_are_sent_whole():
    assert select_text("Revenue 100") == {"text": "Revenue 100", "pages": None}


@pytest.mark.parametrize("footers, first_line", [
    (("412", "413"), "Total assets 900.00"),  # two printed pages on one sheet: read left, then right
    (("412", ""), "Total assets 900.00 Borrowings 55.00"),  # one wide page: keep the row together
])
def test_double_pages_are_read_one_half_at_a_time(footers, first_line):
    fitz = pytest.importorskip("fitz")
    from app.services.document_service import document_processor

    page = fitz.open().new_page(width=1000, height=600)
    page.insert_text((40, 100), "Total assets 900.00")
    page.insert_text((540, 100), "Borrowings 55.00")
    for x, footer in zip((40, 960), footers):
        page.insert_text((x, 580), footer)
    lines = [" ".join(line.split()) for line in document_processor._page_text(page).splitlines() if line.strip()]
    assert lines[0] == first_line
