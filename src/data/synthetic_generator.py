
import random
from datetime import datetime, timedelta

import pandas as pd


def generate_synthetic_transactions(
    num_accounts: int = 100,
    num_transactions: int = 1000,
    seed: int = 42,
) -> pd.DataFrame:
    """
    Generate synthetic financial transactions for MoneyMule.

    This dataset is intended for prototyping and testing,
    not for representing real financial activity.
    """

    random.seed(seed)

    accounts = [f"A{i:04d}" for i in range(1, num_accounts + 1)]

    start_time = datetime(2026, 1, 1)

    transactions = []

    for i in range(num_transactions):
        sender = random.choice(accounts)
        receiver = random.choice(accounts)

        while receiver == sender:
            receiver = random.choice(accounts)

        amount = round(random.uniform(100, 15000), 2)

        timestamp = start_time + timedelta(
            minutes=random.randint(0, 60 * 24 * 30)
        )

        transactions.append(
            {
                "transaction_id": f"TX{i + 1:06d}",
                "sender": sender,
                "receiver": receiver,
                "amount": amount,
                "timestamp": timestamp,
                "channel": random.choice(
                    ["UPI", "NEFT", "IMPS", "RTGS"]
                ),
            }
        )

    df = pd.DataFrame(transactions)

    df = df.sort_values("timestamp").reset_index(drop=True)

    return df


if __name__ == "__main__":
    df = generate_synthetic_transactions()

    print(df.head(10))
    print("\nTotal transactions:", len(df))

    df.to_csv(
        "data/raw/transactions.csv",
        index=False,
    )

    print("\nDataset saved successfully!")
