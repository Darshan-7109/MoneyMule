
from moneymule.investigation.engine import run_investigation
from moneymule.investigation.explanation import build_account_explanation
from moneymule.synthetic import generate_synthetic_transactions


def get_investigation(account_id):
    dataset = generate_synthetic_transactions()
    result = run_investigation(dataset.transactions)

    return next(
        account
        for account in result.accounts
        if account.account_id == account_id
    )


def test_explanation_contains_account_id():
    investigation = get_investigation("MULE_002")

    explanation = build_account_explanation(investigation)

    assert explanation.account_id == "MULE_002"


def test_explanation_has_expected_evidence_families():
    investigation = get_investigation("MULE_002")

    explanation = build_account_explanation(investigation)

    families = {
        finding.evidence_family
        for finding in explanation.findings
    }

    assert "transaction_activity" in families
    assert "temporal" in families
    assert "network" in families
    assert "behavioral_indicators" in families


def test_explanation_transaction_ids_are_traceable():
    investigation = get_investigation("MULE_002")

    explanation = build_account_explanation(investigation)

    source_ids = {
        transaction.transaction_id
        for transaction in investigation.evidence.transactions
    }

    for finding in explanation.findings:
        assert set(finding.supporting_transaction_ids).issubset(
            source_ids
        )


def test_explanation_includes_limitations():
    investigation = get_investigation("MULE_002")

    explanation = build_account_explanation(investigation)

    assert explanation.limitations

    for finding in explanation.findings:
        assert finding.limitations


def test_explanation_summary_is_not_empty():
    investigation = get_investigation("MULE_002")

    explanation = build_account_explanation(investigation)

    assert explanation.overall_summary.strip()
