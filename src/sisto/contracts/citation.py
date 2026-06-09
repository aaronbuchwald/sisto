"""Citation contract: every code claim links back to a specific clause."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class ClauseRef(BaseModel):
    """A reference to a specific clause in a standard or proprietary document."""

    standard: str
    edition: str
    clause: str
    source_type: Literal["public", "proprietary"] = "public"
    tenant: str | None = None
