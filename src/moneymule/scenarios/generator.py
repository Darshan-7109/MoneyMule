
"""Synthetic transaction scenarios for MoneyMule."""
from __future__ import annotations

import random
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Literal

Scenario = Literal[
    "pass_through",
    "multi_source_collection",
    "rapid_redistribution",
    "mixed_activity",
]

SCENARIOS = {
    "pass_through": "Rapid Pass-Through Network",
    "multi_source_collection": "Multi-Source Collection Pattern",
    "rapid_redistribution": "Rapid Fund Redistribution",
    "mixed_activity": "Mixed Legitimate and Anomalous Activity",
}


def generate_scenario_transactions(
    scenario: Scenario= "pass_through",
    *,
    seed: int = 42,
    transaction_count: int = 36,
) -> list[dict]:
    if scenario not in SCENARIOS:
        raise ValueError(f"Unsupported scenario: {scenario}")

    if not 12 <= transaction_count <= 120:
        raise ValueError("transaction_count must be between 12 and 120")

    rng = random.Random(seed)
    accounts = [f"SYN-{i:03d}" for i in range(1, 13)]
    hub = accounts[5]
    start = datetime(2026, 12, 1, 9, tzinfo=UTC)
    rows = []

    def add(sender, receiver, amount, minute):
        if sender == receiver:
            receiver = accounts[
                (accounts.index(receiver) + 1) % len(accounts)
            ]

        timestamp = start + timedelta(minutes=minute)

        rows.append({
            "transaction_id": f"SYN-TX-{len(rows)+1:04d}",
            "sender_account": sender,
            "receiver_account": receiver,
            "amount": str(Decimal(amount).quantize(Decimal("0.01"))),
            "currency": "INR",
            "timestamp": timestamp.isoformat(),
            "channel": rng.choice(
                ["UPI", "BANK_TRANSFER", "WALLET"]
            ),
            "transaction_type": "TRANSFER",
        })

    # Ordinary background transactions
    for i in range(8):
        sender, receiver = rng.sample(accounts[:5], 2)
        add(sender, receiver, rng.randint(250, 4200),
            i * 97 + rng.randint(0, 20))

    if scenario == "pass_through":
        for i in range(8):
            add(accounts[i % 5], hub,
                rng.randint(1800, 9500), 900 + i * 4)

        for i in range(8):
            add(hub, accounts[7 + (i % 4)],
                rng.randint(1500, 8800), 940 + i * 5)

    elif scenario == "multi_source_collection":
        for i in range(12):
            add(accounts[i % 5], hub,
                rng.randint(400, 5200), 700 + i * 13)

        for i, destination in enumerate(accounts[7:10]):
            add(hub, destination,
                rng.randint(5000, 15000), 1000 + i * 35)

    elif scenario == "rapid_redistribution":
        add(accounts[0], accounts[6], 24000, 1100)
        add(accounts[6], accounts[7], 7900, 1103)
        add(accounts[6], accounts[8], 8100, 1105)
        add(accounts[6], accounts[9], 7200, 1107)
        add(accounts[7], accounts[10], 6800, 1111)
        add(accounts[8], accounts[11], 6900, 1113)

        for i in range(6):
            add(accounts[2 + (i % 3)], accounts[6],
                rng.randint(500, 2500), 1050 + i * 7)

    else:
        for day in range(4):
            add(accounts[0], accounts[1], 3200,
                day * 1440 + 480)
            add(accounts[2], accounts[3], 1800,
                day * 1440 + 510)

        for i in range(5):
            add(accounts[i], hub,
                rng.randint(3000, 9000), 6200 + i * 3)

        for i, destination in enumerate(accounts[8:11]):
            add(hub, destination,
                rng.randint(2500, 7500), 6250 + i * 5)

    while len(rows) < transaction_count:
        sender, receiver = rng.sample(accounts, 2)
        add(sender, receiver, rng.randint(100, 6000),
            1300 + len(rows) * 31)

    rows = rows[:transaction_count]
    rows.sort(key=lambda row: row["timestamp"])

    for i, row in enumerate(rows, 1):
        row["transaction_id"] = f"SYN-TX-{i:04d}"

    return rows
