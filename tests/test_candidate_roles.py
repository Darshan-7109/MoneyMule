import pandas as pd
import pytest

from moneymule.evidence.registry import build_account_evidence
from moneymule.investigation.roles import analyze_candidate_roles


@pytest.fixture
def transactions():
    rows = []

    for i in range(3):
        rows.append(
            {
                "transaction_id": f"IN{i}",
                "sender": f"S{i}",
                "receiver": "M",
                "amount": "100",
                "currency": "INR",
                "timestamp": f"2026-01-01T10:0{i}:00Z",
                "channel": "UPI",
                "transaction_type": "transfer",
            }
        )

    rows.append(
        {
            "transaction_id": "OUT1",
            "sender": "M",
            "receiver": "R1",
            "amount": "250",
            "currency": "INR",
            "timestamp": "2026-01-01T10:10:00Z",
            "channel": "UPI",
            "transaction_type": "transfer",
        }
    )

    return pd.DataFrame(rows)


def test_detects_funnel_candidate(transactions):
    package = build_account_evidence(transactions, "M")
    roles = analyze_candidate_roles(package)

    names = {role.role for role in roles}

    assert "funnel_recipient_candidate" in names


def test_detects_pass_through_candidate(transactions):
    package = build_account_evidence(transactions, "M")
    roles = analyze_candidate_roles(package)

    names = {role.role for role in roles}

    assert "pass_through_candidate" in names


def test_role_has_transaction_evidence(transactions):
    package = build_account_evidence(transactions, "M")
    roles = analyze_candidate_roles(package)

    funnel = next(role for role in roles if role.role == "funnel_recipient_candidate")

    assert set(funnel.supporting_transaction_ids) == {
        "IN0",
        "IN1",
        "IN2",
    }


def test_unknown_account_has_no_roles(transactions):
    package = build_account_evidence(transactions, "UNKNOWN")
    roles = analyze_candidate_roles(package)

    assert roles == []


def test_invalid_threshold_raises(transactions):
    package = build_account_evidence(transactions, "M")

    with pytest.raises(ValueError, match="at least 1"):
        analyze_candidate_roles(package, min_counterparties=0)
