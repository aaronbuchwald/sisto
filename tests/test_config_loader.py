"""Config loader: layered, most-specific-wins resolution with nested merge."""

from sisto.config import resolve_profile


def test_layers_merge_with_override_winning():
    system = {
        "profile_id": "system",
        "tenant": "acme",
        "codes": {"steel": {"standard": "EN 1993-1-1", "edition": "2005"}},
        "partial_factors": {"gamma_M0": 1.0},
        "deflection_limits": {"beams": "L/250"},
    }
    firm = {
        "profile_id": "firm-acme",
        "codes": {"steel": {"national_annex": "UK"}},  # merges into steel
        "deflection_limits": {"beams": "L/360"},  # overrides
    }

    profile = resolve_profile([system, firm])

    # nested merge preserved base keys and added the override
    assert profile.codes["steel"].standard == "EN 1993-1-1"
    assert profile.codes["steel"].edition == "2005"
    assert profile.codes["steel"].national_annex == "UK"
    # scalar override wins
    assert profile.deflection_limits["beams"] == "L/360"
    # most-specific profile_id wins
    assert profile.profile_id == "firm-acme"
    assert profile.tenant == "acme"
