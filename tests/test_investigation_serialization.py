
import json
from decimal import Decimal

import pytest

from moneymule.investigation.assessment import build_account_assessment
from moneymule.investigation.engine import run_investigation
from moneymule.investigation.serialization import (
    assessment_to_dict,
    assessment_to_json,
    to_jsonable,
)
from moneymule.synthetic import generate_synthetic_transactions


@pytest.fixture
def assessment():
    dataset = generate_synthetic_transactions()
    run = run_investigation(dataset.transactions)
    return build_account_assessment(run.accounts[0])


def test_assessment_to_dict_preserves_structure(assessment):
    result = assessment_to_dict(assessment)

    assert result["account_id"] == assessment.account_id
    assert "risk" in result
    assert "explanation" in result
    assert "evidence" in result


def test_nested_decimal_amounts_are_serialized_as_strings(assessment):
    result = assessment_to_dict(assessment)

    if assessment.evidence.transactions:
        original = assessment.evidence.transactions[0]
        serialized = result["evidence"]["transactions"][0]

        assert serialized["amount"] == str(original.amount)


def test_nested_timestamps_are_iso_formatted(assessment):
    result = assessment_to_dict(assessment)

    if assessment.evidence.transactions:
        original = assessment.evidence.transactions[0]
        serialized = result["evidence"]["transactions"][0]

        assert serialized["timestamp"] == original.timestamp.isoformat()


def test_assessment_to_json_round_trips(assessment):
    result = assessment_to_json(assessment)

    parsed = json.loads(result)

    assert parsed["account_id"] == assessment.account_id
    assert isinstance(parsed["evidence"]["transactions"], list)


def test_decimal_serializes_without_precision_loss():
    assert to_jsonable(Decimal("123456789.123456789")) == (
        "123456789.123456789"
    )


def test_non_finite_float_is_rejected():
    with pytest.raises(ValueError):
        to_jsonable(float("nan"))


def test_unsupported_types_are_rejected():
    with pytest.raises(TypeError):
        to_jsonable(object())


from moneymule.investigation.serialization import (
    investigation_run_to_dict,
    investigation_run_to_json,
)


def test_run_to_dict_contains_summary_and_accounts():
    dataset = generate_synthetic_transactions()
    run = run_investigation(dataset.transactions)

    result = investigation_run_to_dict(run)

    assert result["schema_version"] == "1.0"
    assert result["summary"]["total_accounts"] == len(run.accounts)
    assert len(result["accounts"]) == len(run.accounts)


def test_run_priority_counts_match_account_assessments():
    dataset = generate_synthetic_transactions()
    run = run_investigation(dataset.transactions)

    result = investigation_run_to_dict(run)

    assert sum(
        result["summary"]["priority_counts"].values()
    ) == len(run.accounts)


def test_run_to_json_round_trips():
    dataset = generate_synthetic_transactions()
    run = run_investigation(dataset.transactions)

    result = investigation_run_to_json(run)
    parsed = json.loads(result)

    assert parsed["summary"]["total_accounts"] == len(run.accounts)
    assert isinstance(parsed["accounts"], list)
