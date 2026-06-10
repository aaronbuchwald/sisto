"""Answer contract: cited results for engineer review."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from sisto.contracts.citation import ClauseRef

AnswerOutcome = Literal["answered", "clarification_needed", "refused"]
"""How the system disposed of the question.

``answered``: checks were run and results are presented.
``clarification_needed``: the question is under-specified; the system asks for
    (or explicitly assumes) the missing inputs instead of fabricating them.
``refused``: nothing citable supports an answer (e.g. un-adopted code); the
    system declines rather than guesses.
"""

DISCLAIMER = (
    "Decision-support only. All results require review and sign-off by a "
    "licensed engineer (PE/CEng). This output does not constitute certification."
)


class CheckResult(BaseModel):
    """The deterministic outcome of a single check, with its citation."""

    check_id: str
    name: str
    capacity: float
    unit: str
    demand: float | None = None
    utilisation: float | None = None
    passed: bool | None = None
    citation: ClauseRef


class Answer(BaseModel):
    """A complete, cited answer to a question."""

    question_id: str
    outcome: AnswerOutcome = "answered"
    assumptions: list[str] = Field(default_factory=list)
    results: list[CheckResult] = Field(default_factory=list[CheckResult])
    disclaimer: str = DISCLAIMER
