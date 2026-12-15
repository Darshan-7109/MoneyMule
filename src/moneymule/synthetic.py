"""Backward-compatible synthetic dataset exports."""

from moneymule.synthetic_dataset import (
    SyntheticDataset,
    generate_synthetic_transactions,
    save_synthetic_dataset,
)

__all__ = [
    "SyntheticDataset",
    "generate_synthetic_transactions",
    "save_synthetic_dataset",
]