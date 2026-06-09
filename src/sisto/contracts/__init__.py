"""Shared, typed data contracts used across modules.

These ``pydantic`` models are the boundaries that keep human- and AI-written
code coherent. Change them deliberately; architectural changes warrant an ADR.
"""

from sisto.contracts.answer import Answer, CheckResult
from sisto.contracts.citation import ClauseRef
from sisto.contracts.config import (
    AnswerPolicy,
    CodeSelection,
    ConfigProfile,
)
from sisto.contracts.equation import EquationObject, Variable
from sisto.contracts.plan import CalcPlan, CheckSpec

__all__ = [
    "Answer",
    "AnswerPolicy",
    "CalcPlan",
    "CheckResult",
    "CheckSpec",
    "ClauseRef",
    "CodeSelection",
    "ConfigProfile",
    "EquationObject",
    "Variable",
]
