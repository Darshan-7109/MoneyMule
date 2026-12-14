from collections import Counter
from pathlib import Path
from typing import Any

import pandas as pd
from pydantic import ValidationError

from moneymule.schemas import Transaction

REQUIRED_COLUMNS = {
    "transaction_id",
    "sender_account",
    "receiver_account",
    "amount",
    "currency",
    "timestamp",
    "channel",
    "transaction_type",
}


class IngestionResult:
    """Contains validated transactions and rejected input records."""

    def __init__(
        self,
        valid_transactions: list[Transaction],
        rejected_records: list[dict[str, Any]],
        total_records: int,
    ):
        self.valid_transactions = valid_transactions
        self.rejected_records = rejected_records
        self.total_records = total_records

    @property
    def accepted_count(self) -> int:
        return len(self.valid_transactions)

    @property
    def rejected_count(self) -> int:
        return len(self.rejected_records)

    def summary(self) -> dict[str, int]:
        return {
            "total_records": self.total_records,
            "accepted": self.accepted_count,
            "rejected": self.rejected_count,
        }


def load_transactions_csv(file_path: str | Path) -> pd.DataFrame:
    """Load transaction records from a CSV file."""

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"Transaction file not found: {path}")

    if not path.is_file():
        raise ValueError(f"Expected a file, received: {path}")

    return pd.read_csv(path, dtype=str)


def validate_transactions(
    dataframe: pd.DataFrame,
) -> IngestionResult:
    """Validate transaction rows and reject duplicates."""

    missing_columns = REQUIRED_COLUMNS - set(dataframe.columns)

    if missing_columns:
        raise ValueError(f"Missing required columns: {sorted(missing_columns)}")

    valid_transactions: list[Transaction] = []
    rejected_records: list[dict[str, Any]] = []

    seen_ids: set[str] = set()
    id_counts = Counter(dataframe["transaction_id"].dropna().astype(str))

    for index, row in dataframe.iterrows():
        record = row.to_dict()
        transaction_id = record.get("transaction_id")

        if pd.isna(transaction_id) or not str(transaction_id).strip():
            rejected_records.append(
                {
                    "row_number": index + 2,
                    "transaction_id": None,
                    "reason": "Missing transaction ID",
                    "record": record,
                }
            )
            continue

        transaction_id = str(transaction_id).strip()

        if transaction_id in seen_ids:
            rejected_records.append(
                {
                    "row_number": index + 2,
                    "transaction_id": transaction_id,
                    "reason": "Duplicate transaction ID",
                    "record": record,
                }
            )
            continue

        seen_ids.add(transaction_id)

        if id_counts[transaction_id] > 1:
            rejected_records.append(
                {
                    "row_number": index + 2,
                    "transaction_id": transaction_id,
                    "reason": "Transaction ID occurs multiple times",
                    "record": record,
                }
            )
            continue

        try:
            transaction = Transaction(**record)
            valid_transactions.append(transaction)

        except ValidationError as exc:
            rejected_records.append(
                {
                    "row_number": index + 2,
                    "transaction_id": transaction_id,
                    "reason": "Schema validation failed",
                    "errors": exc.errors(include_url=False),
                    "record": record,
                }
            )

    return IngestionResult(
        valid_transactions=valid_transactions,
        rejected_records=rejected_records,
        total_records=len(dataframe),
    )


def ingest_transactions_csv(
    file_path: str | Path,
) -> IngestionResult:
    """Load and validate transactions from a CSV file."""

    dataframe = load_transactions_csv(file_path)
    return validate_transactions(dataframe)
