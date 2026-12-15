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
class TransactionEvidence:
    transaction_id: str
    account_id: str
    direction: str
    counterparty: str
    amount: Decimal
    currency: str
    timestamp: pd.Timestamp
    channel: str
    transaction_type: str


def extract_account_transactions(
    transactions: pd.DataFrame,
    account_id: str,
) -> list[TransactionEvidence]:
    """Extract chronologically ordered transaction evidence for an account."""

    if not isinstance(transactions, pd.DataFrame):
        raise TypeError("transactions must be a pandas DataFrame")

    missing_columns = REQUIRED_COLUMNS - set(transactions.columns)

    if missing_columns:
        raise ValueError(f"Missing required columns: {sorted(missing_columns)}")

    if not isinstance(account_id, str) or not account_id.strip():
        raise ValueError("account_id must be a non-empty string")

    if transactions["transaction_id"].isna().any():
        raise ValueError("transaction_id cannot contain missing values")

    if transactions["transaction_id"].duplicated().any():
        raise ValueError("Duplicate transaction IDs detected")

    account_transactions = transactions.loc[
        (transactions["sender"] == account_id)
        | (transactions["receiver"] == account_id)
    ].copy()

    if account_transactions.empty:
        return []

    if account_transactions[["sender", "receiver"]].isna().any().any():
        raise ValueError("Sender and receiver cannot be missing")

    if (account_transactions["sender"] == account_transactions["receiver"]).any():
        raise ValueError("Self-transactions are not allowed")

    account_transactions["timestamp"] = pd.to_datetime(
        account_transactions["timestamp"],
        utc=True,
        errors="raise",
    )

    account_transactions = account_transactions.sort_values(
        ["timestamp", "transaction_id"],
        kind="stable",
    )

    evidence = []

    for row in account_transactions.itertuples(index=False):
        direction = "outgoing" if row.sender == account_id else "incoming"

        counterparty = row.receiver if direction == "outgoing" else row.sender

        evidence.append(
            TransactionEvidence(
                transaction_id=str(row.transaction_id),
                account_id=account_id,
                direction=direction,
                counterparty=str(counterparty),
                amount=Decimal(str(row.amount)),
                currency=str(row.currency),
                timestamp=row.timestamp,
                channel=str(row.channel),
                transaction_type=str(row.transaction_type),
            )
        )

    return evidence
