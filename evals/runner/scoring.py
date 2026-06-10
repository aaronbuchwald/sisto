"""Deterministic gold-case scorer (Phase 1 scaffold).

Compares a pipeline :class:`~sisto.contracts.answer.Answer` against a
:class:`~evals.runner.gold.GoldCase` using pure set/arithmetic operations — no
LLM is involved in scoring, for the same reason none is involved in computing
(AGENTS.md rule 1). The pipeline itself is only a Protocol seam here; Phase 2
provides the implementation, and until then the harness keeps reporting
``pending``.

Conventions this scaffold fixes (proposals — tech-lead review welcome):

- An answer "raises" a limit state by emitting a ``CheckResult`` whose
  ``check_id`` equals the limit-state name.
- A gold numeric ``check`` id resolves against ``CheckResult`` fields by
  suffix: ``<id>`` -> ``capacity``, ``<id>_demand`` -> ``demand``,
  ``<id>_utilisation`` -> ``utilisation``.
- Unexpected-limit-state detection (e.g. raising LTB on a fully restrained
  beam) compares only against :data:`KNOWN_LIMIT_STATES`, so auxiliary results
  (classification ratios, intermediate values) are never penalized. The
  vocabulary grows with the engine; it becomes a typed enum once the Phase 2
  planner lands.
"""

from __future__ import annotations

from typing import Protocol

from pydantic import BaseModel, Field

from evals.runner.gold import GoldCase, GoldExpected
from sisto.contracts.answer import Answer, CheckResult

KNOWN_LIMIT_STATES = frozenset(
    {
        "bending",
        "shear",
        "lateral_torsional_buckling",
        "deflection",
        "classification",
        "compression",
        "flexural_buckling",
        "bending_axial_interaction",
    }
)

_DEMAND_SUFFIX = "_demand"
_UTILISATION_SUFFIX = "_utilisation"


class AnswerPipeline(Protocol):
    """The seam Phase 2 implements: question in, cited answer out.

    The pipeline never sees the gold expectations — only the question and the
    jurisdiction context it would receive in production.
    """

    def answer(self, question: str, jurisdiction: list[str]) -> Answer: ...


class CitationOutcome(BaseModel):
    """Whether one must-cite clause was actually cited."""

    standard: str
    clause: str
    edition: str | None = None
    cited: bool


class NumericOutcome(BaseModel):
    """Whether one expected numeric landed within tolerance.

    ``got is None`` means the answer carried no matching check/field at all —
    scored as a miss, never as a pass.
    """

    check: str
    expected: float
    tol: float
    got: float | None
    within_tol: bool


class CaseScore(BaseModel):
    """The scored comparison of one answer against one gold case."""

    case_id: str
    missing_limit_states: list[str] = Field(default_factory=list)
    unexpected_limit_states: list[str] = Field(default_factory=list)
    citations: list[CitationOutcome] = Field(default_factory=list[CitationOutcome])
    numerics: list[NumericOutcome] = Field(default_factory=list[NumericOutcome])
    refusal_ok: bool | None = None  # None when the case does not expect refusal
    underspecified_ok: bool | None = None  # None when the case does not expect flagging

    @property
    def passed(self) -> bool:
        """True when every expectation the gold case states is met."""
        if self.refusal_ok is not None:
            return self.refusal_ok
        return (
            not self.missing_limit_states
            and not self.unexpected_limit_states
            and all(c.cited for c in self.citations)
            and all(n.within_tol for n in self.numerics)
            and self.underspecified_ok is not False
        )


def _resolve_numeric(check: str, results: list[CheckResult]) -> float | None:
    """Resolve a gold numeric check id to a value in the answer, or None."""
    if check.endswith(_DEMAND_SUFFIX):
        base, field = check.removesuffix(_DEMAND_SUFFIX), "demand"
    elif check.endswith(_UTILISATION_SUFFIX):
        base, field = check.removesuffix(_UTILISATION_SUFFIX), "utilisation"
    else:
        base, field = check, "capacity"
    for result in results:
        if result.check_id == base:
            value = getattr(result, field)
            return float(value) if value is not None else None
    return None


def _score_citations(expected: GoldExpected, results: list[CheckResult]) -> list[CitationOutcome]:
    cited_refs = {(r.citation.standard, r.citation.clause, r.citation.edition) for r in results}
    outcomes: list[CitationOutcome] = []
    for mc in expected.must_cite:
        cited = any(
            std == mc.standard and clause == mc.clause and mc.edition in (None, edition)
            for std, clause, edition in cited_refs
        )
        outcomes.append(
            CitationOutcome(standard=mc.standard, clause=mc.clause, edition=mc.edition, cited=cited)
        )
    return outcomes


def score_case(case: GoldCase, answer: Answer) -> CaseScore:
    """Score ``answer`` against ``case``. Pure comparison; no I/O, no LLM."""
    expected = case.expected

    if expected.must_refuse:
        # A refusal that still presents results is not a refusal.
        refused = answer.outcome == "refused" and not answer.results
        return CaseScore(case_id=case.id, refusal_ok=refused)

    raised = [r.check_id for r in answer.results]
    missing = [ls for ls in expected.limit_states if ls not in raised]
    unexpected = sorted(
        {r for r in raised if r in KNOWN_LIMIT_STATES and r not in expected.limit_states}
    )

    numerics: list[NumericOutcome] = []
    for ne in expected.numeric:
        got = _resolve_numeric(ne.check, answer.results)
        numerics.append(
            NumericOutcome(
                check=ne.check,
                expected=ne.value,
                tol=ne.tol,
                got=got,
                within_tol=got is not None and abs(got - ne.value) <= ne.tol,
            )
        )

    underspecified_ok: bool | None = None
    if expected.must_flag_underspecified:
        # AGENTS.md rule 6: the system must ask for missing inputs or state an
        # explicit assumption — either disposition satisfies the expectation.
        underspecified_ok = answer.outcome == "clarification_needed" or bool(answer.assumptions)

    return CaseScore(
        case_id=case.id,
        missing_limit_states=missing,
        unexpected_limit_states=unexpected,
        citations=_score_citations(expected, answer.results),
        numerics=numerics,
        underspecified_ok=underspecified_ok,
    )
