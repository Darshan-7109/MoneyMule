
from pathlib import Path

import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from moneymule.anomaly import detect_account_anomalies
from moneymule.synthetic import generate_synthetic_transactions

SEEDS = range(42, 62)  # 20 independent synthetic datasets
TOP_K = 3


def evaluate_seed(seed: int) -> dict:
    dataset = generate_synthetic_transactions(seed=seed)

    result = detect_account_anomalies(
        dataset.transactions,
        contamination=0.05,
        random_state=42,
    )

    scores = result.account_scores.copy()
    scores["account_id"] = scores["account_id"].astype(str)

    mule_accounts = {
        str(account)
        for account in dataset.ground_truth["mule_accounts"]
    }

    scores["is_known_mule"] = scores["account_id"].isin(mule_accounts)

    labels = scores["is_known_mule"].astype(int)
    anomaly_scores = scores["anomaly_score"]

    if labels.nunique() < 2:
        raise ValueError(f"Seed {seed}: evaluation requires positive and negative accounts")

    # Compute ranking metrics while labels and scores remain aligned.
    roc_auc = roc_auc_score(labels, anomaly_scores)
    average_precision = average_precision_score(labels, anomaly_scores)

    ranked = scores.sort_values(
        "anomaly_score",
        ascending=False,
    ).reset_index(drop=True)

    top_k = ranked.head(TOP_K)
    true_positives = int(top_k["is_known_mule"].sum())
    positive_count = int(labels.sum())

    precision_at_k = true_positives / TOP_K
    recall_at_k = true_positives / positive_count

    all_mules_in_top_k = (
        set(top_k["account_id"]) >= mule_accounts
    )

    return {
        "seed": seed,
        "roc_auc": roc_auc,
        "average_precision": average_precision,
        "precision_at_3": precision_at_k,
        "recall_at_3": recall_at_k,
        "true_positives_at_3": true_positives,
        "all_mules_in_top_3": all_mules_in_top_k,
    }


def main() -> None:
    results = []

    print("MoneyMule Multi-Seed Anomaly Evaluation")
    print("=" * 55)

    for seed in SEEDS:
        metrics = evaluate_seed(seed)
        results.append(metrics)

        print(
            f"Seed {seed:02d} | "
            f"AUC: {metrics['roc_auc']:.3f} | "
            f"AP: {metrics['average_precision']:.3f} | "
            f"P@3: {metrics['precision_at_3']:.3f} | "
            f"Recall@3: {metrics['recall_at_3']:.3f} | "
            f"All top 3: {metrics['all_mules_in_top_3']}"
        )

    results_df = pd.DataFrame(results)

    metric_columns = [
        "roc_auc",
        "average_precision",
        "precision_at_3",
        "recall_at_3",
    ]

    print("\nAggregate Results")
    print("=" * 55)
    print(results_df[metric_columns].agg(["mean", "std"]).round(4))

    success_rate = results_df["all_mules_in_top_3"].mean()

    print(
        f"\nAll 3 mule accounts in top 3: "
        f"{success_rate:.1%} of datasets"
    )

    output_path = Path("reports")
    output_path.mkdir(exist_ok=True)

    results_df.to_csv(
        output_path / "multi_seed_anomaly_results.csv",
        index=False,
    )

    print("\nDetailed results saved to:")
    print("reports/multi_seed_anomaly_results.csv")


if __name__ == "__main__":
    main()
