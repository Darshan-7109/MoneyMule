
from pathlib import Path

from sklearn.metrics import (
    average_precision_score,
    precision_score,
    roc_auc_score,
)

from moneymule.anomaly import detect_account_anomalies
from moneymule.synthetic_v2 import generate_synthetic_dataset_v2


def main():
    transactions, ground_truth = generate_synthetic_dataset_v2()

    result = detect_account_anomalies(
        transactions,
        contamination=0.15,
        random_state=42,
    )

    scores = result.account_scores.copy()

    positive_accounts = set(ground_truth["suspicious_accounts"])

    scores["is_suspicious"] = scores["account_id"].isin(
        positive_accounts
    ).astype(int)

    y_true = scores["is_suspicious"]
    y_score = scores["anomaly_score"]

    roc_auc = roc_auc_score(y_true, y_score)
    pr_auc = average_precision_score(y_true, y_score)

    print("\n=== MoneyMule Synthetic V2 Evaluation ===")
    print("Accounts:", len(scores))
    print("Positive accounts:", int(y_true.sum()))
    print("Negative accounts:", int((y_true == 0).sum()))
    print(f"ROC-AUC: {roc_auc:.4f}")
    print(f"PR-AUC:  {pr_auc:.4f}")

    for k in [10, 20, 30, 45]:
        top_k = scores.head(k)

        precision = precision_score(
            top_k["is_suspicious"],
            [1] * len(top_k),
            zero_division=0,
        )

        recall = top_k["is_suspicious"].sum() / y_true.sum()

        print(
            f"Precision@{k}: {precision:.4f} | "
            f"Recall@{k}: {recall:.4f}"
        )

    print("\n=== Top 20 Accounts ===")
    print(
        scores[
            [
                "account_id",
                "anomaly_score",
                "anomaly_rank",
                "is_suspicious",
            ]
        ].head(20).to_string(index=False)
    )

    output_dir = Path("reports")
    output_dir.mkdir(exist_ok=True)

    scores.to_csv(
        output_dir / "synthetic_v2_account_evaluation.csv",
        index=False,
    )

    print("\nSaved report:")
    print("reports/synthetic_v2_account_evaluation.csv")


if __name__ == "__main__":
    main()
