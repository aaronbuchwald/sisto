"""Typed gold-case contract and validating loader.

The gold YAML files under ``evals/gold/`` are the executable spec for Gate 1.
This module makes the format machine-enforced: a malformed case fails CI with a
precise error instead of being silently listed as pending. The rules mirror the
documented template (``evals/gold/_TEMPLATE.gold.yaml``):

- ``status`` is ``pending`` or ``ready``; ``ready`` requires ``signed_off_by``
  and ``pending`` forbids it (sign-off and status move together).
- ``must_refuse`` and ``must_flag_underspecified`` are mutually exclusive — a
  refusal is not a clarification request.
- A refusal case keeps ``limit_states`` / ``must_cite`` / ``numeric`` empty.
- ``id`` must equal the filename stem so cases are addressable by either.
- Unknown fields are rejected, so typos surface instead of being ignored.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

GOLD_SUFFIX = ".gold.yaml"


class MustCite(BaseModel):
    """A clause the answer must cite. ``edition`` is optional in gold files;
    when given, scoring must match it exactly."""

    model_config = ConfigDict(extra="forbid")

    standard: str = Field(min_length=1)
    clause: str = Field(min_length=1)
    edition: str | None = None


class NumericExpectation(BaseModel):
    """An expected numeric result with an absolute tolerance."""

    model_config = ConfigDict(extra="forbid")

    check: str = Field(min_length=1)
    value: float
    unit: str = Field(min_length=1)
    tol: float = Field(ge=0)


class GoldExpected(BaseModel):
    """The ``expected`` block: what a correct answer must contain."""

    model_config = ConfigDict(extra="forbid")

    limit_states: list[str] = Field(default_factory=list)
    must_cite: list[MustCite] = Field(default_factory=list[MustCite])
    numeric: list[NumericExpectation] = Field(default_factory=list[NumericExpectation])
    must_flag_underspecified: bool = False
    must_refuse: bool = False

    @model_validator(mode="after")
    def _refusal_invariants(self) -> GoldExpected:
        if self.must_refuse:
            if self.must_flag_underspecified:
                raise ValueError("must_refuse and must_flag_underspecified are mutually exclusive")
            if self.limit_states or self.must_cite or self.numeric:
                raise ValueError(
                    "a refusal case must keep limit_states, must_cite and numeric empty"
                )
        return self


class GoldCase(BaseModel):
    """One gold eval case — a seed question plus its expert-expected answer."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    status: Literal["pending", "ready"]
    question: str = Field(min_length=1)
    jurisdiction: list[str] = Field(min_length=1)
    expected: GoldExpected
    notes: str = ""
    signed_off_by: str = ""

    @model_validator(mode="after")
    def _signoff_matches_status(self) -> GoldCase:
        if self.status == "ready" and not self.signed_off_by.strip():
            raise ValueError("status 'ready' requires a non-empty signed_off_by")
        if self.status == "pending" and self.signed_off_by.strip():
            raise ValueError("status 'pending' must keep signed_off_by empty")
        return self


class GoldValidationError(Exception):
    """Raised when one or more gold files fail validation.

    The message lists every error across every file, so a single CI run
    surfaces all problems at once.
    """


def load_gold_cases(directory: Path) -> list[GoldCase]:
    """Load and validate every ``*.gold.yaml`` in ``directory``.

    Files whose name starts with ``_`` (the template) are skipped. Raises
    :class:`GoldValidationError` listing all problems if any file is invalid.
    """
    cases: list[GoldCase] = []
    errors: list[str] = []
    for path in sorted(directory.glob(f"*{GOLD_SUFFIX}")):
        if path.name.startswith("_"):
            continue
        try:
            loaded = yaml.safe_load(path.read_text())
        except yaml.YAMLError as exc:
            errors.append(f"{path.name}: invalid YAML — {exc}")
            continue
        if not isinstance(loaded, dict):
            errors.append(f"{path.name}: top level must be a mapping")
            continue
        try:
            case = GoldCase.model_validate(loaded)
        except ValidationError as exc:
            errors.append(f"{path.name}: {exc}")
            continue
        stem = path.name.removesuffix(GOLD_SUFFIX)
        if case.id != stem:
            errors.append(f"{path.name}: id {case.id!r} does not match filename stem {stem!r}")
            continue
        cases.append(case)
    if errors:
        raise GoldValidationError("\n".join(errors))
    return cases
