from dataclasses import dataclass
from datetime import timedelta

from moneymule.evidence.transactions import TransactionEvidence


@dataclass(frozen=True)
class TemporalEvidence:
    account_id: str
    incoming_transaction_id: str
    outgoing_transaction_id: str
    incoming_counterparty: str
    outgoing_counterparty: str
    incoming_amount: str
    outgoing_amount: str
    incoming_timestamp: object
    outgoing_timestamp: object
    elapsed_minutes: float
    window_minutes: int
    evidence_type: str = "temporally_proximate_inflow_outflow"


def extract_temporal_sequences(
    evidence: list[TransactionEvidence],
    window_minutes: int = 60,
) -> list[TemporalEvidence]:
    """Identify incoming/outgoing transaction pairs within a time window.

    Temporal proximity is not proof that the same funds were transferred.
    """

    if window_minutes <= 0:
        raise ValueError("window_minutes must be positive")

    if not evidence:
        return []

    account_ids = {item.account_id for item in evidence}

    if len(account_ids) != 1:
        raise ValueError("Evidence must belong to a single account")

    incoming = [item for item in evidence if item.direction == "incoming"]
    outgoing = [item for item in evidence if item.direction == "outgoing"]

    results = []

    for inflow in incoming:
        for outflow in outgoing:
            if outflow.timestamp <= inflow.timestamp:
                continue

            elapsed = outflow.timestamp - inflow.timestamp

            if elapsed <= timedelta(minutes=window_minutes):
                results.append(
                    TemporalEvidence(
                        account_id=inflow.account_id,
                        incoming_transaction_id=inflow.transaction_id,
                        outgoing_transaction_id=outflow.transaction_id,
                        incoming_counterparty=inflow.counterparty,
                        outgoing_counterparty=outflow.counterparty,
                        incoming_amount=str(inflow.amount),
                        outgoing_amount=str(outflow.amount),
                        incoming_timestamp=inflow.timestamp,
                        outgoing_timestamp=outflow.timestamp,
                        elapsed_minutes=elapsed.total_seconds() / 60,
                        window_minutes=window_minutes,
                    )
                )

    results.sort(
        key=lambda item: (
            item.incoming_timestamp,
            item.outgoing_timestamp,
            item.incoming_transaction_id,
            item.outgoing_transaction_id,
        )
    )

    return results
