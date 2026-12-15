
"""Gemini provider adapter for the MoneyMule Analyst Copilot."""

import json
import logging
import os
from typing import Any

from google import genai
from google.genai import types

from moneymule.investigation.copilot_prompt import COPILOT_SYSTEM_PROMPT
from moneymule.investigation.copilot_schemas import CopilotResponse

logger = logging.getLogger(__name__)

class CopilotProviderError(Exception):
    """Raised when the LLM provider cannot return a valid Copilot response."""


class GeminiCopilot:
    """Generate structured investigation explanations using Gemini."""

    def __init__(self, *, api_key: str, model: str) -> None:
        if not api_key.strip():
            raise ValueError("Gemini API key cannot be empty")

        if not model.strip():
            raise ValueError("Gemini model cannot be empty")

        self.client = genai.Client(api_key=api_key)
        self.model = model

    async def generate(
        self,
        context: dict[str, Any],
    ) -> CopilotResponse:
        """Generate a structured response grounded in investigation context."""

        serialized_context = json.dumps(
            context,
            ensure_ascii=False,
            separators=(",", ":"),
        )

        try:
            response = await self.client.aio.models.generate_content(
                model=self.model,
                contents=(
                    "Analyze this financial investigation context. "
                    "Follow the system instructions and use only supplied evidence.\n\n"
                    f"{serialized_context}"
                ),
                config=types.GenerateContentConfig(
                    system_instruction=COPILOT_SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    response_schema=CopilotResponse,
                    temperature=0.2,
                ),
            )
        except Exception as exc:
            logger.exception(
        "Gemini API request failed. Model=%s ErrorType=%s",
        self.model,
        type(exc).__name__,
            )
            raise CopilotProviderError(
            "Gemini failed to generate a Copilot response."
            ) from exc

        try:
            if response.parsed is not None:
                return CopilotResponse.model_validate(response.parsed)

            if response.text:
                return CopilotResponse.model_validate_json(response.text)

            raise ValueError("Gemini returned an empty response")

        except (ValueError, TypeError) as exc:
            raise CopilotProviderError(
                "Gemini returned an invalid structured response."
            ) from exc

    async def close(self) -> None:
        """Close the Gemini asynchronous client."""

        await self.client.aio.aclose()


def create_copilot_provider() -> GeminiCopilot:
    """Create a provider from environment configuration."""

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model = os.getenv("MONEYMULE_LLM_MODEL", "").strip()

    if not api_key:
        raise CopilotProviderError(
            "Configure the GEMINI_API_KEY environment variable."
        )

    if not model:
        raise CopilotProviderError(
            "Configure the MONEYMULE_LLM_MODEL environment variable."
        )

    return GeminiCopilot(api_key=api_key, model=model)
