import pandas as pd
import pytest

from moneymule.features import build_account_features


def sample_transactions():
    return pd.DataFrame(
        [
            {
                "transaction_id": "TX001",
                "sender_account": "A",
                "receiver_account": "B",
                "amount": "100",
                "timestamp": "2026-01-01T10:00:00Z",
            },
            {
                "transaction_id": "TX002",
                "sender_account": "A",
                "receiver_account": "B",
                "amount": "50",
                "timestamp": "2026-01-01T10:10:00Z",
            },
            {
                "transaction_id": "TX003",
                "sender_account": "B",
                "receiver_account": "C",
                "amount": "120",
                "timestamp": "2026-01-01T10:15:00Z",
            },
        ]
    )


def test_account_features():
    features = build_account_features(sample_transactions())

    account_a = features.loc["A"]

    assert account_a["outgoing_count"] == 2
    assert account_a["outgoing_volume"] == 150
    assert account_a["incoming_count"] == 0


def test_flow_through_ratio():
    features = build_account_features(sample_transactions())

    account_b = features.loc["B"]

    assert account_b["incoming_volume"] == 150
    assert account_b["outgoing_volume"] == 120
    assert account_b["flow_through_ratio"] == pytest.approx(0.8)


def test_empty_dataframe():
    df = pd.DataFrame(
        columns=[
            "transaction_id",
            "sender_account",
            "receiver_account",
            "amount",
            "timestamp",
        ]
    )

    assert build_account_features(df).empty


def test_missing_columns():
    df = pd.DataFrame({"transaction_id": ["TX001"]})

    with pytest.raises(ValueError, match="Missing required columns"):
        build_account_features(df)


def test_invalid_amount():
    df = sample_transactions()
    df.loc[0, "amount"] = "-100"

    with pytest.raises(ValueError, match="positive"):
        build_account_features(df)
