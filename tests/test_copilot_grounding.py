
"""Tests for Analyst Copilot grounding validation."""

import pytest

from moneymule.investigation.copilot_grounding import (
    CopilotGroundingError,
    validate_copilot_response,
)
from moneymule.investigation.copilot_schemas import (
    CopilotFinding,
    CopilotResponse,
)


@pytest.fixture
def context():
    return {
        "account_id": "ACC-100",
        "transactions": [
            {"transaction_id": "TX-001"},
            {"transaction_id": "TX-002"},
        ],
    }


@pytest.fixture
def valid_response():
    return CopilotResponse(
        account_id="ACC-100",
        summary="Several transactions warrant further review.",
        findings=[
            CopilotFinding(
                title="Transaction pattern",
                explanation="The transactions show a pattern worth reviewing.",
                supporting_transaction_ids=["TX-001", "TX-002"],
                uncertainty="The pattern may have a legitimate explanation.",
            )
        ],
        alternative_explanations=["Normal account activity"],
        recommended_actions=["Review transaction context"],
        limitations=["Only supplied transaction records were analyzed"],
        requires_human_review=True,
    )


def test_valid_response_passes(context, valid_response):
    result = validate_copilot_response(valid_response, context)

    assert result is valid_response


def test_account_mismatch_is_rejected(context, valid_response):
    valid_response.account_id = "ACC-999"

    with pytest.raises(CopilotGroundingError, match="account_id"):
        validate_copilot_response(valid_response, context)


def test_unknown_transaction_id_is_rejected(context, valid_response):
    valid_response.findings[0].supporting_transaction_ids = ["TX-999"]

    with pytest.raises(CopilotGroundingError, match="transaction ID"):
        validate_copilot_response(valid_response, context)


def test_missing_account_id_in_context_is_rejected(valid_response):
    with pytest.raises(CopilotGroundingError, match="account_id"):
        validate_copilot_response(valid_response, {"transactions": []})

def test_transaction_ids_list_is_supported(valid_response):
    context = {
        "account_id": "ACC-100",
        "evidence": {
            "transaction_ids": ["TX-003", "TX-004"],
        },
    }

    valid_response.findings[0].supporting_transaction_ids = [
        "TX-003"
    ]

    result = validate_copilot_response(valid_response, context)

    assert result is valid_response


@pytest.mark.parametrize(
    "transaction_entry",
    [
        {"transaction_id": ""},
        {"transaction_ids": [""]},
        {"transaction_ids": ["   "]},
    ],
)
def test_empty_transaction_references_are_rejected(
    valid_response,
    transaction_entry,
):
    context = {
        "account_id": "ACC-100",
        "evidence": transaction_entry,
    }

    valid_response.findings[0].supporting_transaction_ids = [""]

    with pytest.raises(CopilotGroundingError, match="transaction ID"):
        validate_copilot_response(valid_response, context)
