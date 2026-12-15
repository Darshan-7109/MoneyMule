
"""Orchestration service for the MoneyMule Analyst Copilot."""

from collections.abc import Callable
from typing import Any, Protocol

from moneymule.investigation.copilot_grounding import (
    validate_copilot_response,
)
from moneymule.investigation.copilot_schemas import CopilotResponse


class CopilotProvider(Protocol):
    """Interface required from an LLM provider."""

    async def generate(
        self,
        context: dict[str, Any],
    ) -> CopilotResponse:
        """Generate a structured Copilot response."""


ContextBuilder = Callable[[dict[str, Any]], dict[str, Any]]


class CopilotService:
    """Coordinate context preparation, generation, and grounding."""

    def __init__(
        self,
        *,
        provider: CopilotProvider,
        context_builder: ContextBuilder,
    ) -> None:
        self.provider = provider
        self.context_builder = context_builder

    async def generate(
        self,
        investigation_data: dict[str, Any],
    ) -> CopilotResponse:
        """Generate and validate a Copilot response."""

        context = self.context_builder(investigation_data)

        if not isinstance(context, dict):
            raise TypeError("Copilot context builder must return a dictionary.")

        response = await self.provider.generate(context)

        validated_response = validate_copilot_response(
            response,
            context,
        )

        return validated_response
