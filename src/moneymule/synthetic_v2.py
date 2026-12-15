
import random
from datetime import UTC, datetime, timedelta

import pandas as pd


def generate_synthetic_dataset_v2(
    seed: int = 42,
    normal_accounts: int = 250,
    background_transactions: int = 5000,
    suspicious_scenarios: int = 30,
):
    """Generate noisy, reproducible synthetic financial networks."""

    if normal_accounts < 30:
        raise ValueError("At least 30 normal accounts are required.")

    if background_transactions < 0 or suspicious_scenarios < 1:
        raise ValueError("Invalid transaction/scenario configuration.")

    rng = random.Random(seed)
    start = datetime(2026, 1, 1, tzinfo=UTC)

    accounts = [f"ACC_{i:05d}" for i in range(normal_accounts)]

    profiles = {
        account: rng.choice(
            ["ordinary", "merchant", "high_activity", "family_hub"]
        )
        for account in accounts
    }

    records = []
    suspicious_tx_ids = set()
    suspicious_accounts = {}
    scenario_labels = {}
    counter = 0

    def add_tx(sender, receiver, amount, timestamp, scenario=None):
        nonlocal counter

        if sender == receiver:
            return

        counter += 1
        tx_id = f"TX_{counter:08d}"

        records.append(
            {
                "transaction_id": tx_id,
                "sender_account": sender,
                "receiver_account": receiver,
                "amount": f"{amount:.2f}",
                "currency": "INR",
                "timestamp": timestamp.isoformat(timespec="microseconds"),
                "channel": rng.choice(
                    ["UPI", "BANK_TRANSFER", "WALLET", "CARD"]
                ),
                "transaction_type": "TRANSFER",
            }
        )

        if scenario:
            suspicious_tx_ids.add(tx_id)
            scenario_labels[tx_id] = scenario

    # --------------------------------------------------
    # Legitimate background behavior
    # --------------------------------------------------

    for _ in range(background_transactions):
        sender, receiver = rng.sample(accounts, 2)
        sender_profile = profiles[sender]

        if sender_profile == "merchant":
            amount = rng.lognormvariate(7.5, 0.8)
        elif sender_profile == "high_activity":
            amount = rng.uniform(50, 25000)
        else:
            amount = rng.lognormvariate(6.5, 0.9)

        amount = min(max(amount, 50), 150000)

        timestamp = start + timedelta(
            days=rng.randint(0, 89),
            seconds=rng.randint(0, 86399),
        )

        add_tx(sender, receiver, amount, timestamp)

    # --------------------------------------------------
    # Inject suspicious network scenarios
    # --------------------------------------------------

    typologies = [
        "collection_funnel",
        "rapid_pass_through",
        "dispersal",
        "multi_hop_chain",
        "burst_and_drain",
    ]

    for scenario_num in range(suspicious_scenarios):
        typology = rng.choice(typologies)
        mule = f"SYN_MULE_{scenario_num:04d}"

        if typology != "multi_hop_chain":
            suspicious_accounts[mule] = typology

        scenario_time = start + timedelta(
            days=rng.randint(5, 85),
            hours=rng.randint(0, 23),
            minutes=rng.randint(0, 59),
        )

        sources = rng.sample(accounts, 6)
        destinations = rng.sample(accounts, 6)
        base_amount = rng.uniform(500, 18000)

        if typology == "collection_funnel":
            for source in sources[: rng.randint(3, 6)]:
                add_tx(
                    source,
                    mule,
                    base_amount * rng.uniform(0.4, 1.5),
                    scenario_time + timedelta(minutes=rng.randint(0, 90)),
                    typology,
                )

            for destination in destinations[: rng.randint(2, 5)]:
                add_tx(
                    mule,
                    destination,
                    base_amount * rng.uniform(0.5, 1.4),
                    scenario_time + timedelta(hours=rng.uniform(1, 12)),
                    typology,
                )

        elif typology == "rapid_pass_through":
            source, destination = rng.sample(accounts, 2)
            incoming = base_amount * rng.uniform(0.7, 1.3)

            add_tx(source, mule, incoming, scenario_time, typology)

            add_tx(
                mule,
                destination,
                incoming * rng.uniform(0.75, 0.99),
                scenario_time + timedelta(minutes=rng.randint(2, 180)),
                typology,
            )

        elif typology == "dispersal":
            source = rng.choice(accounts)

            add_tx(
                source,
                mule,
                base_amount * 4,
                scenario_time,
                typology,
            )

            for destination in destinations[: rng.randint(3, 6)]:
                add_tx(
                    mule,
                    destination,
                    base_amount * rng.uniform(0.3, 1.4),
                    scenario_time + timedelta(minutes=rng.randint(5, 240)),
                    typology,
                )

        elif typology == "multi_hop_chain":
            chain = [
                rng.choice(accounts),
                mule,
                f"SYN_CHAIN_{scenario_num}_1",
                f"SYN_CHAIN_{scenario_num}_2",
                rng.choice(accounts),
            ]

            # Ensure distinct endpoints.
            while chain[-1] == chain[0]:
                chain[-1] = rng.choice(accounts)

            # Label actual intermediary nodes only.
            for node in chain[1:-1]:
                suspicious_accounts[node] = typology

            for i in range(len(chain) - 1):
                add_tx(
                    chain[i],
                    chain[i + 1],
                    base_amount * rng.uniform(0.75, 1.2),
                    scenario_time + timedelta(minutes=i * 15),
                    typology,
                )

        elif typology == "burst_and_drain":
            for source in sources[: rng.randint(3, 6)]:
                add_tx(
                    source,
                    mule,
                    base_amount * rng.uniform(0.2, 0.9),
                    scenario_time + timedelta(minutes=rng.randint(0, 45)),
                    typology,
                )

            add_tx(
                mule,
                rng.choice(destinations),
                base_amount * rng.uniform(1.5, 4.0),
                scenario_time + timedelta(minutes=rng.randint(30, 180)),
                typology,
            )

    df = pd.DataFrame(records)
    df = df.sort_values("timestamp").reset_index(drop=True)

    # --------------------------------------------------
    # Ground-truth integrity checks
    # --------------------------------------------------

    observed_accounts = set(df["sender_account"]) | set(df["receiver_account"])
    labeled_accounts = set(suspicious_accounts)

    missing_labels = labeled_accounts - observed_accounts

    if missing_labels:
        raise RuntimeError(
            f"Ground-truth accounts absent from transactions: {missing_labels}"
        )

    if df["transaction_id"].duplicated().any():
        raise RuntimeError("Duplicate transaction IDs generated.")

    if (df["sender_account"] == df["receiver_account"]).any():
        raise RuntimeError("Self-transfer generated.")

    ground_truth = {
        "seed": seed,
        "suspicious_accounts": suspicious_accounts,
        "suspicious_transaction_ids": sorted(suspicious_tx_ids),
        "transaction_typologies": scenario_labels,
        "benign_account_profiles": profiles,
    }

    return df, ground_truth
