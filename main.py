"""Command line demo.

    python main.py                 run all sample applicants
    python main.py --file x.json   run one applicant from a JSON file
"""
from __future__ import annotations

import argparse
import json

from graph import build_app, run_onboarding
from knowledge_base import get_kb
from samples import get_samples

ICON = {"APPROVED": "[ APPROVED ]", "REJECTED": "[ REJECTED ]", "ESCALATED": "[ ESCALATED ]", "PENDING_DOCUMENTS": "[ PENDING DOCS ]"}


def show(label: str, result: dict) -> None:
    print("=" * 78)
    print(label)
    print("-" * 78)
    for line in result["trace"]:
        print("  >", line)
    for f in result.get("findings", []):
        print(f"    - {f['rule_id']} ({f['severity']}): {f['detail']}")
    print(f"\n  {ICON[result['decision']]}  risk={result.get('risk_score', '-')}  {result['rationale']}\n")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--file", help="applicant JSON file")
    args = p.parse_args()

    print(f"Orchestration: {build_app().engine} | Retrieval: {get_kb().backend}\n")
    if args.file:
        with open(args.file, encoding="utf-8") as f:
            show(args.file, run_onboarding(json.load(f)))
        return
    for label, applicant in get_samples().items():
        show(label, run_onboarding(applicant))


if __name__ == "__main__":
    main()
