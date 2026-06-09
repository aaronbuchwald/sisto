"""Answer assembly with the no-uncited-claims guardrail."""

from __future__ import annotations

from sisto.contracts.answer import Answer, CheckResult
from sisto.contracts.config import ConfigProfile


class UncitedClaimError(RuntimeError):
    """Raised when a result lacks a citation and policy forbids uncited claims."""


def assemble_answer(
    *,
    question_id: str,
    assumptions: list[str],
    results: list[CheckResult],
    profile: ConfigProfile,
) -> Answer:
    """Assemble a cited answer, enforcing the configured citation policy.

    Raises:
        UncitedClaimError: if ``refuse_if_uncited`` is set and any result is
            missing a clause reference.
    """
    if profile.answer_policy.refuse_if_uncited:
        for result in results:
            if not result.citation.clause:
                raise UncitedClaimError(f"check {result.check_id!r} has no clause citation")
    return Answer(question_id=question_id, assumptions=assumptions, results=results)


__all__ = ["UncitedClaimError", "assemble_answer"]
