import json
import random
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pandas as pd


@dataclass
class SyntheticDataset:
    transactions: pd.DataFrame
    ground_truth: dict


def generate_synthetic_transactions(
    seed: int = 42,
    normal_accounts: int = 40,
    background_transactions: int = 500,
) -> SyntheticDataset:
    """Generate reproducible synthetic transaction data with injected patterns."""

    if normal_accounts < 20:
        raise ValueError("At least 20 normal accounts are required.")

    if background_transactions < 0:
        raise ValueError("Background transaction count cannot be negative.")

    rng = random.Random(seed)

    accounts = [f"ACC_{i:04d}" for i in range(normal_accounts)]
    mule_accounts = ["MULE_001", "MULE_002", "MULE_003"]

    records = []
    suspicious_transaction_ids = []
    transaction_counter = 0

    start_time = datetime(2026, 1, 1, tzinfo=UTC)

    def add_transaction(sender, receiver, amount, timestamp, suspicious=False):
        nonlocal transaction_counter

        transaction_counter += 1

        transaction_id = f"TX_{transaction_counter:07d}"

        record = {
            "transaction_id": transaction_id,
            "sender_account": sender,
            "receiver_account": receiver,
            "amount": f"{amount:.2f}",
            "currency": "INR",
            "timestamp": timestamp.isoformat(),
            "channel": rng.choice(["UPI", "BANK_TRANSFER", "WALLET"]),
            "transaction_type": "TRANSFER",
        }

        records.append(record)

        if suspicious:
            suspicious_transaction_ids.append(transaction_id)

    # ---------------------------------------------------------
    # 1. Background activity
    # ---------------------------------------------------------

    for _ in range(background_transactions):
        sender, receiver = rng.sample(accounts, 2)

        timestamp = start_time + timedelta(
            days=rng.randint(0, 29),
            seconds=rng.randint(0, 86399),
        )

        amount = round(rng.uniform(100, 15000), 2)

        add_transaction(
            sender,
            receiver,
            amount,
            timestamp,
        )

    # ---------------------------------------------------------
    # 2. Funnel pattern: multiple accounts -> mule -> recipients
    # ---------------------------------------------------------

    mule_1 = mule_accounts[0]
    funnel_time = start_time + timedelta(days=10, hours=10)

    funnel_sources = rng.sample(accounts, 5)
    funnel_destinations = rng.sample(
        [a for a in accounts if a not in funnel_sources],
        5,
    )

    for i, source in enumerate(funnel_sources):
        add_transaction(
            source,
            mule_1,
            rng.uniform(2500, 8000),
            funnel_time + timedelta(minutes=i * 3),
            suspicious=True,
        )

    for i, destination in enumerate(funnel_destinations):
        add_transaction(
            mule_1,
            destination,
            rng.uniform(2000, 7500),
            funnel_time + timedelta(minutes=20 + i * 3),
            suspicious=True,
        )

    # ---------------------------------------------------------
    # 3. Rapid pass-through pattern
    # ---------------------------------------------------------

    mule_2 = mule_accounts[1]
    source, destination = rng.sample(accounts, 2)

    pass_time = start_time + timedelta(days=15, hours=14)
    pass_amount = round(rng.uniform(4000, 12000), 2)

    add_transaction(
        source,
        mule_2,
        pass_amount,
        pass_time,
        suspicious=True,
    )

    add_transaction(
        mule_2,
        destination,
        pass_amount * 0.97,
        pass_time + timedelta(minutes=5),
        suspicious=True,
    )

    # ---------------------------------------------------------
    # 4. Burst-and-drain pattern
    # ---------------------------------------------------------

    mule_3 = mule_accounts[2]
    burst_sources = rng.sample(accounts, 4)
    burst_time = start_time + timedelta(days=20, hours=18)

    for i, source in enumerate(burst_sources):
        add_transaction(
            source,
            mule_3,
            rng.uniform(1000, 5000),
            burst_time + timedelta(minutes=i),
            suspicious=True,
        )

    add_transaction(
        mule_3,
        rng.choice([a for a in accounts if a not in burst_sources]),
        rng.uniform(3500, 15000),
        burst_time + timedelta(minutes=10),
        suspicious=True,
    )

    dataframe = pd.DataFrame(records)

    dataframe = dataframe.sort_values("timestamp").reset_index(drop=True)

    ground_truth = {
        "seed": seed,
        "mule_accounts": mule_accounts,
        "suspicious_transaction_ids": suspicious_transaction_ids,
        "typologies": {
            "MULE_001": "funnel",
            "MULE_002": "rapid_pass_through",
            "MULE_003": "burst_and_drain",
        },
    }

    return SyntheticDataset(
        transactions=dataframe,
        ground_truth=ground_truth,
    )


def save_synthetic_dataset(
    dataset: SyntheticDataset,
    output_dir: str | Path,
) -> None:
    """Save transaction data and ground truth separately."""

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    dataset.transactions.to_csv(
        output_dir / "synthetic_transactions.csv",
        index=False,
    )

    with open(
        output_dir / "ground_truth.json",
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            dataset.ground_truth,
            file,
            indent=2,
        )
