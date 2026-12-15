
from dataclasses import dataclass

from moneymule.evidence.registry import AccountEvidencePackage


@dataclass(frozen=True)
class CandidateRole:
    account_id: str
    role: str
    supporting_transaction_ids: tuple[str, ...]
    supporting_observations: tuple[str, ...]
    interpretation: str
    limitations: tuple[str, ...]


def analyze_candidate_roles(
    package: AccountEvidencePackage,
    min_counterparties: int = 8,
) -> list[CandidateRole]:
    """Derive explainable structural role hypotheses from account evidence."""

    if min_counterparties < 1:
        raise ValueError("min_counterparties must be at least 1")

    graph = package.graph_evidence
    roles = []

    limitations = (
        "This is a structural hypothesis, not evidence of criminal activity.",
        "Legitimate financial activity may exhibit similar patterns.",
    )

    def add_role(
        role,
        transaction_ids,
        observations,
        interpretation,
    ):
        roles.append(
            CandidateRole(
                account_id=package.account_id,
                role=role,
                supporting_transaction_ids=tuple(
                    sorted(set(transaction_ids))
                ),
                supporting_observations=tuple(observations),
                interpretation=interpretation,
                limitations=limitations,
            )
        )

    # Funnel recipient candidate
    if graph.candidate_funnel:
        ids = [
            item.transaction_id
            for item in graph.incoming_transactions
        ]

        add_role(
            role="funnel_recipient_candidate",
            transaction_ids=ids,
            observations=[
                (
                    f"Received transfers from "
                    f"{len(graph.incoming_counterparties)} distinct accounts."
                )
            ],
            interpretation=(
                "Multiple distinct senders converge on this account."
            ),
        )

    # Dispersal candidate
    if graph.candidate_dispersal:
        ids = [
            item.transaction_id
            for item in graph.outgoing_transactions
        ]

        add_role(
            role="dispersal_account_candidate",
            transaction_ids=ids,
            observations=[
                (
                    f"Sent transfers to "
                    f"{len(graph.outgoing_counterparties)} distinct accounts."
                )
            ],
            interpretation=(
                "Outgoing transfers are distributed across "
                "multiple distinct recipients."
            ),
        )

    # Pass-through candidate
    if package.temporal_sequences:
        sequence_ids = {
            sequence.incoming_transaction_id
            for sequence in package.temporal_sequences
        } | {
            sequence.outgoing_transaction_id
            for sequence in package.temporal_sequences
        }

        add_role(
            role="pass_through_candidate",
            transaction_ids=sequence_ids,
            observations=[
                (
                    f"Found {len(package.temporal_sequences)} "
                    "temporally proximate inflow/outflow pairs."
                )
            ],
            interpretation=(
                "Incoming activity is followed by outgoing "
                "activity within the configured time window."
            ),
        )

    # Intermediary candidate
    if graph.candidate_intermediary:
        ids = [
            item.transaction_id
            for item in (
                graph.incoming_transactions
                + graph.outgoing_transactions
            )
        ]

        add_role(
            role="network_intermediary_candidate",
            transaction_ids=ids,
            observations=[
                "The account has both incoming and outgoing transactions."
            ],
            interpretation=(
                "The account occupies an intermediate position "
                "in observed transaction activity."
            ),
        )

    # High-connectivity candidate
    neighbors = (
        set(graph.incoming_counterparties)
        | set(graph.outgoing_counterparties)
    )

    if len(neighbors) >= min_counterparties:
        ids = [
            item.transaction_id
            for item in (
                graph.incoming_transactions
                + graph.outgoing_transactions
            )
        ]

        add_role(
            role="high_connectivity_candidate",
            transaction_ids=ids,
            observations=[
                f"Connected to {len(neighbors)} distinct counterparties."
            ],
            interpretation=(
                "The account has comparatively broad direct connectivity "
                "under the configured threshold."
            ),
        )

    return roles
