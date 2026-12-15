import pandas as pd
import pytest

from moneymule.evidence.registry import build_account_evidence


@pytest.fixture
def transactions():
    return pd.DataFrame(
        [
            {
                "transaction_id": "T1",
                "sender": "A",
                "receiver": "M",
                "amount": "100",
                "currency": "INR",
                "timestamp": "2026-01-01T10:00:00Z",
                "channel": "UPI",
                "transaction_type": "transfer",
            },
            {
                "transaction_id": "T2",
                "sender": "B",
                "receiver": "M",
                "amount": "200",
                "currency": "INR",
                "timestamp": "2026-01-01T10:05:00Z",
                "channel": "UPI",
                "transaction_type": "transfer",
            },
            {
                "transaction_id": "T3",
                "sender": "M",
                "receiver": "C",
                "amount": "150",
                "currency": "INR",
                "timestamp": "2026-01-01T10:15:00Z",
                "channel": "IMPS",
                "transaction_type": "transfer",
            },
        ]
    )


def test_builds_account_evidence_package(transactions):
    package = build_account_evidence(transactions, "M")

    assert package.account_id == "M"
    assert len(package.transactions) == 3
    assert len(package.temporal_sequences) == 2
    assert package.graph_evidence.account_id == "M"


def test_preserves_transaction_ids(transactions):
    package = build_account_evidence(transactions, "M")

    ids = {item.transaction_id for item in package.transactions}

    assert ids == {"T1", "T2", "T3"}


def test_temporal_evidence_references_real_transactions(transactions):
    package = build_account_evidence(transactions, "M")

    transaction_ids = {item.transaction_id for item in package.transactions}

    for sequence in package.temporal_sequences:
        assert sequence.incoming_transaction_id in transaction_ids
        assert sequence.outgoing_transaction_id in transaction_ids


def test_unknown_account_has_empty_evidence(transactions):
    package = build_account_evidence(transactions, "UNKNOWN")

    assert package.transactions == ()
    assert package.temporal_sequences == ()
    assert package.graph_evidence.incoming_transactions == ()
    assert package.graph_evidence.outgoing_transactions == ()


def test_invalid_temporal_window_raises(transactions):
    with pytest.raises(ValueError, match="positive"):
        build_account_evidence(
            transactions,
            "M",
            temporal_window_minutes=0,
        )
