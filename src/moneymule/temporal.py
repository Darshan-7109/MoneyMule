import pandas as pd

REQUIRED_COLUMNS = {
    "transaction_id",
    "sender_account",
    "receiver_account",
    "amount",
    "timestamp",
}


def build_temporal_features(
    transactions: pd.DataFrame,
    burst_threshold: int = 5,
    rapid_outflow_window_minutes: int = 60,
) -> pd.DataFrame:
    """
    Compute account-level temporal activity indicators.

    Rapid outflow is a temporal association heuristic:
    an outgoing transaction occurring shortly after a prior inflow.
    It does not establish that the same funds were transferred.
    """

    missing = REQUIRED_COLUMNS - set(transactions.columns)

    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    if burst_threshold < 2:
        raise ValueError("burst_threshold must be at least 2")

    if rapid_outflow_window_minutes <= 0:
        raise ValueError("rapid_outflow_window_minutes must be positive")

    if transactions.empty:
        return pd.DataFrame()

    df = transactions.copy()

    df["amount"] = pd.to_numeric(df["amount"], errors="raise")
    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        utc=True,
        errors="raise",
    )

    if (df["amount"] <= 0).any():
        raise ValueError("Transaction amounts must be positive")

    if (df["sender_account"] == df["receiver_account"]).any():
        raise ValueError("Self-transfers are not allowed")

    incoming = df[["receiver_account", "amount", "timestamp"]].copy()

    incoming.columns = ["account", "amount", "timestamp"]
    incoming["direction"] = "incoming"

    outgoing = df[["sender_account", "amount", "timestamp"]].copy()

    outgoing.columns = ["account", "amount", "timestamp"]
    outgoing["direction"] = "outgoing"

    events = pd.concat(
        [incoming, outgoing],
        ignore_index=True,
    )

    events = events.sort_values(
        ["account", "timestamp"],
        kind="stable",
    )

    results = []

    for account, account_events in events.groupby("account", sort=True):
        account_events = account_events.sort_values(
            "timestamp",
            kind="stable",
        )

        time_indexed = account_events.set_index("timestamp")

        hourly_count = (
            time_indexed["amount"]
            .rolling(
                "1h",
                closed="both",
            )
            .count()
        )

        daily_count = (
            time_indexed["amount"]
            .rolling(
                "24h",
                closed="both",
            )
            .count()
        )

        hourly_volume = (
            time_indexed["amount"]
            .rolling(
                "1h",
                closed="both",
            )
            .sum()
        )

        daily_volume = (
            time_indexed["amount"]
            .rolling(
                "24h",
                closed="both",
            )
            .sum()
        )

        burst_event_count = int((hourly_count >= burst_threshold).sum())

        incoming_events = account_events[account_events["direction"] == "incoming"]

        outgoing_events = account_events[account_events["direction"] == "outgoing"]

        inflow_times = incoming_events["timestamp"].sort_values()

        rapid_outflow_latencies = []

        for outgoing_time in outgoing_events["timestamp"]:
            prior_inflows = inflow_times[inflow_times < outgoing_time]

            if prior_inflows.empty:
                continue

            latest_prior_inflow = prior_inflows.iloc[-1]

            latency_minutes = (outgoing_time - latest_prior_inflow).total_seconds() / 60

            if latency_minutes <= rapid_outflow_window_minutes:
                rapid_outflow_latencies.append(latency_minutes)

        results.append(
            {
                "account": account,
                "max_transactions_1h": int(hourly_count.max()),
                "max_transactions_24h": int(daily_count.max()),
                "max_volume_1h": float(hourly_volume.max()),
                "max_volume_24h": float(daily_volume.max()),
                "burst_event_count_1h": burst_event_count,
                "rapid_outflow_count": len(rapid_outflow_latencies),
                "median_inflow_to_outflow_minutes": (
                    float(pd.Series(rapid_outflow_latencies).median())
                    if rapid_outflow_latencies
                    else None
                ),
            }
        )

    return pd.DataFrame(results).set_index("account").sort_index()
