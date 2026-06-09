"""Answer contract: cited results for engineer review."""

from __future__ import annotations

from pydantic import BaseModel, Field

from sisto.contracts.citation import ClauseRef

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
    assumptions: list[str] = Field(default_factory=list)
    results: list[CheckResult] = Field(default_factory=list[CheckResult])
    disclaimer: str = DISCLAIMER
