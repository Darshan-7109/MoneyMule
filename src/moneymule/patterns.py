from dataclasses import dataclass
from datetime import timedelta

import networkx as nx
import pandas as pd

REQUIRED_COLUMNS = {
    "transaction_id",
    "sender_account",
    "receiver_account",
    "amount",
    "timestamp",
}


@dataclass(frozen=True)
class PatternFinding:
    pattern: str
    account: str
    evidence: dict


def _prepare_transactions(transactions: pd.DataFrame) -> pd.DataFrame:
    missing = REQUIRED_COLUMNS - set(transactions.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    df = transactions.copy()

    if df.empty:
        return df

    if df["transaction_id"].duplicated().any():
        raise ValueError("Duplicate transaction IDs")

    if df[["sender_account", "receiver_account"]].isna().any().any():
        raise ValueError("Account identifiers cannot be missing")

    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True, errors="coerce")

    if df["timestamp"].isna().any():
        raise ValueError("Invalid timestamps")

    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")

    if df["amount"].isna().any() or (df["amount"] <= 0).any():
        raise ValueError("Amounts must be positive and numeric")

    if (df["sender_account"] == df["receiver_account"]).any():
        raise ValueError("Self-transfers are not allowed")

    return df.sort_values("timestamp").reset_index(drop=True)


def detect_funnels(
    transactions: pd.DataFrame,
    min_sources: int = 3,
) -> list[PatternFinding]:
    """Find accounts receiving transfers from multiple distinct accounts."""

    if min_sources < 2:
        raise ValueError("min_sources must be at least 2")

    df = _prepare_transactions(transactions)
    findings = []

    for account, group in df.groupby("receiver_account"):
        sources = group["sender_account"].unique()

        if len(sources) >= min_sources:
            findings.append(
                PatternFinding(
                    pattern="funnel_candidate",
                    account=account,
                    evidence={
                        "distinct_sources": len(sources),
                        "source_accounts": sorted(sources.tolist()),
                        "incoming_transaction_count": len(group),
                        "incoming_volume": float(group["amount"].sum()),
                        "transaction_ids": group["transaction_id"].tolist(),
                    },
                )
            )

    return findings


def detect_passthrough_candidates(
    transactions: pd.DataFrame,
    window_minutes: int = 60,
) -> list[PatternFinding]:
    """Find accounts with outflows following inflows within a time window."""

    if window_minutes <= 0:
        raise ValueError("window_minutes must be positive")

    df = _prepare_transactions(transactions)
    findings = []

    window = timedelta(minutes=window_minutes)

    accounts = set(df["sender_account"]) | set(df["receiver_account"])

    for account in accounts:
        incoming = df[df["receiver_account"] == account]
        outgoing = df[df["sender_account"] == account]

        matched_outflows = []
        matched_inflows = set()

        for _, outflow in outgoing.iterrows():
            prior = incoming[
                (incoming["timestamp"] <= outflow["timestamp"])
                & (incoming["timestamp"] >= outflow["timestamp"] - window)
            ]

            if not prior.empty:
                matched_outflows.append(outflow["transaction_id"])
                matched_inflows.update(prior["transaction_id"].tolist())

        if matched_outflows:
            findings.append(
                PatternFinding(
                    pattern="passthrough_candidate",
                    account=account,
                    evidence={
                        "prior_inflow_count": len(matched_inflows),
                        "subsequent_outflow_count": len(matched_outflows),
                        "inflow_transaction_ids": sorted(matched_inflows),
                        "outflow_transaction_ids": matched_outflows,
                        "window_minutes": window_minutes,
                    },
                )
            )

    return findings


def detect_burst_and_drain_candidates(
    transactions: pd.DataFrame,
    min_sources: int = 3,
    window_minutes: int = 60,
) -> list[PatternFinding]:
    """Find concentrated multi-source inflows followed by an outflow."""

    if min_sources < 2:
        raise ValueError("min_sources must be at least 2")

    if window_minutes <= 0:
        raise ValueError("window_minutes must be positive")

    df = _prepare_transactions(transactions)
    findings = []
    window = timedelta(minutes=window_minutes)

    accounts = set(df["sender_account"]) | set(df["receiver_account"])

    for account in accounts:
        incoming = df[df["receiver_account"] == account]
        outgoing = df[df["sender_account"] == account]

        for _, outflow in outgoing.iterrows():
            prior = incoming[
                (incoming["timestamp"] <= outflow["timestamp"])
                & (incoming["timestamp"] >= outflow["timestamp"] - window)
            ]

            sources = prior["sender_account"].unique()

            if len(sources) >= min_sources:
                findings.append(
                    PatternFinding(
                        pattern="burst_and_drain_candidate",
                        account=account,
                        evidence={
                            "distinct_incoming_sources": len(sources),
                            "source_accounts": sorted(sources.tolist()),
                            "outflow_transaction_id": outflow["transaction_id"],
                            "prior_inflow_transaction_ids": (
                                prior["transaction_id"].tolist()
                            ),
                            "prior_inflow_volume": float(prior["amount"].sum()),
                            "outflow_amount": float(outflow["amount"]),
                            "window_minutes": window_minutes,
                        },
                    )
                )

    return findings


def find_transaction_paths(
    graph: nx.DiGraph,
    source: str,
    target: str,
    max_hops: int = 4,
) -> list[list[str]]:
    """Enumerate simple directed account paths up to max_hops."""

    if max_hops < 1:
        raise ValueError("max_hops must be at least 1")

    if source not in graph or target not in graph:
        return []

    return list(
        nx.all_simple_paths(
            graph,
            source=source,
            target=target,
            cutoff=max_hops,
        )
    )
