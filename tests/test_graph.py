import pandas as pd
import pytest

from moneymule.graph import (
    build_graph_features,
    build_transaction_graph,
)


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


def test_graph_preserves_individual_transactions():
    graph = build_transaction_graph(sample_transactions())

    assert isinstance(graph, type(build_transaction_graph(sample_transactions())))
    assert graph.number_of_nodes() == 3
    assert graph.number_of_edges() == 3


def test_graph_preserves_parallel_transactions():
    graph = build_transaction_graph(sample_transactions())

    assert graph.number_of_edges("A", "B") == 2
    assert graph["A"]["B"]["TX001"]["amount"] == 100
    assert graph["A"]["B"]["TX002"]["amount"] == 50


def test_graph_direction():
    graph = build_transaction_graph(sample_transactions())

    assert graph.has_edge("A", "B")
    assert not graph.has_edge("B", "A")


def test_account_graph_features():
    graph = build_transaction_graph(sample_transactions())
    features = build_graph_features(graph)

    assert features.loc["A", "out_degree"] == 2
    assert features.loc["A", "incoming_volume"] == 0
    assert features.loc["A", "outgoing_volume"] == 150

    assert features.loc["B", "in_degree"] == 2
    assert features.loc["B", "out_degree"] == 1
    assert features.loc["B", "incoming_volume"] == 150
    assert features.loc["B", "outgoing_volume"] == 120

    assert features.loc["C", "in_degree"] == 1
    assert features.loc["C", "incoming_volume"] == 120


def test_unique_counterparties():
    graph = build_transaction_graph(sample_transactions())
    features = build_graph_features(graph)

    assert features.loc["A", "unique_counterparties"] == 1
    assert features.loc["B", "unique_counterparties"] == 2


def test_duplicate_transaction_ids():
    transactions = sample_transactions()
    transactions.loc[1, "transaction_id"] = "TX001"

    with pytest.raises(ValueError, match="Duplicate transaction IDs"):
        build_transaction_graph(transactions)


def test_self_transfer_rejected():
    transactions = sample_transactions()
    transactions.loc[0, "receiver_account"] = "A"

    with pytest.raises(ValueError, match="Self-transfers"):
        build_transaction_graph(transactions)


def test_invalid_amount_rejected():
    transactions = sample_transactions()
    transactions.loc[0, "amount"] = "-10"

    with pytest.raises(ValueError, match="positive and finite"):
        build_transaction_graph(transactions)


def test_empty_graph():
    transactions = sample_transactions().iloc[0:0]

    graph = build_transaction_graph(transactions)
    features = build_graph_features(graph)

    assert graph.number_of_nodes() == 0
    assert features.empty
