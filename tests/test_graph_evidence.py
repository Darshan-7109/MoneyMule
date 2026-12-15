import pandas as pd
import pytest

from moneymule.evidence.graph import (
    extract_account_graph_evidence,
)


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
                "sender": "C",
                "receiver": "M",
                "amount": "300",
                "currency": "INR",
                "timestamp": "2026-01-01T10:10:00Z",
                "channel": "IMPS",
                "transaction_type": "transfer",
            },
            {
                "transaction_id": "T4",
                "sender": "M",
                "receiver": "X",
                "amount": "400",
                "currency": "INR",
                "timestamp": "2026-01-01T10:15:00Z",
                "channel": "UPI",
                "transaction_type": "transfer",
            },
            {
                "transaction_id": "T5",
                "sender": "M",
                "receiver": "Y",
                "amount": "500",
                "currency": "INR",
                "timestamp": "2026-01-01T10:20:00Z",
                "channel": "UPI",
                "transaction_type": "transfer",
            },
        ]
    )


def test_extracts_direct_neighbors(transactions):
    result = extract_account_graph_evidence(transactions, "M")

    assert result.incoming_counterparties == ("A", "B", "C")
    assert result.outgoing_counterparties == ("X", "Y")


def test_detects_candidate_funnel(transactions):
    result = extract_account_graph_evidence(transactions, "M")

    assert result.candidate_funnel is True


def test_detects_candidate_dispersal(transactions):
    result = extract_account_graph_evidence(
        transactions,
        "M",
        min_counterparties=2,
    )

    assert result.candidate_dispersal is True


def test_detects_intermediary_structure(transactions):
    result = extract_account_graph_evidence(transactions, "M")

    assert result.candidate_intermediary is True


def test_unknown_account_has_no_graph_evidence(transactions):
    result = extract_account_graph_evidence(transactions, "UNKNOWN")

    assert result.incoming_transactions == ()
    assert result.outgoing_transactions == ()
    assert result.candidate_intermediary is False


def test_rejects_duplicate_transaction_ids(transactions):
    transactions.loc[1, "transaction_id"] = "T1"

    with pytest.raises(ValueError, match="Duplicate transaction IDs"):
        extract_account_graph_evidence(transactions, "M")
