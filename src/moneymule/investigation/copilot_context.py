
"""Build bounded, evidence-grounded context for the Analyst Copilot."""

from typing import Any

RISK_FIELDS = (
    "account_id",
    "score",
    "priority",
    "family_scores",
    "signal_families",
    "supporting_signals",
    "anomaly_context",
    "candidate_roles",
    "explanation",
    "limitations",
    "requires_human_review",
)

TRANSACTION_FIELDS = (
    "transaction_id",
    "account_id",
    "direction",
    "counterparty",
    "amount",
    "currency",
    "timestamp",
    "channel",
    "transaction_type",
)

TEMPORAL_FIELDS = (
    "incoming_transaction_id",
    "outgoing_transaction_id",
    "incoming_counterparty",
    "outgoing_counterparty",
    "incoming_amount",
    "outgoing_amount",
    "incoming_timestamp",
    "outgoing_timestamp",
    "elapsed_minutes",
    "window_minutes",
    "evidence_type",
)

EXPLANATION_FINDING_FIELDS = (
    "evidence_family",
    "title",
    "observed_facts",
    "supporting_transaction_ids",
    "interpretation",
    "limitations",
)


def _project_fields(
    source: dict[str, Any],
    fields: tuple[str, ...],
) -> dict[str, Any]:
    """Return only explicitly allowed fields."""
    return {
        field: source[field]
        for field in fields
        if field in source
    }


def _project_findings(value: Any) -> list[dict[str, Any]]:
    """Project explanation findings onto explicitly approved fields."""
    if not isinstance(value, list):
        return []

    return [
        _project_fields(item, EXPLANATION_FINDING_FIELDS)
        for item in value
        if isinstance(item, dict)
    ]


def build_copilot_context(
    assessment: dict[str, Any],
    *,
    max_transactions: int = 100,
    max_temporal_sequences: int = 100,
) -> dict[str, Any]:
    """Create a bounded context object from a serialized assessment."""

    if not isinstance(assessment, dict):
        raise TypeError("assessment must be a dictionary")

    if max_transactions < 1:
        raise ValueError("max_transactions must be positive")

    if max_temporal_sequences < 1:
        raise ValueError("max_temporal_sequences must be positive")

    required_sections = {
        "account_id",
        "risk",
        "explanation",
        "evidence",
    }

    missing = required_sections - assessment.keys()

    if missing:
        raise ValueError(
            f"Assessment is missing required sections: {sorted(missing)}"
        )

    risk = assessment["risk"]
    explanation = assessment["explanation"]
    evidence = assessment["evidence"]

    if not all(
        isinstance(section, dict)
        for section in (risk, explanation, evidence)
    ):
        raise TypeError(
            "risk, explanation, and evidence must be dictionaries"
        )

    transactions = evidence.get("transactions", [])
    temporal_sequences = evidence.get("temporal_sequences", [])

    if not isinstance(transactions, list):
        raise TypeError("evidence.transactions must be a list")

    if not isinstance(temporal_sequences, list):
        raise TypeError("evidence.temporal_sequences must be a list")

    selected_transactions = transactions[:max_transactions]
    selected_temporal = temporal_sequences[:max_temporal_sequences]

    projected_transactions = [
        _project_fields(transaction, TRANSACTION_FIELDS)
        for transaction in selected_transactions
        if isinstance(transaction, dict)
    ]

    projected_temporal = [
        _project_fields(sequence, TEMPORAL_FIELDS)
        for sequence in selected_temporal
        if isinstance(sequence, dict)
    ]

    return {
        "context_version": "1.0",
        "account_id": assessment["account_id"],
        "risk": _project_fields(risk, RISK_FIELDS),
        "explanation": {
            "overall_summary": explanation.get("overall_summary", ""),
            "findings": _project_findings(
                explanation.get("findings", [])
            ),
            "limitations": explanation.get("limitations", []),
        },
        "evidence": {
            "transactions": projected_transactions,
            "transaction_count": len(transactions),
            "transactions_truncated": (
                len(transactions) > max_transactions
            ),
            "temporal_sequences": projected_temporal,
            "temporal_sequence_count": len(temporal_sequences),
            "temporal_sequences_truncated": (
                len(temporal_sequences) > max_temporal_sequences
            ),
            # Graph evidence intentionally omitted until its schema
            # has a defined field allowlist.
            "graph_evidence": {},
        },
        "analyst_constraints": [
            (
                "The deterministic risk score is a review-priority "
                "heuristic, not a probability of financial crime."
            ),
            "Do not invent facts, evidence, transaction IDs, or detections.",
            "Distinguish observed facts from interpretations and hypotheses.",
            "Consider plausible legitimate explanations.",
            "Temporal proximity does not prove funds were transferred.",
            "Candidate network roles are hypotheses, not established facts.",
            "Do not conclude that an account holder committed wrongdoing.",
            "Human review is mandatory before decisions or actions.",
        ],
    }
