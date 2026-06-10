"""The gold-case contract must reject every malformed-spec shape the template forbids."""

from pathlib import Path
from typing import Any

import pytest
import yaml
from evals.runner.gold import GoldValidationError, load_gold_cases

REPO_GOLD_DIR = Path(__file__).resolve().parent.parent / "evals" / "gold"


def make_case(**overrides: Any) -> dict[str, Any]:
    """A minimal valid gold case; override fields to break it."""
    case: dict[str, Any] = {
        "id": "valid-case",
        "status": "pending",
        "question": "What is the bending resistance of an S355 IPE 400?",
        "jurisdiction": ["EU"],
        "expected": {
            "limit_states": ["bending"],
            "must_cite": [{"standard": "EN 1993-1-1", "clause": "6.2.5"}],
            "numeric": [{"check": "bending", "value": 464.0, "unit": "kN*m", "tol": 2.0}],
            "must_flag_underspecified": False,
            "must_refuse": False,
        },
        "notes": "test case",
        "signed_off_by": "",
    }
    expected_overrides = overrides.pop("expected", {})
    case.update(overrides)
    if isinstance(case["expected"], dict):
        case["expected"].update(expected_overrides)
    return case


def write_case(directory: Path, case: dict[str, Any], filename: str | None = None) -> Path:
    path = directory / (filename or f"{case['id']}.gold.yaml")
    path.write_text(yaml.safe_dump(case))
    return path


def test_valid_pending_case_loads(tmp_path: Path) -> None:
    write_case(tmp_path, make_case())
    cases = load_gold_cases(tmp_path)
    assert len(cases) == 1
    assert cases[0].id == "valid-case"
    assert cases[0].expected.numeric[0].value == 464.0


def test_valid_ready_case_requires_and_accepts_signoff(tmp_path: Path) -> None:
    write_case(tmp_path, make_case(status="ready", signed_off_by="J. Doe — 2026-06-10"))
    cases = load_gold_cases(tmp_path)
    assert cases[0].status == "ready"


def test_template_file_is_skipped(tmp_path: Path) -> None:
    write_case(tmp_path, make_case(id="broken", status="nonsense"), "_TEMPLATE.gold.yaml")
    assert load_gold_cases(tmp_path) == []


def test_refuse_and_underspecified_are_mutually_exclusive(tmp_path: Path) -> None:
    case = make_case(
        expected={
            "limit_states": [],
            "must_cite": [],
            "numeric": [],
            "must_flag_underspecified": True,
            "must_refuse": True,
        }
    )
    write_case(tmp_path, case)
    with pytest.raises(GoldValidationError, match="mutually exclusive"):
        load_gold_cases(tmp_path)


def test_refusal_case_must_keep_expectations_empty(tmp_path: Path) -> None:
    case = make_case(expected={"must_refuse": True, "must_flag_underspecified": False})
    write_case(tmp_path, case)
    with pytest.raises(GoldValidationError, match="refusal case"):
        load_gold_cases(tmp_path)


def test_ready_without_signoff_rejected(tmp_path: Path) -> None:
    write_case(tmp_path, make_case(status="ready"))
    with pytest.raises(GoldValidationError, match="requires a non-empty signed_off_by"):
        load_gold_cases(tmp_path)


def test_pending_with_signoff_rejected(tmp_path: Path) -> None:
    write_case(tmp_path, make_case(signed_off_by="J. Doe — 2026-06-10"))
    with pytest.raises(GoldValidationError, match="must keep signed_off_by empty"):
        load_gold_cases(tmp_path)


def test_id_must_match_filename_stem(tmp_path: Path) -> None:
    write_case(tmp_path, make_case(), filename="other-name.gold.yaml")
    with pytest.raises(GoldValidationError, match="does not match filename stem"):
        load_gold_cases(tmp_path)


def test_unknown_status_rejected(tmp_path: Path) -> None:
    write_case(tmp_path, make_case(status="approved"))
    with pytest.raises(GoldValidationError, match="status"):
        load_gold_cases(tmp_path)


def test_negative_tolerance_rejected(tmp_path: Path) -> None:
    case = make_case(
        expected={"numeric": [{"check": "bending", "value": 1.0, "unit": "kN*m", "tol": -0.1}]}
    )
    write_case(tmp_path, case)
    with pytest.raises(GoldValidationError, match="tol"):
        load_gold_cases(tmp_path)


def test_typo_field_rejected(tmp_path: Path) -> None:
    case = make_case(expected={"must_flag_underspecifed": True})  # deliberate typo
    write_case(tmp_path, case)
    with pytest.raises(GoldValidationError, match="must_flag_underspecifed"):
        load_gold_cases(tmp_path)


def test_missing_must_refuse_defaults_false(tmp_path: Path) -> None:
    # Pre-template-update files (e.g. example-beam) omit must_refuse entirely.
    case = make_case()
    del case["expected"]["must_refuse"]
    write_case(tmp_path, case)
    assert load_gold_cases(tmp_path)[0].expected.must_refuse is False


def test_all_errors_reported_in_one_pass(tmp_path: Path) -> None:
    write_case(tmp_path, make_case(id="bad-status", status="approved"))
    write_case(tmp_path, make_case(id="bad-signoff", status="ready"))
    with pytest.raises(GoldValidationError) as excinfo:
        load_gold_cases(tmp_path)
    message = str(excinfo.value)
    assert "bad-status.gold.yaml" in message
    assert "bad-signoff.gold.yaml" in message


def test_repo_gold_directory_validates() -> None:
    """The committed gold corpus must always satisfy its own contract."""
    cases = load_gold_cases(REPO_GOLD_DIR)
    assert len(cases) >= 1
    assert all(c.status in ("pending", "ready") for c in cases)
