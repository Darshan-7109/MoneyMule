import numpy as np
import pandas as pd

REQUIRED_COLUMNS = {
    "transaction_id",
    "sender_account",
    "receiver_account",
    "amount",
    "timestamp",
}


def build_account_features(
    transactions: pd.DataFrame,
) -> pd.DataFrame:
    """Build account-level behavioral features from transactions."""

    missing = REQUIRED_COLUMNS - set(transactions.columns)

    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    if transactions.empty:
        return pd.DataFrame()

    df = transactions.copy()

    df["amount"] = pd.to_numeric(df["amount"], errors="raise")
    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        utc=True,
        format="ISO8601",
        errors="raise",
    )

    if (df["amount"] <= 0).any():
        raise ValueError("Transaction amounts must be positive")

    if (df["sender_account"] == df["receiver_account"]).any():
        raise ValueError("Self-transfers are not allowed")

    incoming = df[["receiver_account", "sender_account", "amount", "timestamp"]].copy()

    incoming.columns = [
        "account",
        "counterparty",
        "amount",
        "timestamp",
    ]

    incoming["direction"] = "incoming"

    outgoing = df[["sender_account", "receiver_account", "amount", "timestamp"]].copy()

    outgoing.columns = [
        "account",
        "counterparty",
        "amount",
        "timestamp",
    ]

    outgoing["direction"] = "outgoing"

    events = pd.concat(
        [incoming, outgoing],
        ignore_index=True,
    )

    grouped = events.groupby("account", sort=True)

    features = grouped.agg(
        transaction_count=("amount", "count"),
        unique_counterparties=("counterparty", "nunique"),
        total_volume=("amount", "sum"),
        average_amount=("amount", "mean"),
        maximum_amount=("amount", "max"),
        first_seen=("timestamp", "min"),
        last_seen=("timestamp", "max"),
    )

    incoming_features = (
        events[events["direction"] == "incoming"]
        .groupby("account")
        .agg(
            incoming_count=("amount", "count"),
            incoming_volume=("amount", "sum"),
            incoming_counterparties=("counterparty", "nunique"),
            average_incoming_amount=("amount", "mean"),
            maximum_incoming_amount=("amount", "max"),
        )
    )

    outgoing_features = (
        events[events["direction"] == "outgoing"]
        .groupby("account")
        .agg(
            outgoing_count=("amount", "count"),
            outgoing_volume=("amount", "sum"),
            outgoing_counterparties=("counterparty", "nunique"),
            average_outgoing_amount=("amount", "mean"),
            maximum_outgoing_amount=("amount", "max"),
        )
    )

    features = features.join(incoming_features).join(outgoing_features)

    count_columns = [
        "incoming_count",
        "outgoing_count",
        "incoming_counterparties",
        "outgoing_counterparties",
    ]

    volume_columns = [
        "incoming_volume",
        "outgoing_volume",
        "average_incoming_amount",
        "average_outgoing_amount",
        "maximum_incoming_amount",
        "maximum_outgoing_amount",
    ]

    features[count_columns] = features[count_columns].fillna(0)
    features[volume_columns] = features[volume_columns].fillna(0)

    features["net_flow"] = features["incoming_volume"] - features["outgoing_volume"]

    features["flow_through_ratio"] = features["outgoing_volume"] / features[
        "incoming_volume"
    ].replace(0, np.nan)

    features["flow_through_ratio"] = features["flow_through_ratio"].replace(
        [np.inf, -np.inf], np.nan
    )

    features["activity_span_hours"] = (
        features["last_seen"] - features["first_seen"]
    ).dt.total_seconds() / 3600

    features["transaction_velocity_per_hour"] = features[
        "transaction_count"
    ] / features["activity_span_hours"].clip(lower=1)

    features["counterparty_diversity_ratio"] = (
        features["unique_counterparties"] / features["transaction_count"]
    )

    return features.sort_index()
