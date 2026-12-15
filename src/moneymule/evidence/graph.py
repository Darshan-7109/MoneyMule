from dataclasses import dataclass
from decimal import Decimal

import pandas as pd

REQUIRED_COLUMNS = {
    "transaction_id",
    "sender",
    "receiver",
    "amount",
    "currency",
    "timestamp",
    "channel",
    "transaction_type",
}


@dataclass(frozen=True)
class GraphTransactionEvidence:
    transaction_id: str
    sender: str
    receiver: str
    amount: Decimal
    currency: str
    timestamp: pd.Timestamp


@dataclass(frozen=True)
class AccountGraphEvidence:
    account_id: str
    incoming_counterparties: tuple[str, ...]
    outgoing_counterparties: tuple[str, ...]
    incoming_transactions: tuple[GraphTransactionEvidence, ...]
    outgoing_transactions: tuple[GraphTransactionEvidence, ...]
    candidate_funnel: bool
    candidate_dispersal: bool
    candidate_intermediary: bool


def extract_account_graph_evidence(
    transactions: pd.DataFrame,
    account_id: str,
    min_counterparties: int = 3,
) -> AccountGraphEvidence:
    """Extract direct transaction-network evidence for an account."""

    if not isinstance(transactions, pd.DataFrame):
        raise TypeError("transactions must be a pandas DataFrame")

    missing_columns = REQUIRED_COLUMNS - set(transactions.columns)

    if missing_columns:
        raise ValueError(f"Missing required columns: {sorted(missing_columns)}")

    if not isinstance(account_id, str) or not account_id.strip():
        raise ValueError("account_id must be a non-empty string")

    if min_counterparties < 1:
        raise ValueError("min_counterparties must be at least 1")

    if transactions["transaction_id"].isna().any():
        raise ValueError("transaction_id cannot contain missing values")

    if transactions["transaction_id"].duplicated().any():
        raise ValueError("Duplicate transaction IDs detected")

    relevant = transactions.loc[
        (transactions["sender"] == account_id)
        | (transactions["receiver"] == account_id)
    ].copy()

    if relevant.empty:
        return AccountGraphEvidence(
            account_id=account_id,
            incoming_counterparties=(),
            outgoing_counterparties=(),
            incoming_transactions=(),
            outgoing_transactions=(),
            candidate_funnel=False,
            candidate_dispersal=False,
            candidate_intermediary=False,
        )

    if relevant[["sender", "receiver"]].isna().any().any():
        raise ValueError("Sender and receiver cannot be missing")

    if (relevant["sender"] == relevant["receiver"]).any():
        raise ValueError("Self-transactions are not allowed")

    relevant["timestamp"] = pd.to_datetime(
        relevant["timestamp"],
        utc=True,
        errors="raise",
    )

    relevant = relevant.sort_values(
        ["timestamp", "transaction_id"],
        kind="stable",
    )

    incoming = relevant.loc[relevant["receiver"] == account_id]
    outgoing = relevant.loc[relevant["sender"] == account_id]

    incoming_counterparties = tuple(sorted(incoming["sender"].astype(str).unique()))

    outgoing_counterparties = tuple(sorted(outgoing["receiver"].astype(str).unique()))

    def to_evidence(row):
        return GraphTransactionEvidence(
            transaction_id=str(row.transaction_id),
            sender=str(row.sender),
            receiver=str(row.receiver),
            amount=Decimal(str(row.amount)),
            currency=str(row.currency),
            timestamp=row.timestamp,
        )

    incoming_records = tuple(to_evidence(row) for row in incoming.itertuples())
    outgoing_records = tuple(to_evidence(row) for row in outgoing.itertuples())

    return AccountGraphEvidence(
        account_id=account_id,
        incoming_counterparties=incoming_counterparties,
        outgoing_counterparties=outgoing_counterparties,
        incoming_transactions=incoming_records,
        outgoing_transactions=outgoing_records,
        candidate_funnel=(len(incoming_counterparties) >= min_counterparties),
        candidate_dispersal=(len(outgoing_counterparties) >= min_counterparties),
        candidate_intermediary=bool(incoming_records and outgoing_records),
    )
