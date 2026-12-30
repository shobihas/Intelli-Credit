"""
Measures how accurately financial fields are read from documents.

    python -m evals.run_extraction_eval --mode regex    # offline fallback, no key needed
    python -m evals.run_extraction_eval --mode llm      # the real path, needs GROQ_API_KEY

The documents in extraction_docs.json are made up, with hand-written answers.
"dev" documents were used to fix the fallback patterns. "holdout" ones were written after
the patterns were final. If you tune against a holdout document, move it to "dev".
"""

import argparse
import json
import os

from app.services.extraction_service import financial_extraction_service as service

FIELDS = [
    "revenue", "net_profit", "ebitda", "total_assets", "total_liabilities", "total_debt",
    "shareholders_equity", "interest_expense", "cibil_score", "cibil_rank", "npa_classification",
]


def compare(truth: dict, predicted: dict) -> dict:
    """Count correct, wrong, missed and invented fields for one document."""
    counts = {"correct": 0, "wrong": 0, "missed": 0, "invented": 0}
    details = []
    for field in FIELDS:
        want, got = truth.get(field), predicted.get(field)
        if want is None and got is None:
            continue
        if want is None:
            outcome = "invented"
        elif got is None:
            outcome = "missed"
        elif isinstance(want, str):
            outcome = "correct" if str(got).lower() == want else "wrong"
        else:
            outcome = "correct" if abs(float(got) - want) <= 0.001 * abs(want) else "wrong"
        counts[outcome] += 1
        if outcome != "correct":
            details.append(f"{field}: {outcome} (expected {want}, got {got})")
    return {**counts, "details": details}


def llm_extract(text: str) -> dict:
    """The LLM path, without its silent switch to the regex fallback."""
    original = service._fallback_extraction

    def fail(_text):
        raise RuntimeError("LLM extraction failed; see the log line above")

    service._fallback_extraction = fail
    try:
        return service.extract_financial_data(text)
    finally:
        service._fallback_extraction = original


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["regex", "llm"], default="regex")
    mode = parser.parse_args().mode
    extract = service._fallback_extraction if mode == "regex" else llm_extract

    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "extraction_docs.json")
    with open(path, encoding="utf-8") as f:
        docs = json.load(f)

    for split in ("dev", "holdout"):
        total = {"correct": 0, "wrong": 0, "missed": 0, "invented": 0}
        failed = 0
        print(f"\n[{split}]", flush=True)
        for doc in (d for d in docs if d["split"] == split):
            try:
                predicted = extract(doc["text"])
            except RuntimeError as e:
                failed += 1
                print(f"  {doc['name']}: {e}")
                continue
            result = compare(doc["truth"], predicted)
            for key in total:
                total[key] += result[key]
            for line in result["details"]:
                print(f"  {doc['name']}: {line}")
        fields = total["correct"] + total["wrong"] + total["missed"]
        print(f"  {mode}: {total['correct']}/{fields} fields correct, {total['wrong']} wrong, "
              f"{total['missed']} missed, {total['invented']} invented"
              + (f", {failed} documents failed and are not counted" if failed else ""), flush=True)


if __name__ == "__main__":
    main()
