
from importlib import import_module
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from moneymule.investigation.copilot_grounding import CopilotGroundingError
from moneymule.investigation.copilot_provider import CopilotProviderError
from moneymule.investigation.copilot_schemas import CopilotResponse

api_module = import_module("moneymule.api.app")

client = TestClient(api_module.app)


def sample_assessment():
    return {
        "account_id": "ACC-001",
        "risk": {
            "score": 75,
            "priority": "high",
            "requires_human_review": True,
        },
        "explanation": {
            "overall_summary": "Suspicious transaction pattern detected",
            "findings": [],
            "limitations": [],
        },
        "evidence": {
            "transactions": [],
            "temporal_sequences": [],
        },
    }


class FakeProvider:
    def __init__(self):
        self.generate = AsyncMock(
            return_value=CopilotResponse(
                account_id="ACC-001",
                summary="Evidence requires further review.",
                findings=[],
                alternative_explanations=[],
                recommended_actions=[],
                limitations=[],
                requires_human_review=True,
            )
        )
        self.close = AsyncMock()


def test_copilot_endpoint_success(monkeypatch):
    assessment = sample_assessment()

    monkeypatch.setattr(
        api_module,
        "get_investigation",
        lambda investigation_id: {
            "result": {"accounts": [assessment]}
        },
    )

    provider = FakeProvider()

    monkeypatch.setattr(
        api_module,
        "create_copilot_provider",
        lambda: provider,
    )

    response = client.post(
        "/investigations/INV-001/accounts/ACC-001/copilot"
    )

    assert response.status_code == 200
    assert response.json()["account_id"] == "ACC-001"
    assert response.json()["requires_human_review"] is True

    provider.generate.assert_awaited_once()
    provider.close.assert_awaited_once()


def test_copilot_investigation_not_found(monkeypatch):
    monkeypatch.setattr(
        api_module,
        "get_investigation",
        lambda investigation_id: None,
    )

    response = client.post(
        "/investigations/INV-MISSING/accounts/ACC-001/copilot"
    )

    assert response.status_code == 404


def test_copilot_account_not_found(monkeypatch):
    monkeypatch.setattr(
        api_module,
        "get_investigation",
        lambda investigation_id: {
            "result": {"accounts": []}
        },
    )

    response = client.post(
        "/investigations/INV-001/accounts/ACC-MISSING/copilot"
    )

    assert response.status_code == 404

def test_copilot_provider_initialization_failure(monkeypatch):
    monkeypatch.setattr(
        api_module,
        "get_investigation",
        lambda investigation_id: {
            "result": {"accounts": [sample_assessment()]}
        },
    )

    monkeypatch.setattr(
        api_module,
        "create_copilot_provider",
        lambda: (_ for _ in ()).throw(
            CopilotProviderError("Provider unavailable")
        ),
    )

    response = client.post(
        "/investigations/INV-001/accounts/ACC-001/copilot"
    )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Analyst Copilot is currently unavailable"
    )


def test_copilot_generation_failure_returns_503(monkeypatch):
    monkeypatch.setattr(
        api_module,
        "get_investigation",
        lambda investigation_id: {
            "result": {"accounts": [sample_assessment()]}
        },
    )

    provider = FakeProvider()
    provider.generate.side_effect = CopilotProviderError(
        "Gemini request failed"
    )

    monkeypatch.setattr(
        api_module,
        "create_copilot_provider",
        lambda: provider,
    )

    response = client.post(
        "/investigations/INV-001/accounts/ACC-001/copilot"
    )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Analyst Copilot is currently unavailable"
    )
    provider.close.assert_awaited_once()


def test_copilot_grounding_failure_returns_502(monkeypatch):
    monkeypatch.setattr(
        api_module,
        "get_investigation",
        lambda investigation_id: {
            "result": {"accounts": [sample_assessment()]}
        },
    )

    provider = FakeProvider()

    class FailingCopilotService:
        def __init__(self, provider, context_builder):
            pass

        async def generate(self, assessment):
            raise CopilotGroundingError(
                "Ungrounded response"
            )

    monkeypatch.setattr(
        api_module,
        "create_copilot_provider",
        lambda: provider,
    )

    monkeypatch.setattr(
        api_module,
        "CopilotService",
        FailingCopilotService,
    )

    response = client.post(
        "/investigations/INV-001/accounts/ACC-001/copilot"
    )

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "Copilot response failed evidence validation"
    )
    provider.close.assert_awaited_once()
