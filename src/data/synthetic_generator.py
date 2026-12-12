
import random
from datetime import datetime, timedelta

import pandas as pd


def generate_synthetic_transactions(
    num_accounts: int = 100,
    num_normal_transactions: int = 800,
    seed: int = 42,
):
    random.seed(seed)

    if num_accounts < 30:
        raise ValueError("Use at least 30 accounts.")

    accounts = [f"A{i:04d}" for i in range(1, num_accounts + 1)]

    # Reserve accounts for controlled suspicious scenarios.
    normal_accounts = accounts[15:]
    start_time = datetime(2026, 1, 1)

    transactions = []
    ground_truth = []

    def add_transaction(sender, receiver, amount, timestamp):
        transactions.append(
            {
                "transaction_id": f"TX{len(transactions) + 1:06d}",
                "sender": sender,
                "receiver": receiver,
                "amount": round(amount, 2),
                "timestamp": timestamp,
                "channel": random.choice(
                    ["UPI", "NEFT", "IMPS", "RTGS"]
                ),
            }
        )

    def add_truth(account, scenario, role):
        ground_truth.append(
            {
                "account_id": account,
                "scenario": scenario,
                "role": role,
            }
        )

    # --------------------------------------------------
    # 1. Normal customer activity
    # --------------------------------------------------
    for _ in range(num_normal_transactions):
        sender = random.choice(normal_accounts)
        receiver = random.choice(normal_accounts)

        while receiver == sender:
            receiver = random.choice(normal_accounts)

        timestamp = start_time + timedelta(
            minutes=random.randint(0, 60 * 24 * 30)
        )

        amount = random.uniform(100, 15000)

        add_transaction(sender, receiver, amount, timestamp)

    # --------------------------------------------------
    # 2. Many-to-one collection scenario
    # --------------------------------------------------
    collection_sources = accounts[0:4]
    collection_hub = accounts[4]
    collection_forward = accounts[5]

    base = start_time + timedelta(days=5, hours=10)

    for i, source in enumerate(collection_sources):
        add_transaction(
            source,
            collection_hub,
            random.randint(8000, 18000),
            base + timedelta(minutes=i * 3),
        )

        add_truth(source, "collection", "source")

    add_transaction(
        collection_hub,
        collection_forward,
        48000,
        base + timedelta(minutes=20),
    )

    add_truth(collection_hub, "collection", "collection_hub")
    add_truth(collection_forward, "collection", "forward_receiver")

    # --------------------------------------------------
    # 3. Rapid pass-through chain
    # --------------------------------------------------
    chain = accounts[6:10]
    base = start_time + timedelta(days=10, hours=14)

    for i in range(len(chain) - 1):
        add_transaction(
            chain[i],
            chain[i + 1],
            25000 - i * 1500,
            base + timedelta(minutes=i * 4),
        )

    for i, account in enumerate(chain):
        role = "origin" if i == 0 else (
            "destination" if i == len(chain) - 1 else "pass_through"
        )
        add_truth(account, "rapid_pass_through", role)

    # --------------------------------------------------
    # 4. Consolidation and redistribution
    # --------------------------------------------------
    sources = accounts[10:13]
    consolidation_account = accounts[13]
    distribution_account = accounts[14]

    base = start_time + timedelta(days=18, hours=9)

    for i, source in enumerate(sources):
        add_transaction(
            source,
            consolidation_account,
            12000 + i * 3000,
            base + timedelta(minutes=i * 5),
        )

        add_truth(source, "consolidation", "source")

    add_transaction(
        consolidation_account,
        distribution_account,
        40000,
        base + timedelta(minutes=25),
    )

    add_transaction(
        distribution_account,
        random.choice(normal_accounts),
        18000,
        base + timedelta(minutes=32),
    )

    add_transaction(
        distribution_account,
        random.choice(normal_accounts),
        17000,
        base + timedelta(minutes=36),
    )

    add_truth(
        consolidation_account,
        "consolidation",
        "consolidator",
    )

    add_truth(
        distribution_account,
        "consolidation",
        "distributor",
    )

    # --------------------------------------------------
    # Finalize
    # --------------------------------------------------
    df = pd.DataFrame(transactions)

    df = df.sort_values("timestamp").reset_index(drop=True)

    truth_df = pd.DataFrame(ground_truth).drop_duplicates()

    return df, truth_df


if __name__ == "__main__":
    transactions, ground_truth = generate_synthetic_transactions()

    transactions.to_csv(
        "data/raw/transactions.csv",
        index=False,
    )

    ground_truth.to_csv(
        "data/processed/ground_truth_accounts.csv",
        index=False,
    )

    print("Synthetic dataset generated!")
    print("Transactions:", len(transactions))
    print("Accounts:", transactions["sender"].nunique())
    print("\nTransaction preview:")
    print(transactions.head())

    print("\nGround truth:")
    print(ground_truth)
