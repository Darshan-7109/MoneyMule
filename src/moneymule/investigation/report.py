from dataclasses import dataclass

from moneymule.evidence.registry import AccountEvidencePackage
from moneymule.investigation.roles import (
    CandidateRole,
    analyze_candidate_roles,
)


@dataclass(frozen=True)
class InvestigationReport:
    account_id: str
    transaction_count: int
    incoming_transaction_count: int
    outgoing_transaction_count: int
    temporal_sequence_count: int
    candidate_roles: tuple[CandidateRole, ...]
    key_observations: tuple[str, ...]
    limitations: tuple[str, ...]
    review_recommendation: str


def build_investigation_report(
    package: AccountEvidencePackage,
    min_role_counterparties: int = 8,
) -> InvestigationReport:
    transactions = package.transactions
    temporal_sequences = package.temporal_sequences
    graph = package.graph_evidence

    roles = analyze_candidate_roles(
        package,
        min_counterparties=min_role_counterparties,
    )

    incoming_count = sum(
        transaction.direction == "incoming" for transaction in transactions
    )

    outgoing_count = sum(
        transaction.direction == "outgoing" for transaction in transactions
    )

    observations = [
        f"Account has {len(transactions)} directly associated transactions.",
        (
            f"Observed {incoming_count} incoming and "
            f"{outgoing_count} outgoing transactions."
        ),
        (
            f"Identified {len(temporal_sequences)} temporally proximate "
            "inflow-outflow pair(s)."
        ),
    ]

    if graph.incoming_counterparties:
        observations.append(
            f"Account received funds from "
            f"{len(graph.incoming_counterparties)} distinct counterparties."
        )

    if graph.outgoing_counterparties:
        observations.append(
            f"Account sent funds to "
            f"{len(graph.outgoing_counterparties)} distinct counterparties."
        )

    if roles:
        observations.append(
            f"Generated {len(roles)} candidate network role hypothesis(es)."
        )
    else:
        observations.append("No candidate network roles met the configured heuristics.")

    limitations = (
        "Candidate roles are heuristic interpretations, not proof of financial crime.",
        "Temporal proximity does not establish that the same funds were transferred.",
        "Only directly associated account transactions are summarized by this report.",
        "Legitimate financial activity may produce similar patterns.",
        "This report is not a calibrated probability of criminality.",
    )

    recommendation = (
        "Analyst review recommended."
        if roles or temporal_sequences
        else (
            "No configured evidence pattern was identified; "
            "this does not establish that the account is risk-free."
        )
    )

    return InvestigationReport(
        account_id=package.account_id,
        transaction_count=len(transactions),
        incoming_transaction_count=incoming_count,
        outgoing_transaction_count=outgoing_count,
        temporal_sequence_count=len(temporal_sequences),
        candidate_roles=tuple(roles),
        key_observations=tuple(observations),
        limitations=limitations,
        review_recommendation=recommendation,
    )
