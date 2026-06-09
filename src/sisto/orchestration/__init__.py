"""Orchestration: the LLM planner that classifies a question and plans checks.

The planner emits a :class:`CalcPlan` only — it never computes numbers. Prompts
live in ``prompts/``. Concrete implementation arrives in Phase 2.
"""

from __future__ import annotations

from typing import Protocol

from sisto.contracts.config import ConfigProfile
from sisto.contracts.plan import CalcPlan


class Planner(Protocol):
    """Turns a natural-language question into a structured calculation plan."""

    def plan(self, question: str, profile: ConfigProfile) -> CalcPlan:
        """Classify the question and return the checks to perform (no math)."""
        ...


__all__ = ["Planner"]
