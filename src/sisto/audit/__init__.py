"""Audit log: an immutable record of every run for traceability and evals."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Protocol

from pydantic import BaseModel, Field

from sisto.contracts.answer import Answer
from sisto.contracts.plan import CalcPlan


class AuditRecord(BaseModel):
    """One run: inputs, the plan, the answer, and the config version used."""

    question_id: str
    question: str
    tenant: str
    config_version: int
    plan: CalcPlan
    answer: Answer
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class AuditSink(Protocol):
    """Appends audit records to durable, append-only storage."""

    def append(self, record: AuditRecord) -> None:
        """Persist one audit record."""
        ...


__all__ = ["AuditRecord", "AuditSink"]
