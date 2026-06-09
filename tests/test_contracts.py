"""Contracts smoke tests: models construct with sensible defaults."""

from sisto.contracts.answer import Answer, CheckResult
from sisto.contracts.citation import ClauseRef
from sisto.contracts.config import ConfigProfile


def test_answer_carries_disclaimer_by_default():
    answer = Answer(question_id="q1")
    assert "licensed engineer" in answer.disclaimer
    assert answer.results == []


def test_check_result_optional_demand():
    result = CheckResult(
        check_id="bending",
        name="Bending",
        capacity=461.5,
        unit="kN*m",
        citation=ClauseRef(standard="EN 1993-1-1", edition="2005", clause="6.2.5"),
    )
    assert result.demand is None
    assert result.passed is None


def test_config_profile_defaults():
    profile = ConfigProfile(profile_id="p", tenant="acme")
    assert profile.answer_policy.refuse_if_uncited is True
    assert profile.units == "SI"
    assert profile.version == 1
