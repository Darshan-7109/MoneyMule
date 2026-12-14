from datetime import UTC, datetime
from decimal import Decimal

import pytest
from pydantic import ValidationError

from moneymule.schemas import Transaction


def valid_transaction():
    return {
        "transaction_id": "TX001",
        "sender_account": "ACC001",
        "receiver_account": "ACC002",
        "amount": Decimal("1500.50"),
        "currency": "inr",
        "timestamp": datetime.now(UTC),
        "channel": "UPI",
        "transaction_type": "TRANSFER",
    }


def test_valid_transaction():
    transaction = Transaction(**valid_transaction())

    assert transaction.amount == Decimal("1500.50")
    assert transaction.currency == "INR"


def test_rejects_non_positive_amount():
    data = valid_transaction()
    data["amount"] = Decimal(-100)

    with pytest.raises(ValidationError):
        Transaction(**data)


def test_rejects_same_sender_and_receiver():
    data = valid_transaction()
    data["receiver_account"] = data["sender_account"]

    with pytest.raises(ValidationError):
        Transaction(**data)


def test_rejects_naive_timestamp():
    data = valid_transaction()
    data["timestamp"] = datetime(2026, 12, 14, 10, 30)

    with pytest.raises(ValidationError):
        Transaction(**data)
