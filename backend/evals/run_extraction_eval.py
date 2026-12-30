"""
Measures how accurately financial fields, and their units, are read from documents.

    python -m evals.run_extraction_eval --mode regex               # offline backup, no key needed
    python -m evals.run_extraction_eval --mode llm                 # the real path, needs GROQ_API_KEY
    python -m evals.run_extraction_eval --mode llm --reports DIR   # real annual reports

extraction_docs.json holds short made-up documents. annual_reports.json lists real FY 2023-24
reports with answers copied by hand from the consolidated statements. The PDFs are not in the
repo: download each "url" to DIR/<name>.pdf. Where a report prints a figure with and without
minority interest, either is accepted. Every answer is compared in ₹ lakhs, so reading the
wrong unit counts as wrong.

"dev" documents were used while fixing the code; "holdout" ones were not. If you tune against
a holdout document, move it to "dev".
"""

import argparse
import json
import os

from app.services import extraction_service as module
from app.services.document_service import document_processor
from app.services.units import AMOUNT_FIELDS, to_lakhs

service = module.financial_extraction_service
FIELDS = [
    "revenue", "net_profit", "ebitda", "total_assets", "total_liabilities", "total_debt",
    "shareholders_equity", "interest_expense", "cibil_score", "cibil_rank", "npa_classification",
]
REPORT_FIELDS = [
    "revenue", "net_profit", "total_assets", "total_debt", "shareholders_equity",
    "interest_expense", "current_assets", "current_liabilities", "cash_flow_operations",
]


def matches(field, want, got, unit) -> bool:
    if isinstance(want, str):
        return str(got).lower() == want
    options = want if isinstance(want, list) else [want]
    if field in AMOUNT_FIELDS:
        options = [to_lakhs(value, None if unit == "not stated" else unit) for value in options]
    return any(abs(float(got) - value) <= 0.001 * abs(value) for value in options)


def compare(doc: dict, predicted: dict, fields) -> dict:
    """Count correct, wrong, missed and invented fields for one document."""
    counts = {"correct": 0, "wrong": 0, "missed": 0, "invented": 0}
    details = []
    for field in fields:
        want, got = doc["truth"].get(field), predicted.get(field)
        if want is None and got is None:
            continue
        if want is None:
            outcome = "invented"
        elif got is None:
            outcome = "missed"
        else:
            outcome = "correct" if matches(field, want, got, doc["unit"]) else "wrong"
        counts[outcome] += 1
        if outcome != "correct":
            unit = f" {doc['unit']}" if field in AMOUNT_FIELDS else ""
            details.append(f"{field}: {outcome} (expected {want}{unit}, got {got})")
    return {**counts, "details": details}


class NoLLM:
    """Makes the app use its pattern-based backup."""

    def invoke(self, _prompt):
        raise RuntimeError("offline")


def extract(text: str, mode: str) -> dict:
    if mode == "regex":
        service._llm = NoLLM()
        return service.extract_financial_data(text)

    original = service._fallback_extraction

    def fail(_text):
        raise RuntimeError("LLM extraction failed; see the log line above")

    service._fallback_extraction = fail  # no silent switch to the backup
    try:
        return service.extract_financial_data(text)
    finally:
        service._fallback_extraction = original


def load(name: str) -> list:
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), name), encoding="utf-8") as f:
        return json.load(f)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["regex", "llm"], default="regex")
    parser.add_argument("--reports", metavar="DIR", help="folder with the annual report PDFs")
    parser.add_argument("--first-15000-chars", action="store_true",
                        help="read only the start of each report, as the app did before")
    parser.add_argument("--only", metavar="NAME", help="test a single document")
    args = parser.parse_args()

    docs = load("annual_reports.json" if args.reports else "extraction_docs.json")
    if args.only:
        docs = [d for d in docs if d["name"] == args.only]
    fields = REPORT_FIELDS if args.reports else FIELDS
    for split in sorted({d["split"] for d in docs}):
        total = {"correct": 0, "wrong": 0, "missed": 0, "invented": 0}
        failed = 0
        print(f"\n[{split}]", flush=True)
        for doc in (d for d in docs if d["split"] == split):
            text = doc.get("text")
            if args.reports:
                text = document_processor.extract_text_from_pdf(os.path.join(args.reports, doc["name"] + ".pdf"))["text"]
                if args.first_15000_chars:
                    text = text[:15000]
            try:
                predicted = extract(text, args.mode)
            except RuntimeError as e:
                failed += 1
                print(f"  {doc['name']}: {e}")
                continue
            result = compare(doc, predicted, fields)
            for key in total:
                total[key] += result[key]
            if args.reports:
                print(f"  {doc['name']}: {result['correct']} correct, pages read: {predicted['_pages_read']}, "
                      f"unit: {predicted['_source_unit']}")
            for line in result["details"]:
                print(f"  {doc['name']}: {line}")
        count = total["correct"] + total["wrong"] + total["missed"]
        print(f"  {args.mode}: {total['correct']}/{count} fields correct, {total['wrong']} wrong, "
              f"{total['missed']} missed, {total['invented']} invented"
              + (f", {failed} documents failed and are not counted" if failed else ""), flush=True)


if __name__ == "__main__":
    main()
