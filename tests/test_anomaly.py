import pandas as pd
import pytest

from moneymule.anomaly import detect_account_anomalies


def sample_transactions():
    return pd.DataFrame(
        [
            {
                "transaction_id": "T1",
                "sender_account": "A",
                "receiver_account": "B",
                "amount": 100,
                "timestamp": "2026-01-01T10:00:00Z",
                "currency": "INR",
                "channel": "upi",
                "transaction_type": "transfer",
            },
            {
                "transaction_id": "T2",
                "sender_account": "B",
                "receiver_account": "C",
                "amount": 90,
                "timestamp": "2026-01-01T10:10:00Z",
                "currency": "INR",
                "channel": "upi",
                "transaction_type": "transfer",
            },
            {
                "transaction_id": "T3",
                "sender_account": "D",
                "receiver_account": "B",
                "amount": 200,
                "timestamp": "2026-01-01T11:00:00Z",
                "currency": "INR",
                "channel": "upi",
                "transaction_type": "transfer",
            },
            {
                "transaction_id": "T4",
                "sender_account": "E",
                "receiver_account": "F",
                "amount": 150,
                "timestamp": "2026-01-01T12:00:00Z",
                "currency": "INR",
                "channel": "upi",
                "transaction_type": "transfer",
            },
        ]
    )


def test_anomaly_detection_returns_ranked_accounts():
    result = detect_account_anomalies(
        sample_transactions(),
        contamination=0.25,
    )

    scores = result.account_scores

    assert not scores.empty
    assert "account_id" in scores.columns
    assert "anomaly_score" in scores.columns
    assert "anomaly_rank" in scores.columns
    assert "is_anomaly" in scores.columns

    assert scores["anomaly_rank"].tolist() == list(range(1, len(scores) + 1))

    assert scores["anomaly_score"].is_monotonic_decreasing


def test_anomaly_detection_is_reproducible():
    transactions = sample_transactions()

    first = detect_account_anomalies(
        transactions,
        random_state=42,
    )

    second = detect_account_anomalies(
        transactions,
        random_state=42,
    )

    pd.testing.assert_frame_equal(
        first.account_scores,
        second.account_scores,
    )


@pytest.mark.parametrize("contamination", [0, -0.1, 0.6, 1])
def test_invalid_contamination_raises(contamination):
    with pytest.raises(ValueError):
        detect_account_anomalies(
            sample_transactions(),
            contamination=contamination,
        )
