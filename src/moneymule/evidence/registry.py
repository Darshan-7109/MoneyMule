from dataclasses import dataclass

import pandas as pd

from moneymule.evidence.adapter import to_evidence_schema
from moneymule.evidence.graph import (
    AccountGraphEvidence,
    extract_account_graph_evidence,
)
from moneymule.evidence.temporal import (
    TemporalEvidence,
    extract_temporal_sequences,
)
from moneymule.evidence.transactions import (
    TransactionEvidence,
    extract_account_transactions,
)


@dataclass(frozen=True)
class AccountEvidencePackage:
    account_id: str
    transactions: tuple[TransactionEvidence, ...]
    temporal_sequences: tuple[TemporalEvidence, ...]
    graph_evidence: AccountGraphEvidence


def build_account_evidence(
    transactions: pd.DataFrame,
    account_id: str,
    temporal_window_minutes: int = 60,
    min_graph_counterparties: int = 3,
) -> AccountEvidencePackage:
    """Build a unified, deterministic evidence package for an account."""

    evidence_transactions = to_evidence_schema(transactions)

    account_transactions = extract_account_transactions(
        evidence_transactions,
        account_id,
    )

    temporal_sequences = extract_temporal_sequences(
        account_transactions,
        window_minutes=temporal_window_minutes,
    )

    graph_evidence = extract_account_graph_evidence(
        evidence_transactions,
        account_id,
        min_counterparties=min_graph_counterparties,
    )

    return AccountEvidencePackage(
        account_id=account_id,
        transactions=tuple(account_transactions),
        temporal_sequences=tuple(temporal_sequences),
        graph_evidence=graph_evidence,
    )