"""Structured response schemas for the MoneyMule Analyst Copilot."""

from pydantic import BaseModel, Field


class CopilotFinding(BaseModel):
    """An AI interpretation grounded in investigation evidence."""

    title: str = Field(description="Short finding title")

    explanation: str = Field(
        description="Evidence-grounded interpretation of the finding"
    )

    supporting_transaction_ids: list[str] = Field(
        default_factory=list,
        description="Transaction IDs supporting this interpretation",
    )

    uncertainty: str = Field(
        description="Important uncertainty or alternative interpretation"
    )


class CopilotResponse(BaseModel):
    """Structured Analyst Copilot response."""

    account_id: str

    summary: str = Field(
        description="Concise summary of the investigation"
    )

    findings: list[CopilotFinding] = Field(
        default_factory=list
    )

    alternative_explanations: list[str] = Field(
        default_factory=list,
        description="Plausible legitimate explanations",
    )

    recommended_actions: list[str] = Field(
        default_factory=list,
        description="Suggested investigative actions for a human analyst",
    )

    limitations: list[str] = Field(
        default_factory=list,
        description="Data limitations and interpretation constraints",
    )

    requires_human_review: bool = True