
from dataclasses import dataclass

import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from moneymule.anomaly import AnomalyDetectionResult


@dataclass(frozen=True)
class AnomalyEvaluation:
    roc_auc: float
    average_precision: float
    precision_at_k: float
    recall_at_k: float
    k: int
    true_positives_at_k: int
    known_positive_accounts: int
    ranked_accounts: pd.DataFrame


def evaluate_account_anomalies(
    result: AnomalyDetectionResult,
    ground_truth: dict,
    k: int | None = None,
) -> AnomalyEvaluation:
    scores = result.account_scores.copy()

    if "account_id" not in scores.columns:
        raise ValueError("Anomaly scores must contain account_id")

    if "anomaly_score" not in scores.columns:
        raise ValueError("Anomaly scores must contain anomaly_score")

    if scores["account_id"].duplicated().any():
        raise ValueError("Account IDs in anomaly scores must be unique")

    if scores["anomaly_score"].isna().any():
        raise ValueError("Anomaly scores must not contain missing values")

    mule_accounts = set(ground_truth.get("mule_accounts", []))

    if not mule_accounts:
        raise ValueError("Ground truth must contain mule_accounts")

    scored_accounts = set(scores["account_id"].astype(str))
    missing_accounts = mule_accounts - scored_accounts

    if missing_accounts:
        raise ValueError(
            "Ground-truth mule accounts missing from scores: "
            f"{sorted(missing_accounts)}"
        )

    scores["account_id"] = scores["account_id"].astype(str)

    scores["is_known_mule"] = scores["account_id"].isin(mule_accounts)

    labels = scores["is_known_mule"].astype(int)

    if labels.nunique() < 2:
        raise ValueError(
            "ROC-AUC requires both positive and negative account labels"
        )

    scores = scores.sort_values(
        "anomaly_score",
        ascending=False,
    ).reset_index(drop=True)

    positive_count = int(labels.sum())

    if k is None:
        k = positive_count

    if not 1 <= k <= len(scores):
        raise ValueError("k must be between 1 and the number of scored accounts")

    top_k_accounts = scores.head(k)
    true_positives = int(top_k_accounts["is_known_mule"].sum())

    precision_at_k = true_positives / k
    recall_at_k = true_positives / positive_count

    roc_auc = roc_auc_score(
        labels,
        scores["anomaly_score"],
    )

    average_precision = average_precision_score(
        labels,
        scores["anomaly_score"],
    )

    return AnomalyEvaluation(
        roc_auc=float(roc_auc),
        average_precision=float(average_precision),
        precision_at_k=float(precision_at_k),
        recall_at_k=float(recall_at_k),
        k=k,
        true_positives_at_k=true_positives,
        known_positive_accounts=positive_count,
        ranked_accounts=scores,
    )
