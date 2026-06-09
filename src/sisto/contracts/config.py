"""Configuration contracts: which codes apply, and how to behave.

Profiles are layered (system -> firm -> project -> user -> query) and resolved by
``sisto.config.loader``. Everything is tenant-keyed so the single-firm
build can become multi-tenant without a schema change.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class CodeSelection(BaseModel):
    """A selected standard for one design domain (steel, loads, concrete, ...)."""

    standard: str
    edition: str
    national_annex: str | None = None


class AnswerPolicy(BaseModel):
    """How answers must be assembled and guarded."""

    require_citation: bool = True
    refuse_if_uncited: bool = True
    show_assumptions_block: bool = True


class ConfigProfile(BaseModel):
    """A fully resolved configuration for a given user/project/firm."""

    profile_id: str
    tenant: str
    jurisdiction: list[str] = Field(default_factory=list)
    codes: dict[str, CodeSelection] = Field(default_factory=dict)
    partial_factors: dict[str, float] = Field(default_factory=dict)
    deflection_limits: dict[str, str] = Field(default_factory=dict)
    units: str = "SI"
    proprietary_namespace: str | None = None
    answer_policy: AnswerPolicy = Field(default_factory=AnswerPolicy)
    version: int = 1
