"""Eval harness: discover gold cases and report pass / pending / fail.

At Phase 0 there is no orchestration/retrieval pipeline yet, so gold cases report
``pending`` rather than running. The harness still executes and exits 0 so CI is
green on the empty pipeline; once the pipeline lands it will run cases for real.

Run with::

    uv run python -m evals.runner.harness [--subset full|ci]
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast

import yaml

GOLD_DIR = Path(__file__).resolve().parent.parent / "gold"

Status = Literal["pass", "fail", "pending"]


@dataclass(frozen=True)
class GoldCase:
    """A single gold eval case loaded from a ``*.gold.yaml`` file."""

    case_id: str
    question: str
    status: Status


def load_gold_cases(directory: Path) -> list[GoldCase]:
    """Load gold cases from ``directory`` (ignores the ``_TEMPLATE`` file)."""
    cases: list[GoldCase] = []
    for path in sorted(directory.glob("*.gold.yaml")):
        if path.stem.startswith("_"):
            continue
        loaded = yaml.safe_load(path.read_text())
        if not isinstance(loaded, dict):
            continue
        data = cast("dict[str, object]", loaded)
        case_id = str(data.get("id", path.stem))
        question = str(data.get("question", "")).strip()
        # No pipeline yet -> every case is 'pending' by construction.
        cases.append(GoldCase(case_id=case_id, question=question, status="pending"))
    return cases


def run(subset: str) -> int:
    """Run the (currently pending) gold suite; return a process exit code."""
    cases = load_gold_cases(GOLD_DIR)
    print(f"Eval harness — subset={subset!r}, {len(cases)} gold case(s)\n")
    for case in cases:
        snippet = case.question[:60].replace("\n", " ")
        print(f"  [{case.status.upper():<7}] {case.case_id}: {snippet}")
    failed = sum(1 for c in cases if c.status == "fail")
    pending = sum(1 for c in cases if c.status == "pending")
    print(f"\n{len(cases)} total · {failed} failed · {pending} pending")
    return 1 if failed else 0


def main() -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="Run the sisto eval suite.")
    parser.add_argument("--subset", default="full", choices=["full", "ci"])
    args = parser.parse_args()
    return run(str(args.subset))


if __name__ == "__main__":
    sys.exit(main())
