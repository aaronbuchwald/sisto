"""Eval harness: discover gold cases and report pass / pending / fail.

Gold files are loaded through the typed contract in :mod:`evals.runner.gold`,
so a malformed case fails the run (and CI) with a precise error. At Phase 0/1
there is no orchestration/retrieval pipeline yet, so valid cases report
``pending`` rather than running; once the pipeline lands the harness will run
them for real.

Run with::

    uv run python -m evals.runner.harness [--subset full|ci]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Literal

from evals.runner.gold import GoldValidationError, load_gold_cases

GOLD_DIR = Path(__file__).resolve().parent.parent / "gold"

ResultStatus = Literal["pass", "fail", "pending"]


def run(subset: str) -> int:
    """Run the (currently pending) gold suite; return a process exit code."""
    try:
        cases = load_gold_cases(GOLD_DIR)
    except GoldValidationError as exc:
        print("Gold case validation FAILED:\n")
        print(exc)
        return 1

    print(f"Eval harness — subset={subset!r}, {len(cases)} gold case(s)\n")
    results: list[tuple[str, ResultStatus]] = []
    for case in cases:
        # No pipeline yet -> every valid case is 'pending' by construction.
        result: ResultStatus = "pending"
        snippet = case.question[:60].replace("\n", " ")
        print(f"  [{result.upper():<7}] {case.id}: {snippet}")
        results.append((case.id, result))
    failed = sum(1 for _, r in results if r == "fail")
    pending = sum(1 for _, r in results if r == "pending")
    print(f"\n{len(results)} total · {failed} failed · {pending} pending")
    return 1 if failed else 0


def main() -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="Run the sisto eval suite.")
    parser.add_argument("--subset", default="full", choices=["full", "ci"])
    args = parser.parse_args()
    return run(str(args.subset))


if __name__ == "__main__":
    sys.exit(main())
