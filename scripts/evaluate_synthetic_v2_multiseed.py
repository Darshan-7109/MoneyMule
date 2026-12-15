
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from moneymule.anomaly import detect_account_anomalies
from moneymule.synthetic_v2 import generate_synthetic_dataset_v2


def main():
    rows = []

    for seed in range(42, 62):
        transactions, ground_truth = generate_synthetic_dataset_v2(
            seed=seed
        )

        result = detect_account_anomalies(
            transactions,
            contamination=0.15,
            random_state=seed,
        )

        scores = result.account_scores.copy()

        positives = set(ground_truth["suspicious_accounts"])
        scores["label"] = scores["account_id"].isin(positives).astype(int)

        y_true = scores["label"].to_numpy()
        y_score = scores["anomaly_score"].to_numpy()

        row = {
            "seed": seed,
            "roc_auc": roc_auc_score(y_true, y_score),
            "pr_auc": average_precision_score(y_true, y_score),
        }

        for k in [10, 20, 30, 45]:
            top_k = scores.head(k)
            hits = int(top_k["label"].sum())

            row[f"precision_at_{k}"] = hits / k
            row[f"recall_at_{k}"] = hits / int(y_true.sum())

        rows.append(row)

    results = pd.DataFrame(rows)
    results.to_csv(
        "reports/synthetic_v2_multiseed_results.csv",
        index=False,
    )

    metric_columns = results.columns.drop("seed")

    print("\n=== 20-Seed Synthetic V2 Evaluation ===")
    print("\nMean:")
    print(results[metric_columns].mean().round(4))

    print("\nStandard deviation:")
    print(results[metric_columns].std().round(4))

    print("\nMinimum:")
    print(results[metric_columns].min().round(4))

    print("\nMaximum:")
    print(results[metric_columns].max().round(4))

    print("\nSaved reports/synthetic_v2_multiseed_results.csv")


if __name__ == "__main__":
    main()
