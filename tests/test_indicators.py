import pandas as pd

from moneymule.indicators import build_account_indicators


def sample_transactions():
    return pd.DataFrame(
        [
            {
                "transaction_id": "T1",
                "sender_account": "A",
                "receiver_account": "M",
                "amount": "100",
                "timestamp": "2026-01-01T10:00:00Z",
            },
            {
                "transaction_id": "T2",
                "sender_account": "B",
                "receiver_account": "M",
                "amount": "150",
                "timestamp": "2026-01-01T10:05:00Z",
            },
            {
                "transaction_id": "T3",
                "sender_account": "C",
                "receiver_account": "M",
                "amount": "200",
                "timestamp": "2026-01-01T10:10:00Z",
            },
            {
                "transaction_id": "T4",
                "sender_account": "M",
                "receiver_account": "D",
                "amount": "400",
                "timestamp": "2026-01-01T10:15:00Z",
            },
        ]
    )


def test_account_indicator_integration():
    result = build_account_indicators(sample_transactions())

    assert "funnel_candidate" in result.columns
    assert "rapid_pass_through_candidate" in result.columns
    assert "burst_and_drain_candidate" in result.columns
    assert "indicator_count" in result.columns
    assert "review_priority" in result.columns

    assert result.loc["M", "funnel_candidate"]
    assert result.loc["M", "rapid_pass_through_candidate"]
    assert result.loc["M", "burst_and_drain_candidate"]


def test_indicator_count():
    result = build_account_indicators(sample_transactions())

    assert result.loc["M", "indicator_count"] >= 3
    assert result.loc["M", "review_priority"] == "high"


def test_pattern_evidence_is_preserved():
    result = build_account_indicators(sample_transactions())

    evidence = result.loc["M", "pattern_evidence"]

    assert len(evidence) >= 3
    assert any(item["pattern"] == "funnel_candidate" for item in evidence)


def test_empty_transactions():
    columns = [
        "transaction_id",
        "sender_account",
        "receiver_account",
        "amount",
        "timestamp",
    ]

    result = build_account_indicators(pd.DataFrame(columns=columns))

    assert result.empty
