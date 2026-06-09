# pyright: basic
"""Deterministic calculation engine.

This is the *only* place numbers are produced. Unit arithmetic is done with
``pint`` and converted to plain floats at the boundary, so the rest of the
codebase stays strictly typed. ``pint``'s runtime types are loose, hence the
file-level ``# pyright: basic`` (see ADR-0001).
"""

from __future__ import annotations

import pint

from sisto.contracts.answer import CheckResult
from sisto.contracts.citation import ClauseRef

_ureg = pint.UnitRegistry()


def bending_resistance(
    *,
    plastic_modulus_mm3: float,
    yield_strength_mpa: float,
    gamma_m0: float,
    citation: ClauseRef,
    design_moment_knm: float | None = None,
) -> CheckResult:
    """Compute bending resistance M_c,Rd = W * f_y / gamma_M0 (EN 1993-1-1 §6.2.5).

    Args:
        plastic_modulus_mm3: Section modulus W (W_pl or W_el), in mm^3.
        yield_strength_mpa: Yield strength f_y, in N/mm^2 (MPa).
        gamma_m0: Partial factor for cross-section resistance (dimensionless).
        citation: The clause this equation is taken from.
        design_moment_knm: Optional design moment M_Ed (kN*m); if given, the
            utilisation and pass/fail are computed.

    Returns:
        A :class:`CheckResult` with capacity in kN*m and, if a demand was given,
        the utilisation ratio and pass/fail.
    """
    if gamma_m0 <= 0:
        raise ValueError("gamma_m0 must be positive")

    w = plastic_modulus_mm3 * _ureg("mm**3")
    f_y = yield_strength_mpa * _ureg("N/mm**2")
    m_rd = (w * f_y / gamma_m0).to("kN*m")
    capacity = float(m_rd.magnitude)

    utilisation: float | None = None
    passed: bool | None = None
    if design_moment_knm is not None:
        utilisation = design_moment_knm / capacity
        passed = utilisation <= 1.0

    return CheckResult(
        check_id="bending",
        name="Bending resistance (M_c,Rd)",
        capacity=capacity,
        unit="kN*m",
        demand=design_moment_knm,
        utilisation=utilisation,
        passed=passed,
        citation=citation,
    )
