from decimal import Decimal

import pandas as pd
import pytest

from moneymule.evidence.transactions import (
    extract_account_transactions,
)


@pytest.fixture
def transactions():
    return pd.DataFrame(
        [
            {
                "transaction_id": "TX003",
                "sender": "B",
                "receiver": "A",
                "amount": "200",
                "currency": "INR",
                "timestamp": "2026-01-01T10:20:00Z",
                "channel": "UPI",
                "transaction_type": "transfer",
            },
            {
                "transaction_id": "TX001",
                "sender": "A",
                "receiver": "C",
                "amount": "100",
                "currency": "INR",
                "timestamp": "2026-01-01T10:00:00Z",
                "channel": "UPI",
                "transaction_type": "transfer",
            },
            {
                "transaction_id": "TX002",
                "sender": "D",
                "receiver": "A",
                "amount": "150",
                "currency": "INR",
                "timestamp": "2026-01-01T10:10:00Z",
                "channel": "IMPS",
                "transaction_type": "transfer",
            },
        ]
    )


def test_extracts_incoming_and_outgoing(transactions):
    result = extract_account_transactions(transactions, "A")

    assert len(result) == 3
    assert {item.direction for item in result} == {
        "incoming",
        "outgoing",
    }


def test_chronological_order(transactions):
    result = extract_account_transactions(transactions, "A")

    assert [item.transaction_id for item in result] == [
        "TX001",
        "TX002",
        "TX003",
    ]


def test_counterparty_and_direction(transactions):
    result = extract_account_transactions(transactions, "A")

    first = result[0]

    assert first.direction == "outgoing"
    assert first.counterparty == "C"


def test_amount_preserved_as_decimal(transactions):
    result = extract_account_transactions(transactions, "A")

    assert result[0].amount == Decimal(100)


def test_unknown_account_returns_empty(transactions):
    result = extract_account_transactions(transactions, "UNKNOWN")

    assert result == []


def test_missing_columns_raise_error(transactions):
    transactions = transactions.drop(columns=["currency"])

    with pytest.raises(ValueError, match="Missing required columns"):
        extract_account_transactions(transactions, "A")


def test_duplicate_transaction_ids_raise_error(transactions):
    transactions.loc[1, "transaction_id"] = "TX003"

    with pytest.raises(ValueError, match="Duplicate transaction IDs"):
        extract_account_transactions(transactions, "A")
