
"""Tests for Analyst Copilot orchestration."""

from unittest.mock import AsyncMock

import pytest

from moneymule.investigation.copilot_grounding import (
    CopilotGroundingError,
)
from moneymule.investigation.copilot_schemas import (
    CopilotFinding,
    CopilotResponse,
)
from moneymule.investigation.copilot_service import CopilotService


@pytest.fixture
def context():
    return {
        "account_id": "ACC-100",
        "transactions": [
            {"transaction_id": "TX-001"},
        ],
    }


@pytest.fixture
def response():
    return CopilotResponse(
        account_id="ACC-100",
        summary="Activity warrants further review.",
        findings=[
            CopilotFinding(
                title="Unusual activity",
                explanation="The activity may warrant additional investigation.",
                supporting_transaction_ids=["TX-001"],
                uncertainty="There may be a legitimate explanation.",
            )
        ],
        alternative_explanations=["Normal account usage"],
        recommended_actions=["Review transaction details"],
        limitations=["Limited supplied context"],
        requires_human_review=True,
    )


@pytest.fixture
def service(context, response):
    provider = AsyncMock()
    provider.generate.return_value = response

    context_builder = lambda _: context

    return CopilotService(
        provider=provider,
        context_builder=context_builder,
    ), provider


@pytest.mark.asyncio
async def test_service_returns_validated_response(service, response):
    copilot, provider = service

    result = await copilot.generate({"raw": "investigation"})

    assert result is response
    provider.generate.assert_awaited_once()


@pytest.mark.asyncio
async def test_service_passes_built_context_to_provider(service, context):
    copilot, provider = service

    await copilot.generate({"raw": "investigation"})

    provider.generate.assert_awaited_once_with(context)


@pytest.mark.asyncio
async def test_service_rejects_ungrounded_response(service):
    copilot, provider = service

    provider.generate.return_value.account_id = "ACC-999"

    with pytest.raises(CopilotGroundingError):
        await copilot.generate({"raw": "investigation"})


@pytest.mark.asyncio
async def test_service_rejects_invalid_context_builder_output(response):
    provider = AsyncMock()
    provider.generate.return_value = response

    copilot = CopilotService(
        provider=provider,
        context_builder=lambda _: None,
    )

    with pytest.raises(TypeError, match="dictionary"):
        await copilot.generate({"raw": "investigation"})

    provider.generate.assert_not_awaited()


@pytest.mark.asyncio
async def test_provider_error_propagates(service):
    copilot, provider = service
    provider.generate.side_effect = RuntimeError("Provider unavailable")

    with pytest.raises(RuntimeError, match="Provider unavailable"):
        await copilot.generate({"raw": "investigation"})

@pytest.mark.asyncio
async def test_service_rejects_fabricated_transaction_reference(service):
    copilot, provider = service

    provider.generate.return_value.findings[0].supporting_transaction_ids = [
        "TX-FABRICATED"
    ]

    with pytest.raises(
        CopilotGroundingError,
        match="transaction ID",
    ):
        await copilot.generate({"raw": "investigation"})
