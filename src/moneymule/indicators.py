import pandas as pd

from moneymule.features import build_account_features
from moneymule.graph import build_graph_features, build_transaction_graph
from moneymule.patterns import (
    detect_burst_and_drain_candidates,
    detect_funnels,
    detect_passthrough_candidates,
)
from moneymule.temporal import build_temporal_features


def build_account_indicators(
    transactions: pd.DataFrame,
    funnel_min_sources: int = 3,
    pass_through_window_minutes: int = 60,
    burst_window_minutes: int = 60,
    burst_min_sources: int = 3,
    burst_threshold: int = 5,
) -> pd.DataFrame:
    """
    Combine behavioral, temporal, graph and structural indicators.

    The resulting priority is a heuristic triage aid, not a probability
    of financial crime or a determination that an account is a mule.
    """

    if transactions.empty:
        return pd.DataFrame()

    behavioral = build_account_features(transactions)
    temporal = build_temporal_features(
        transactions,
        burst_threshold=burst_threshold,
    )

    graph = build_transaction_graph(transactions)
    graph_features = build_graph_features(graph)

    result = behavioral.join(
        temporal,
        how="outer",
        suffixes=("", "_temporal"),
    )

    result = result.join(
        graph_features,
        how="outer",
        suffixes=("", "_graph"),
    )
    funnel_findings = detect_funnels(
        transactions,
        min_sources=funnel_min_sources,
    )

    passthrough_findings = detect_passthrough_candidates(
        transactions,
        window_minutes=pass_through_window_minutes,
    )

    burst_drain_findings = detect_burst_and_drain_candidates(
        transactions,
        min_sources=burst_min_sources,
        window_minutes=burst_window_minutes,
    )

    funnel_accounts = {f.account for f in funnel_findings}
    passthrough_accounts = {f.account for f in passthrough_findings}
    burst_drain_accounts = {f.account for f in burst_drain_findings}

    result["funnel_candidate"] = result.index.isin(funnel_accounts)
    result["rapid_pass_through_candidate"] = result.index.isin(passthrough_accounts)
    result["burst_and_drain_candidate"] = result.index.isin(burst_drain_accounts)

    result["temporal_burst_indicator"] = result["burst_event_count_1h"].fillna(0) > 0

    indicator_columns = [
        "funnel_candidate",
        "rapid_pass_through_candidate",
        "burst_and_drain_candidate",
        "temporal_burst_indicator",
    ]

    result["indicator_count"] = result[indicator_columns].sum(axis=1)

    result["indicator_names"] = result.apply(
        lambda row: [column for column in indicator_columns if bool(row[column])],
        axis=1,
    )

    result["review_priority"] = result["indicator_count"].map(
        lambda count: (
            "high"
            if count >= 3
            else "medium"
            if count == 2
            else "low"
            if count == 1
            else "no_current_indicators"
        )
    )

    evidence = {}

    for finding in funnel_findings + passthrough_findings + burst_drain_findings:
        evidence.setdefault(finding.account, []).append(
            {
                "pattern": finding.pattern,
                "evidence": finding.evidence,
            }
        )

    result["pattern_evidence"] = [evidence.get(account, []) for account in result.index]

    return result.sort_values(
        ["indicator_count"],
        ascending=False,
    )
