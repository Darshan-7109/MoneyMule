from datetime import UTC, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Transaction(BaseModel):
    """Validated representation of a financial transaction."""

    model_config = ConfigDict(
        frozen=True,
        str_strip_whitespace=True,
    )

    transaction_id: str = Field(min_length=1)
    sender_account: str = Field(min_length=1)
    receiver_account: str = Field(min_length=1)

    amount: Decimal = Field(gt=0, max_digits=20, decimal_places=4)
    currency: str = Field(min_length=3, max_length=3)

    timestamp: datetime

    channel: Literal[
        "UPI",
        "BANK_TRANSFER",
        "CARD",
        "CASH",
        "WALLET",
        "OTHER",
    ]

    transaction_type: Literal[
        "TRANSFER",
        "DEPOSIT",
        "WITHDRAWAL",
        "PAYMENT",
    ]

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        value = value.upper()

        if not value.isalpha():
            raise ValueError("Currency must contain alphabetic characters")

        return value

    @field_validator("timestamp")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Timestamp must include timezone information")

        return value.astimezone(UTC)

    @model_validator(mode="after")
    def validate_accounts(self):
        if self.sender_account == self.receiver_account:
            raise ValueError("Sender and receiver cannot be the same account")

        return self
