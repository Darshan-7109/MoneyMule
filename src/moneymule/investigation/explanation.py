from dataclasses import dataclass

from moneymule.investigation.engine import AccountInvestigation


@dataclass(frozen=True)
class ExplanationFinding:
    evidence_family: str
    title: str
    observed_facts: tuple[str, ...]
    supporting_transaction_ids: tuple[str, ...]
    interpretation: str
    limitations: tuple[str, ...]


@dataclass(frozen=True)
class AccountExplanation:
    account_id: str
    findings: tuple[ExplanationFinding, ...]
    overall_summary: str
    limitations: tuple[str, ...]


_GLOBAL_LIMITATIONS = (
    "These observations do not establish financial crime.",
    "Legitimate activity may produce similar transaction patterns.",
    "An investigator should verify the underlying records and account context.",
)


def build_account_explanation(
    investigation: AccountInvestigation,
) -> AccountExplanation:
    """Build deterministic, evidence-grounded account explanations."""

    package = investigation.evidence
    findings = []

    # 1. Direct transaction activity
    transactions = package.transactions

    if transactions:
        incoming = [
            item for item in transactions if item.direction == "incoming"
        ]
        outgoing = [
            item for item in transactions if item.direction == "outgoing"
        ]

        counterparties = sorted(
            {item.counterparty for item in transactions}
        )

        currencies = sorted({item.currency for item in transactions})

        facts = (
            f"Observed {len(transactions)} directly associated transactions.",
            f"{len(incoming)} incoming and {len(outgoing)} outgoing transactions.",
            f"{len(counterparties)} distinct direct counterparties.",
            f"Currencies observed: {', '.join(currencies)}.",
        )

        findings.append(
            ExplanationFinding(
                evidence_family="transaction_activity",
                title="Direct transaction activity",
                observed_facts=facts,
                supporting_transaction_ids=tuple(
                    sorted(item.transaction_id for item in transactions)
                ),
                interpretation=(
                    "This summarizes the account's observed transaction "
                    "activity and counterparties."
                ),
                limitations=(
                    "Transaction volume alone does not indicate wrongdoing.",
                    ("Amounts in different currencies should not be combined "
                    "without conversion and valuation context."),
                ),
            )
        )

    # 2. Temporal proximity
    sequences = package.temporal_sequences

    if sequences:
        temporal_ids = sorted(
            {
                transaction_id
                for sequence in sequences
                for transaction_id in (
                    sequence.incoming_transaction_id,
                    sequence.outgoing_transaction_id,
                )
            }
        )

        temporal_facts = [
            (
                f"Inflow {sequence.incoming_transaction_id} from "
                f"{sequence.incoming_counterparty} was followed by outflow "
                f"{sequence.outgoing_transaction_id} to "
                f"{sequence.outgoing_counterparty} after "
                f"{sequence.elapsed_minutes:.2f} minutes."
            )
            for sequence in sequences
        ]

        findings.append(
            ExplanationFinding(
                evidence_family="temporal",
                title="Temporally proximate inflows and outflows",
                observed_facts=(
                    (f"Detected {len(sequences)} temporally proximate "
                    "inflow/outflow pair(s)."),
                    *temporal_facts,
                ),
                supporting_transaction_ids=tuple(temporal_ids),
                interpretation=(
                    "The account has incoming and outgoing activity close "
                    "together in time, which may warrant contextual review."
                ),
                limitations=(
                    ("Temporal proximity does not prove that the same funds "
                    "were transferred between these transactions."),
                    "Pairs may overlap and may reuse the same transaction.",
                ),
            )
        )

    # 3. Direct graph relationships
    graph = package.graph_evidence

    graph_ids = sorted(
        {
            item.transaction_id
            for item in (
                *graph.incoming_transactions,
                *graph.outgoing_transactions,
            )
        }
    )

    if graph_ids:
        graph_facts = (
            (f"{len(graph.incoming_counterparties)} distinct incoming "
            "counterparties."),
            (f"{len(graph.outgoing_counterparties)} distinct outgoing "
            "counterparties."),
            f"Candidate funnel structure: {graph.candidate_funnel}.",
            f"Candidate dispersal structure: {graph.candidate_dispersal}.",
            (f"Candidate intermediary structure: "
            f"{graph.candidate_intermediary}."),
        )

        findings.append(
            ExplanationFinding(
                evidence_family="network",
                title="Direct account network structure",
                observed_facts=graph_facts,
                supporting_transaction_ids=tuple(graph_ids),
                interpretation=(
                    "The account's observed incoming and outgoing "
                    "relationships can help characterize its position "
                    "in the transaction network."
                ),
                limitations=(
                    ("Candidate graph structures are descriptive "
                    "hypotheses, not proof of coordinated activity."),
                    ("Counterparty counts do not establish intent "
                    "or account ownership relationships."),
                ),
            )
        )

    # 4. Aggregate behavioral indicators
    indicator_names = investigation.indicators.get(
        "indicator_names", []
    )

    if isinstance(indicator_names, (list, tuple, set)):
        indicator_names = sorted(
            {
                name
                for name in indicator_names
                if isinstance(name, str)
            }
        )
    else:
        indicator_names = []

    if indicator_names:
        findings.append(
            ExplanationFinding(
                evidence_family="behavioral_indicators",
                title="Detected behavioral indicators",
                observed_facts=tuple(
                    f"Indicator reported by detector: {name}"
                    for name in indicator_names
                ),
                supporting_transaction_ids=(),
                interpretation=(
                    "The upstream behavioral detector reported these "
                    "account-level indicators."
                ),
                limitations=(
                    ("This module has not independently traced each "
                    "indicator to its originating transaction records."),
                    ("Indicator names alone are not sufficient to "
                    "establish suspicious intent."),
                ),
            )
        )

    findings = tuple(findings)

    if findings:
        summary = (
            f"Generated {len(findings)} evidence-grounded explanation "
            f"finding(s) for account {investigation.account_id}."
        )
    else:
        summary = (
            "No explainable evidence findings were available for "
            f"account {investigation.account_id}."
        )

    return AccountExplanation(
        account_id=investigation.account_id,
        findings=findings,
        overall_summary=summary,
        limitations=_GLOBAL_LIMITATIONS,
    )
