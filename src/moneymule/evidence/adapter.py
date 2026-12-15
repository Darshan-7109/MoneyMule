
import pandas as pd


def to_evidence_schema(transactions: pd.DataFrame) -> pd.DataFrame:
    """Adapt canonical transaction columns to the evidence module contract."""

    if not isinstance(transactions, pd.DataFrame):
        raise TypeError("transactions must be a pandas DataFrame")

    df = transactions.copy()

    canonical = {"sender_account", "receiver_account"}
    legacy = {"sender", "receiver"}

    if canonical.issubset(df.columns):
        df["sender"] = df["sender_account"]
        df["receiver"] = df["receiver_account"]
        return df

    if legacy.issubset(df.columns):
        return df

    raise ValueError(
        "Transactions must contain sender_account/receiver_account "
        "or sender/receiver columns."
    )
