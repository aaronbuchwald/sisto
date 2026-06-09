"""Retrieval: hybrid, config-filtered search over the corpus.

The concrete implementation arrives in Phase 2. The ``Retriever`` protocol fixes
the interface now so other modules can be built against it.
"""

from __future__ import annotations

from typing import Protocol

from sisto.contracts.citation import ClauseRef
from sisto.contracts.config import ConfigProfile


class Retriever(Protocol):
    """Returns clauses supporting a query, filtered by the active config."""

    def search(self, query: str, profile: ConfigProfile, *, top_k: int = 8) -> list[ClauseRef]:
        """Return up to ``top_k`` supporting clauses for ``query``."""
        ...


__all__ = ["Retriever"]
