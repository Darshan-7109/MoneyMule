
"""Request schemas for the MoneyMule API."""

from typing import Literal

from pydantic import BaseModel, Field

from moneymule.schemas import Transaction


class InvestigationRequest(BaseModel):
    """Request body containing transactions to investigate."""

    transactions: list[Transaction] = Field(min_length=1)

class SyntheticInvestigationRequest(BaseModel):
    """Request to generate a synthetic investigation."""

    scenario: Literal[
        "pass_through",
        "multi_source_collection",
        "rapid_redistribution",
        "mixed_activity",
    ] = "pass_through"

    seed: int = Field(
        default=42,
        ge=0,
        le=2_147_483_647,
    )

    transaction_count: int = Field(
        default=36,
        ge=12,
        le=120,
    )