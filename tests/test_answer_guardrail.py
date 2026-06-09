"""Guardrail: refuse to assemble an answer with an uncited result."""

import pytest

from sisto.answer import UncitedClaimError, assemble_answer
from sisto.contracts.answer import CheckResult
from sisto.contracts.citation import ClauseRef
from sisto.contracts.config import ConfigProfile


def _profile() -> ConfigProfile:
    return ConfigProfile(profile_id="p", tenant="acme")


def _result(clause: str) -> CheckResult:
    return CheckResult(
        check_id="bending",
        name="Bending",
        capacity=461.5,
        unit="kN*m",
        citation=ClauseRef(standard="EN 1993-1-1", edition="2005", clause=clause),
    )


def test_refuses_uncited_result():
    with pytest.raises(UncitedClaimError):
        assemble_answer(
            question_id="q",
            assumptions=[],
            results=[_result(clause="")],
            profile=_profile(),
        )


def test_allows_cited_result():
    answer = assemble_answer(
        question_id="q",
        assumptions=["simply supported", "S355 steel"],
        results=[_result(clause="6.2.5")],
        profile=_profile(),
    )
    assert len(answer.results) == 1
    assert answer.assumptions == ["simply supported", "S355 steel"]
