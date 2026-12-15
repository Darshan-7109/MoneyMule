
import pandas as pd
import pytest

from moneymule.investigation.engine import run_investigation


@pytest.fixture
def transactions():
    rows = [
        {
            "transaction_id": "T001",
            "sender_account": "A",
            "receiver_account": "M",
            "amount": 1000,
            "currency": "INR",
            "timestamp": "2026-01-01T10:00:00Z",
            "channel": "UPI",
            "transaction_type": "TRANSFER",
        },
        {
            "transaction_id": "T002",
            "sender_account": "B",
            "receiver_account": "M",
            "amount": 1500,
            "currency": "INR",
            "timestamp": "2026-01-01T10:05:00Z",
            "channel": "UPI",
            "transaction_type": "TRANSFER",
        },
        {
            "transaction_id": "T003",
            "sender_account": "C",
            "receiver_account": "M",
            "amount": 2000,
            "currency": "INR",
            "timestamp": "2026-01-01T10:10:00Z",
            "channel": "UPI",
            "transaction_type": "TRANSFER",
        },
        {
            "transaction_id": "T004",
            "sender_account": "M",
            "receiver_account": "D",
            "amount": 2500,
            "currency": "INR",
            "timestamp": "2026-01-01T10:15:00Z",
            "channel": "UPI",
            "transaction_type": "TRANSFER",
        },
        {
            "transaction_id": "T005",
            "sender_account": "E",
            "receiver_account": "F",
            "amount": 300,
            "currency": "INR",
            "timestamp": "2026-01-01T11:00:00Z",
            "channel": "BANK_TRANSFER",
            "transaction_type": "TRANSFER",
        },
        {
            "transaction_id": "T006",
            "sender_account": "F",
            "receiver_account": "G",
            "amount": 200,
            "currency": "INR",
            "timestamp": "2026-01-01T12:00:00Z",
            "channel": "BANK_TRANSFER",
            "transaction_type": "TRANSFER",
        },
    ]

    return pd.DataFrame(rows)


def test_empty_transactions_returns_empty_run():
    result = run_investigation(pd.DataFrame())

    assert result.transaction_count == 0
    assert result.account_count == 0
    assert result.accounts == ()
    assert not result.anomaly_detection_available


def test_investigation_run_contains_all_accounts(transactions):
    result = run_investigation(transactions)

    expected_accounts = {
        "A", "B", "C", "M", "D", "E", "F", "G"
    }

    assert result.transaction_count == len(transactions)
    assert result.account_count == len(expected_accounts)
    assert {item.account_id for item in result.accounts} == expected_accounts


def test_account_evidence_preserves_transaction_ids(transactions):
    result = run_investigation(transactions)

    account_m = next(
        item for item in result.accounts if item.account_id == "M"
    )

    evidence_ids = {
        item.transaction_id for item in account_m.evidence.transactions
    }

    assert evidence_ids == {"T001", "T002", "T003", "T004"}
    assert account_m.report.transaction_count == 4


def test_two_accounts_one_transaction_can_be_scored():
    single_transaction = pd.DataFrame(
        [
            {
                "transaction_id": "T001",
                "sender_account": "A",
                "receiver_account": "B",
                "amount": 100,
                "currency": "INR",
                "timestamp": "2026-01-01T10:00:00Z",
                "channel": "UPI",
                "transaction_type": "TRANSFER",
            }
        ]
    )

    result = run_investigation(single_transaction)

    assert result.account_count == 2
    assert result.anomaly_detection_available
    assert len(result.accounts) == 2


def test_fixed_seed_produces_same_account_order_and_scores(transactions):
    first = run_investigation(transactions, random_state=42)
    second = run_investigation(transactions, random_state=42)

    assert [item.account_id for item in first.accounts] == [
        item.account_id for item in second.accounts
    ]

    assert [
        item.anomaly_score for item in first.accounts
    ] == [
        item.anomaly_score for item in second.accounts
    ]


def test_account_results_include_review_reports(transactions):
    result = run_investigation(transactions)

    for account in result.accounts:
        assert account.report.account_id == account.account_id
        assert account.report.review_recommendation
        assert account.evidence.account_id == account.account_id
        assert isinstance(account.indicators, dict)


def test_invalid_input_type_raises_type_error():
    with pytest.raises(TypeError):
        run_investigation([{"transaction_id": "T1"}])


def test_missing_required_columns_raise_value_error():
    incomplete = pd.DataFrame(
        {
            "transaction_id": ["T001"],
            "sender_account": ["A"],
        }
    )

    with pytest.raises(
        ValueError,
        match="Missing required transaction columns",
    ):
        run_investigation(incomplete)


def test_null_account_identifier_is_rejected():
    invalid = pd.DataFrame(
        [
            {
                "transaction_id": "T001",
                "sender_account": None,
                "receiver_account": "B",
                "amount": 100,
                "currency": "INR",
                "timestamp": "2026-01-01T10:00:00Z",
                "channel": "UPI",
                "transaction_type": "TRANSFER",
            }
        ]
    )

    with pytest.raises(ValueError, match="cannot contain null"):
        run_investigation(invalid)


def test_blank_account_identifier_is_rejected():
    invalid = pd.DataFrame(
        [
            {
                "transaction_id": "T001",
                "sender_account": " ",
                "receiver_account": "B",
                "amount": 100,
                "currency": "INR",
                "timestamp": "2026-01-01T10:00:00Z",
                "channel": "UPI",
                "transaction_type": "TRANSFER",
            }
        ]
    )

    with pytest.raises(ValueError, match="cannot contain blank"):
        run_investigation(invalid)


def test_duplicate_transaction_ids_are_rejected(transactions):
    duplicate = pd.concat(
        [transactions, transactions.iloc[[0]]],
        ignore_index=True,
    )

    with pytest.raises(ValueError, match="must be unique"):
        run_investigation(duplicate)


def test_self_transfer_is_rejected():
    invalid = pd.DataFrame(
        [
            {
                "transaction_id": "T001",
                "sender_account": "A",
                "receiver_account": "A",
                "amount": 100,
                "currency": "INR",
                "timestamp": "2026-01-01T10:00:00Z",
                "channel": "UPI",
                "transaction_type": "TRANSFER",
            }
        ]
    )

    with pytest.raises(ValueError, match="Self-transfers"):
        run_investigation(invalid)


@pytest.mark.parametrize("contamination", [0, -0.1, 0.6, float("nan")])
def test_invalid_contamination_is_rejected(transactions, contamination):
    with pytest.raises(ValueError, match="contamination"):
        run_investigation(
            transactions,
            contamination=contamination,
        )


def test_boolean_contamination_is_rejected(transactions):
    with pytest.raises(TypeError, match="contamination"):
        run_investigation(transactions, contamination=True)


def test_invalid_temporal_window_is_rejected(transactions):
    with pytest.raises(ValueError, match="temporal_window_minutes"):
        run_investigation(
            transactions,
            temporal_window_minutes=0,
        )


def test_invalid_random_state_type_is_rejected(transactions):
    with pytest.raises(TypeError, match="random_state"):
        run_investigation(
            transactions,
            random_state=1.5,
        )
