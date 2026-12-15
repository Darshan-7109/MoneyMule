
from moneymule.anomaly import detect_account_anomalies
from moneymule.evaluation import evaluate_account_anomalies
from moneymule.synthetic import generate_synthetic_transactions

dataset = generate_synthetic_transactions(seed=42)

anomaly_result = detect_account_anomalies(
    dataset.transactions,
    contamination=0.05,
    random_state=42,
)

evaluation = evaluate_account_anomalies(
    anomaly_result,
    dataset.ground_truth,
)

print("\n=== MoneyMule Anomaly Evaluation ===")
print(f"ROC-AUC: {evaluation.roc_auc:.4f}")
print(f"Average Precision: {evaluation.average_precision:.4f}")
print(f"Precision@{evaluation.k}: {evaluation.precision_at_k:.4f}")
print(f"Recall@{evaluation.k}: {evaluation.recall_at_k:.4f}")
print(
    f"True positives in top {evaluation.k}: "
    f"{evaluation.true_positives_at_k}"
)
print(
    f"Known mule accounts: "
    f"{evaluation.known_positive_accounts}"
)

print("\n=== Ranked Accounts ===")
print(
    evaluation.ranked_accounts[
        [
            "account_id",
            "anomaly_score",
            "is_known_mule",
        ]
    ].head(20).to_string(index=False)
)
