import networkx as nx
import pandas as pd
import pytest

from moneymule.patterns import (
    detect_burst_and_drain_candidates,
    detect_funnels,
    detect_passthrough_candidates,
    find_transaction_paths,
)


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


def test_funnel_detection():
    findings = detect_funnels(sample_transactions(), min_sources=3)

    assert len(findings) == 1
    assert findings[0].account == "M"
    assert findings[0].evidence["distinct_sources"] == 3


def test_passthrough_detection():
    findings = detect_passthrough_candidates(sample_transactions())

    accounts = {finding.account for finding in findings}
    assert "M" in accounts


def test_burst_and_drain_detection():
    findings = detect_burst_and_drain_candidates(
        sample_transactions(),
        min_sources=3,
    )

    assert len(findings) == 1
    assert findings[0].account == "M"
    assert findings[0].pattern == "burst_and_drain_candidate"


def test_no_funnel():
    df = sample_transactions()
    df = df[df["receiver_account"] != "M"]

    findings = detect_funnels(df, min_sources=3)

    assert findings == []


def test_invalid_window():
    with pytest.raises(ValueError, match="positive"):
        detect_passthrough_candidates(
            sample_transactions(),
            window_minutes=0,
        )


def test_transaction_paths():
    graph = nx.DiGraph()
    graph.add_edges_from(
        [
            ("A", "B"),
            ("B", "C"),
            ("A", "D"),
            ("D", "C"),
        ]
    )

    paths = find_transaction_paths(graph, "A", "C", max_hops=3)

    assert ["A", "B", "C"] in paths
    assert ["A", "D", "C"] in paths


def test_missing_path_nodes():
    graph = nx.DiGraph()
    graph.add_edge("A", "B")

    assert find_transaction_paths(graph, "A", "Z") == []
