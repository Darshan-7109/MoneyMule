
"""Grounding validation for MoneyMule Analyst Copilot responses."""

from typing import Any

from moneymule.investigation.copilot_schemas import CopilotResponse


class CopilotGroundingError(ValueError):
    """Raised when a Copilot response references unsupported evidence."""



def _collect_transaction_ids(value: Any) -> set[str]:
    """Recursively collect non-empty transaction IDs explicitly present."""

    transaction_ids: set[str] = set()

    if isinstance(value, dict):
        for key, item in value.items():
            if key == "transaction_id" and isinstance(item, str):
                if item.strip():
                    transaction_ids.add(item)

            elif key == "transaction_ids" and isinstance(item, list):
                transaction_ids.update(
                    transaction_id
                    for transaction_id in item
                    if isinstance(transaction_id, str)
                    and transaction_id.strip()
                )

            else:
                transaction_ids.update(_collect_transaction_ids(item))

    elif isinstance(value, list):
        for item in value:
            transaction_ids.update(_collect_transaction_ids(item))

    return transaction_ids


def validate_copilot_response(
    response: CopilotResponse,
    context: dict[str, Any],
) -> CopilotResponse:
    """Reject account mismatches and unsupported transaction references."""

    expected_account_id = context.get("account_id")

    if not isinstance(expected_account_id, str):
        raise CopilotGroundingError(
            "Investigation context has no valid account_id."
        )

    if response.account_id != expected_account_id:
        raise CopilotGroundingError(
            "Copilot response account_id does not match investigation context."
        )

    known_transaction_ids = _collect_transaction_ids(context)

    for finding in response.findings:
        for transaction_id in finding.supporting_transaction_ids:
            if transaction_id not in known_transaction_ids:
                raise CopilotGroundingError(
                    "Copilot referenced a transaction ID absent from "
                    "investigation context."
                )

    return response
