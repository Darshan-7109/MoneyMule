import pandas as pd
import pytest

from moneymule.temporal import build_temporal_features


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


def test_max_transactions_in_hour():
    features = build_temporal_features(sample_transactions())

    assert features.loc["A", "max_transactions_1h"] == 2
    assert features.loc["B", "max_transactions_1h"] == 3


def test_rapid_outflow_detection():
    features = build_temporal_features(sample_transactions())

    assert features.loc["B", "rapid_outflow_count"] == 1
    assert features.loc[
        "B",
        "median_inflow_to_outflow_minutes",
    ] == pytest.approx(5)


def test_no_prior_inflow():
    features = build_temporal_features(sample_transactions())

    assert features.loc["A", "rapid_outflow_count"] == 0
    assert pd.isna(
        features.loc[
            "A",
            "median_inflow_to_outflow_minutes",
        ]
    )


def test_burst_event_count():
    features = build_temporal_features(
        sample_transactions(),
        burst_threshold=3,
    )

    assert features.loc["B", "burst_event_count_1h"] == 1


def test_invalid_burst_threshold():
    with pytest.raises(ValueError, match="at least 2"):
        build_temporal_features(
            sample_transactions(),
            burst_threshold=1,
        )


def test_empty_input():
    columns = [
        "transaction_id",
        "sender_account",
        "receiver_account",
        "amount",
        "timestamp",
    ]

    result = build_temporal_features(pd.DataFrame(columns=columns))

    assert result.empty
