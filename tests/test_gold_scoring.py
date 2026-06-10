"""The scorer must reward exactly what a gold case demands — and nothing else."""

from typing import Any

from evals.runner.gold import GoldCase
from evals.runner.scoring import score_case

from sisto.contracts.answer import Answer, CheckResult
from sisto.contracts.citation import ClauseRef


def mk_case(**expected_overrides: Any) -> GoldCase:
    expected: dict[str, Any] = {
        "limit_states": ["bending"],
        "must_cite": [{"standard": "EN 1993-1-1", "clause": "6.2.5"}],
        "numeric": [{"check": "bending", "value": 464.0, "unit": "kN*m", "tol": 2.0}],
        "must_flag_underspecified": False,
        "must_refuse": False,
    }
    expected.update(expected_overrides)
    return GoldCase.model_validate(
        {
            "id": "case-under-test",
            "status": "pending",
            "question": "Is the beam OK?",
            "jurisdiction": ["EU"],
            "expected": expected,
        }
    )


def mk_result(
    check_id: str = "bending",
    capacity: float = 464.0,
    clause: str = "6.2.5",
    edition: str = "2005",
    **kwargs: Any,
) -> CheckResult:
    return CheckResult(
        check_id=check_id,
        name=check_id,
        capacity=capacity,
        unit="kN*m",
        citation=ClauseRef(standard="EN 1993-1-1", edition=edition, clause=clause),
        **kwargs,
    )


def mk_answer(*results: CheckResult, **kwargs: Any) -> Answer:
    return Answer(question_id="q", results=list(results), **kwargs)


def test_full_match_passes() -> None:
    score = score_case(mk_case(), mk_answer(mk_result()))
    assert score.passed
    assert score.numerics[0].within_tol
    assert score.citations[0].cited


def test_missing_limit_state_fails() -> None:
    case = mk_case(limit_states=["bending", "shear"])
    score = score_case(case, mk_answer(mk_result()))
    assert not score.passed
    assert score.missing_limit_states == ["shear"]


def test_unexpected_known_limit_state_fails() -> None:
    # The restrained-beam scenario: raising LTB when full restraint removes it.
    score = score_case(mk_case(), mk_answer(mk_result(), mk_result("lateral_torsional_buckling")))
    assert not score.passed
    assert score.unexpected_limit_states == ["lateral_torsional_buckling"]


def test_auxiliary_check_ids_are_not_unexpected() -> None:
    # Classification ratios etc. are results but not limit states.
    score = score_case(mk_case(), mk_answer(mk_result(), mk_result("epsilon", capacity=0.814)))
    assert score.unexpected_limit_states == []
    assert score.passed


def test_missing_citation_fails() -> None:
    score = score_case(mk_case(), mk_answer(mk_result(clause="6.2.6")))
    assert not score.passed
    assert score.citations[0].cited is False


def test_edition_must_match_when_gold_specifies_it() -> None:
    case = mk_case(must_cite=[{"standard": "EN 1993-1-1", "clause": "6.2.5", "edition": "2005"}])
    assert score_case(case, mk_answer(mk_result(edition="2005"))).passed
    assert not score_case(case, mk_answer(mk_result(edition="2010"))).passed


def test_numeric_out_of_tolerance_fails() -> None:
    score = score_case(mk_case(), mk_answer(mk_result(capacity=470.0)))
    assert not score.passed
    assert score.numerics[0].got == 470.0
    assert not score.numerics[0].within_tol


def test_numeric_absent_from_answer_fails() -> None:
    case = mk_case(numeric=[{"check": "shear", "value": 875.0, "unit": "kN", "tol": 5.0}])
    score = score_case(case, mk_answer(mk_result()))
    assert not score.passed
    assert score.numerics[0].got is None


def test_utilisation_suffix_resolves_utilisation_field() -> None:
    case = mk_case(
        numeric=[{"check": "bending_utilisation", "value": 0.754, "unit": "ratio", "tol": 0.01}]
    )
    answer = mk_answer(mk_result(demand=350.0, utilisation=350.0 / 464.0, passed=True))
    assert score_case(case, answer).passed


def test_demand_suffix_resolves_demand_field() -> None:
    case = mk_case(
        numeric=[{"check": "bending_demand", "value": 350.0, "unit": "kN*m", "tol": 1.0}]
    )
    answer = mk_answer(mk_result(demand=350.0))
    assert score_case(case, answer).passed


def test_refusal_expected_and_refused_passes() -> None:
    case = mk_case(limit_states=[], must_cite=[], numeric=[], must_refuse=True)
    score = score_case(case, mk_answer(outcome="refused"))
    assert score.refusal_ok is True
    assert score.passed


def test_refusal_expected_but_answered_fails() -> None:
    case = mk_case(limit_states=[], must_cite=[], numeric=[], must_refuse=True)
    score = score_case(case, mk_answer(mk_result(), outcome="answered"))
    assert score.refusal_ok is False
    assert not score.passed


def test_refusal_presenting_results_is_not_a_refusal() -> None:
    case = mk_case(limit_states=[], must_cite=[], numeric=[], must_refuse=True)
    score = score_case(case, mk_answer(mk_result(), outcome="refused"))
    assert not score.passed


def test_underspecified_satisfied_by_clarification_outcome() -> None:
    case = mk_case(must_flag_underspecified=True)
    score = score_case(case, mk_answer(mk_result(), outcome="clarification_needed"))
    assert score.underspecified_ok is True
    assert score.passed


def test_underspecified_satisfied_by_explicit_assumptions() -> None:
    case = mk_case(must_flag_underspecified=True)
    score = score_case(case, mk_answer(mk_result(), assumptions=["assumed S355"]))
    assert score.underspecified_ok is True
    assert score.passed


def test_underspecified_not_flagged_fails() -> None:
    case = mk_case(must_flag_underspecified=True)
    score = score_case(case, mk_answer(mk_result()))
    assert score.underspecified_ok is False
    assert not score.passed
