
from dataclasses import dataclass

from moneymule.evidence.registry import AccountEvidencePackage
from moneymule.investigation.engine import (
    AccountInvestigation,
    InvestigationRun,
)
from moneymule.investigation.explanation import (
    AccountExplanation,
    build_account_explanation,
)
from moneymule.investigation.risk import (
    RiskAssessment,
    assess_account_risk,
)


@dataclass(frozen=True)
class AccountInvestigationAssessment:
    """Combined investigator-facing assessment for one account."""

    account_id: str
    risk: RiskAssessment
    explanation: AccountExplanation
    evidence: AccountEvidencePackage


def build_account_assessment(
    investigation: AccountInvestigation,
) -> AccountInvestigationAssessment:
    """Combine risk, explanation, and evidence for one account."""

    return AccountInvestigationAssessment(
        account_id=investigation.account_id,
        risk=assess_account_risk(investigation),
        explanation=build_account_explanation(investigation),
        evidence=investigation.evidence,
    )


def build_run_assessments(
    run: InvestigationRun,
) -> tuple[AccountInvestigationAssessment, ...]:
    """Build combined assessments for every account in a run."""

    return tuple(
        build_account_assessment(account)
        for account in run.accounts
    )
