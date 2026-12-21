from __future__ import annotations

import argparse
from pathlib import Path

from .checker import CheckResult, check_answer


def _print_result(result: CheckResult) -> None:
    print(f"Claims checked: {len(result.claims)}")
    print(f"Supported-claim ratio: {result.supported_ratio:.0%} (coverage, not confidence)")
    for index, claim in enumerate(result.claims, 1):
        print(f"\n{index}. [{claim.verdict.upper()}] {claim.claim}")
        if claim.evidence:
            print(f"   {claim.evidence_kind.capitalize()} evidence: {claim.evidence}")
        print(f"   Explanation: {claim.explanation}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Check whether answer claims are grounded in reference text.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    check_parser = subparsers.add_parser("check", help="check two UTF-8 text files")
    check_parser.add_argument("--reference", required=True, type=Path)
    check_parser.add_argument("--answer", required=True, type=Path)
    subparsers.add_parser("demo", help="run the three included examples")
    args = parser.parse_args()

    if args.command == "check":
        result = check_answer(args.reference.read_text(encoding="utf-8"), args.answer.read_text(encoding="utf-8"))
        _print_result(result)
    else:
        examples = [
            ("Supported - travel", "Passengers may change a standard ticket once before departure.", "A standard ticket can be changed once before departure."),
            ("Unsupported - library", "Library books are loaned for 21 days.", "Library books are automatically renewed for another 21 days."),
            ("Mixed - software", "A license is refundable within 14 days if the software has not been activated.", "A license is refundable within 14 days if it has not been activated, and activated software is refundable."),
        ]
        for title, reference, answer in examples:
            print(f"\n=== {title} ===")
            _print_result(check_answer(reference, answer))
