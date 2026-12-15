
import math
from dataclasses import dataclass

import pandas as pd

from moneymule.anomaly import detect_account_anomalies
from moneymule.evidence.registry import (
    AccountEvidencePackage,
    build_account_evidence,
)
from moneymule.indicators import build_account_indicators
from moneymule.investigation.report import (
    InvestigationReport,
    build_investigation_report,
)

_REQUIRED_TRANSACTION_COLUMNS = {
    "transaction_id",
    "sender_account",
    "receiver_account",
    "amount",
    "currency",
    "timestamp",
    "channel",
    "transaction_type",
}


@dataclass(frozen=True)
class AccountInvestigation:
    account_id: str
    indicators: dict
    anomaly_score: float | None
    anomaly_rank: int | None
    is_anomaly: bool | None
    evidence: AccountEvidencePackage
    report: InvestigationReport


@dataclass(frozen=True)
class InvestigationRun:
    transaction_count: int
    account_count: int
    anomaly_detection_available: bool
    anomaly_detection_reason: str | None
    accounts: tuple[AccountInvestigation, ...]


def _validate_configuration(
    contamination: float,
    random_state: int,
    temporal_window_minutes: int,
    min_graph_counterparties: int,
    min_role_counterparties: int,
) -> None:
    if isinstance(contamination, bool) or not isinstance(
        contamination, (int, float)
    ):
        raise TypeError("contamination must be a numeric value")

    if not math.isfinite(contamination) or not 0 < contamination <= 0.5:
        raise ValueError("contamination must be in the range (0, 0.5]")

    if isinstance(random_state, bool) or not isinstance(random_state, int):
        raise TypeError("random_state must be an integer")

    parameters = {
        "temporal_window_minutes": temporal_window_minutes,
        "min_graph_counterparties": min_graph_counterparties,
        "min_role_counterparties": min_role_counterparties,
    }

    for name, value in parameters.items():
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"{name} must be an integer")

        if value < 1:
            raise ValueError(f"{name} must be greater than or equal to 1")


def _validate_transaction_input(transactions: pd.DataFrame) -> None:
    missing_columns = _REQUIRED_TRANSACTION_COLUMNS - set(
        transactions.columns
    )

    if missing_columns:
        missing = ", ".join(sorted(missing_columns))
        raise ValueError(
            f"Missing required transaction columns: {missing}"
        )

    for column in (
        "transaction_id",
        "sender_account",
        "receiver_account",
    ):
        values = transactions[column]

        if values.isna().any():
            raise ValueError(f"{column} cannot contain null values")

        if not values.map(lambda value: isinstance(value, str)).all():
            raise TypeError(f"{column} values must be strings")

        if values.str.strip().eq("").any():
            raise ValueError(f"{column} cannot contain blank values")

        if values.str.strip().ne(values).any():
            raise ValueError(
                f"{column} values cannot have leading or trailing whitespace"
            )

    if transactions["transaction_id"].duplicated().any():
        raise ValueError("transaction_id values must be unique")

    if (
        transactions["sender_account"]
        == transactions["receiver_account"]
    ).any():
        raise ValueError("Self-transfers are not allowed")


def run_investigation(
    transactions: pd.DataFrame,
    contamination: float = 0.05,
    random_state: int = 42,
    temporal_window_minutes: int = 60,
    min_graph_counterparties: int = 3,
    min_role_counterparties: int = 8,
) -> InvestigationRun:
    """Run MoneyMule's account-level investigation pipeline."""

    if not isinstance(transactions, pd.DataFrame):
        raise TypeError("transactions must be a pandas DataFrame")

    _validate_configuration(
        contamination=contamination,
        random_state=random_state,
        temporal_window_minutes=temporal_window_minutes,
        min_graph_counterparties=min_graph_counterparties,
        min_role_counterparties=min_role_counterparties,
    )

    if transactions.empty:
        return InvestigationRun(
            transaction_count=0,
            account_count=0,
            anomaly_detection_available=False,
            anomaly_detection_reason="No transactions supplied.",
            accounts=(),
        )

    _validate_transaction_input(transactions)

    indicators = build_account_indicators(transactions)

    account_ids = sorted(
        set(transactions["sender_account"])
        | set(transactions["receiver_account"])
    )

    anomaly_scores = {}
    anomaly_detection_available = False
    anomaly_detection_reason = None

    if len(account_ids) >= 2:
        anomaly_result = detect_account_anomalies(
            transactions,
            contamination=contamination,
            random_state=random_state,
        )

        anomaly_detection_available = True

        anomaly_scores = (
            anomaly_result.account_scores
            .set_index("account_id")
            .to_dict(orient="index")
        )

    else:
        anomaly_detection_reason = (
            "Isolation Forest requires at least two accounts."
        )

    investigations = []

    for account_id in account_ids:
        package = build_account_evidence(
            transactions,
            account_id,
            temporal_window_minutes=temporal_window_minutes,
            min_graph_counterparties=min_graph_counterparties,
        )

        report = build_investigation_report(
            package,
            min_role_counterparties=min_role_counterparties,
        )

        account_indicator = (
            indicators.loc[account_id].to_dict()
            if account_id in indicators.index
            else {}
        )

        anomaly = anomaly_scores.get(account_id, {})

        investigations.append(
            AccountInvestigation(
                account_id=account_id,
                indicators=account_indicator,
                anomaly_score=anomaly.get("anomaly_score"),
                anomaly_rank=anomaly.get("anomaly_rank"),
                is_anomaly=anomaly.get("is_anomaly"),
                evidence=package,
                report=report,
            )
        )

    investigations.sort(
        key=lambda item: (
            -int(item.indicators.get("indicator_count", 0)),
            (
                item.anomaly_rank
                if item.anomaly_rank is not None
                else float("inf")
            ),
            item.account_id,
        )
    )

    return InvestigationRun(
        transaction_count=len(transactions),
        account_count=len(account_ids),
        anomaly_detection_available=anomaly_detection_available,
        anomaly_detection_reason=anomaly_detection_reason,
        accounts=tuple(investigations),
    )
