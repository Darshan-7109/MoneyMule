from decimal import Decimal, InvalidOperation

import networkx as nx
import pandas as pd

REQUIRED_COLUMNS = [
    "transaction_id",
    "sender_account",
    "receiver_account",
    "amount",
    "timestamp",
]


def build_transaction_graph(transactions: pd.DataFrame) -> nx.MultiDiGraph:
    """Build a directed graph preserving every individual transaction."""

    missing = set(REQUIRED_COLUMNS) - set(transactions.columns)

    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    graph = nx.MultiDiGraph()

    if transactions.empty:
        return graph

    if transactions["transaction_id"].duplicated().any():
        raise ValueError("Duplicate transaction IDs are not allowed")

    for _, row in transactions.iterrows():
        transaction_id = str(row["transaction_id"]).strip()
        sender = str(row["sender_account"]).strip()
        receiver = str(row["receiver_account"]).strip()

        if not transaction_id or transaction_id.lower() == "nan":
            raise ValueError("Transaction ID cannot be empty")

        if not sender or sender.lower() == "nan":
            raise ValueError("Sender account cannot be empty")

        if not receiver or receiver.lower() == "nan":
            raise ValueError("Receiver account cannot be empty")

        if sender == receiver:
            raise ValueError("Self-transfers are not allowed")

        try:
            amount = Decimal(str(row["amount"]))
        except (InvalidOperation, ValueError):
            raise ValueError("Transaction amount must be numeric") from None

        if not amount.is_finite() or amount <= 0:
            raise ValueError("Transaction amount must be positive and finite")

        timestamp = pd.to_datetime(row["timestamp"], utc=True, errors="coerce")

        if pd.isna(timestamp):
            raise ValueError("Invalid transaction timestamp")

        graph.add_edge(
            sender,
            receiver,
            key=transaction_id,
            transaction_id=transaction_id,
            amount=amount,
            timestamp=timestamp,
            currency=row.get("currency", "INR"),
            channel=row.get("channel", "OTHER"),
            transaction_type=row.get("transaction_type", "TRANSFER"),
        )

    return graph


def build_graph_features(graph: nx.MultiDiGraph) -> pd.DataFrame:
    """Extract account-level features from a transaction graph."""

    if not isinstance(graph, nx.MultiDiGraph):
        raise TypeError("Expected a NetworkX MultiDiGraph")

    if graph.number_of_nodes() == 0:
        return pd.DataFrame()

    simple_graph = nx.DiGraph()
    simple_graph.add_nodes_from(graph.nodes)

    for sender, receiver, data in graph.edges(data=True):
        if simple_graph.has_edge(sender, receiver):
            simple_graph[sender][receiver]["transaction_count"] += 1
        else:
            simple_graph.add_edge(
                sender,
                receiver,
                transaction_count=1,
            )

    pagerank = nx.pagerank(
        simple_graph,
        weight="transaction_count",
    )

    rows = []

    for account in graph.nodes:
        incoming = list(graph.in_edges(account, keys=True, data=True))
        outgoing = list(graph.out_edges(account, keys=True, data=True))

        incoming_volume = sum(
            (edge[3]["amount"] for edge in incoming),
            Decimal(0),
        )

        outgoing_volume = sum(
            (edge[3]["amount"] for edge in outgoing),
            Decimal(0),
        )

        incoming_counterparties = {edge[0] for edge in incoming}

        outgoing_counterparties = {edge[1] for edge in outgoing}

        rows.append(
            {
                "account": account,
                "in_degree": len(incoming),
                "out_degree": len(outgoing),
                "incoming_volume": incoming_volume,
                "outgoing_volume": outgoing_volume,
                "net_flow": incoming_volume - outgoing_volume,
                "unique_incoming_counterparties": len(incoming_counterparties),
                "unique_outgoing_counterparties": len(outgoing_counterparties),
                "unique_counterparties": len(
                    incoming_counterparties | outgoing_counterparties
                ),
                "pagerank": pagerank[account],
            }
        )

    return pd.DataFrame(rows).set_index("account").sort_index()
