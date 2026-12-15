from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.impute import SimpleImputer

from moneymule.features import build_account_features


@dataclass(frozen=True)
class AnomalyDetectionResult:
    account_scores: pd.DataFrame
    feature_names: tuple[str, ...]
    contamination: float
    model: IsolationForest


def detect_account_anomalies(
    transactions: pd.DataFrame,
    contamination: float = 0.05,
    random_state: int = 42,
) -> AnomalyDetectionResult:
    """
    Rank accounts by unusual behavioral features using Isolation Forest.

    anomaly_score is a relative anomaly ranking score, not a fraud probability.
    """
    if not 0 < contamination <= 0.5:
        raise ValueError("contamination must be greater than 0 and <= 0.5")

    account_features = build_account_features(transactions)

    if account_features.empty:
        raise ValueError("No account features available for anomaly detection")

    if len(account_features) < 2:
        raise ValueError("At least two accounts are required")

    numeric_features = account_features.select_dtypes(include=[np.number]).copy()

    numeric_features = numeric_features.replace(
        [np.inf, -np.inf],
        np.nan,
    )

    numeric_features = numeric_features.dropna(
        axis=1,
        how="all",
    )

    if numeric_features.empty:
        raise ValueError("No usable numeric features found")

    imputer = SimpleImputer(strategy="median")
    feature_matrix = imputer.fit_transform(numeric_features)

    model = IsolationForest(
        n_estimators=200,
        contamination=contamination,
        random_state=random_state,
    )

    model.fit(feature_matrix)

    # Lower raw score_samples values indicate more anomalous observations.
    anomaly_scores = -model.score_samples(feature_matrix)

    predictions = model.predict(feature_matrix)

    results = pd.DataFrame(
        {
            "account_id": account_features.index.astype(str),
            "anomaly_score": anomaly_scores,
            "is_anomaly": predictions == -1,
        }
    )

    results = results.sort_values(
        "anomaly_score",
        ascending=False,
    ).reset_index(drop=True)

    results["anomaly_rank"] = np.arange(1, len(results) + 1)

    results = results[
        [
            "account_id",
            "anomaly_score",
            "anomaly_rank",
            "is_anomaly",
        ]
    ]

    return AnomalyDetectionResult(
        account_scores=results,
        feature_names=tuple(numeric_features.columns),
        contamination=contamination,
        model=model,
    )
