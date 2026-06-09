"""Calculation-plan contract: the LLM's structured output (no arithmetic).

The orchestration layer emits a ``CalcPlan``; the deterministic engine executes
it. The model decides *what* to check; the engine decides *what the numbers are*.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

LimitState = Literal["ULS", "SLS"]


class CheckSpec(BaseModel):
    """One check the engine should perform, naming its equation and inputs."""

    check_id: str
    name: str
    limit_state: LimitState
    equation_id: str
    inputs: dict[str, float] = Field(default_factory=dict)


class CalcPlan(BaseModel):
    """An ordered set of checks plus the assumptions they rest on."""

    question_id: str
    assumptions: list[str] = Field(default_factory=list)
    checks: list[CheckSpec] = Field(default_factory=list[CheckSpec])
