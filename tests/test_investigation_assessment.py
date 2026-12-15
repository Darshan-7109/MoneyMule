
import pytest

from moneymule.investigation.assessment import (
    build_account_assessment,
    build_run_assessments,
)
from moneymule.investigation.engine import run_investigation
from moneymule.investigation.risk import assess_account_risk
from moneymule.synthetic import generate_synthetic_transactions


@pytest.fixture
def investigation_run():
    dataset = generate_synthetic_transactions()
    return run_investigation(dataset.transactions)


def test_build_account_assessment(investigation_run):
    account = next(
        account
        for account in investigation_run.accounts
        if account.account_id == "MULE_002"
    )

    assessment = build_account_assessment(account)

    assert assessment.account_id == account.account_id
    assert assessment.risk.account_id == account.account_id
    assert assessment.explanation.account_id == account.account_id
    assert assessment.evidence == account.evidence


def test_build_run_assessments(investigation_run):
    assessments = build_run_assessments(investigation_run)

    assert len(assessments) == len(investigation_run.accounts)

    assessment_ids = {
        assessment.account_id
        for assessment in assessments
    }

    investigation_ids = {
        account.account_id
        for account in investigation_run.accounts
    }

    assert assessment_ids == investigation_ids


def test_assessment_preserves_risk_score(investigation_run):
    account = next(
        account
        for account in investigation_run.accounts
        if account.account_id == "MULE_002"
    )

    original_risk = assess_account_risk(account)

    assessment = build_account_assessment(account)

    assert assessment.risk.score == original_risk.score
    assert assessment.risk.priority == original_risk.priority
