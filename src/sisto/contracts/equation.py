"""Equation contract: equations are structured objects, not prose.

Storing equations with declared variables and units lets the deterministic
engine bind to them directly rather than re-parsing text.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from sisto.contracts.citation import ClauseRef


class Variable(BaseModel):
    """A named variable in an equation, with its physical unit."""

    symbol: str
    description: str
    unit: str


class EquationObject(BaseModel):
    """A code equation with the metadata needed to evaluate and cite it."""

    equation_id: str
    name: str
    expression: str  # machine-evaluable form, e.g. "W * f_y / gamma_M0"
    latex: str
    result_unit: str
    variables: list[Variable] = Field(default_factory=list[Variable])
    citation: ClauseRef
