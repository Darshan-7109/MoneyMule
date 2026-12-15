import pytest

from moneymule.evidence.temporal import (
    extract_temporal_sequences,
)
from moneymule.evidence.transactions import (
    extract_account_transactions,
)


@pytest.fixture
def account_evidence():
    import pandas as pd

    transactions = pd.DataFrame(
        [
            {
                "transaction_id": "IN1",
                "sender": "X",
                "receiver": "A",
                "amount": "1000",
                "currency": "INR",
                "timestamp": "2026-01-01T10:00:00Z",
                "channel": "UPI",
                "transaction_type": "transfer",
            },
            {
                "transaction_id": "OUT1",
                "sender": "A",
                "receiver": "Y",
                "amount": "800",
                "currency": "INR",
                "timestamp": "2026-01-01T10:20:00Z",
                "channel": "UPI",
                "transaction_type": "transfer",
            },
            {
                "transaction_id": "OUT2",
                "sender": "A",
                "receiver": "Z",
                "amount": "100",
                "currency": "INR",
                "timestamp": "2026-01-01T12:00:00Z",
                "channel": "IMPS",
                "transaction_type": "transfer",
            },
        ]
    )

    return extract_account_transactions(transactions, "A")


def test_detects_temporally_proximate_pair(account_evidence):
    result = extract_temporal_sequences(account_evidence)

    assert len(result) == 1
    assert result[0].incoming_transaction_id == "IN1"
    assert result[0].outgoing_transaction_id == "OUT1"
    assert result[0].elapsed_minutes == 20


def test_respects_time_window(account_evidence):
    result = extract_temporal_sequences(
        account_evidence,
        window_minutes=10,
    )

    assert result == []


def test_empty_evidence_returns_empty():
    assert extract_temporal_sequences([]) == []


def test_rejects_nonpositive_window(account_evidence):
    with pytest.raises(ValueError, match="positive"):
        extract_temporal_sequences(account_evidence, window_minutes=0)


def test_rejects_multiple_accounts(account_evidence):
    from dataclasses import replace

    mixed = [
        account_evidence[0],
        replace(account_evidence[1], account_id="OTHER"),
    ]

    with pytest.raises(ValueError, match="single account"):
        extract_temporal_sequences(mixed)
