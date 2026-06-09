"""Numeric eval: the deterministic engine must match a hand calculation.

Numeric evals run as ordinary pytest tests so they are exact and deterministic.
"""

import pytest

from sisto.calc import bending_resistance
from sisto.contracts.citation import ClauseRef

CITATION = ClauseRef(standard="EN 1993-1-1", edition="2005", clause="6.2.5")


def test_bending_resistance_matches_hand_calc():
    # W_pl = 1.30e6 mm^3, f_y = 355 MPa, gamma_M0 = 1.0
    # M_c,Rd = 1.30e6 * 355 / 1.0 = 461.5e6 N*mm = 461.5 kN*m
    result = bending_resistance(
        plastic_modulus_mm3=1_300_000,
        yield_strength_mpa=355,
        gamma_m0=1.0,
        citation=CITATION,
    )
    assert result.capacity == pytest.approx(461.5, abs=0.1)
    assert result.unit == "kN*m"
    assert result.passed is None  # no demand supplied


def test_utilisation_and_pass():
    result = bending_resistance(
        plastic_modulus_mm3=1_300_000,
        yield_strength_mpa=355,
        gamma_m0=1.0,
        citation=CITATION,
        design_moment_knm=400.0,
    )
    assert result.passed is True
    assert result.utilisation == pytest.approx(400.0 / 461.5, rel=1e-3)


def test_invalid_gamma_raises():
    with pytest.raises(ValueError, match="gamma_m0"):
        bending_resistance(
            plastic_modulus_mm3=1_300_000,
            yield_strength_mpa=355,
            gamma_m0=0.0,
            citation=CITATION,
        )
