
"""JSON serialization for investigator-facing assessments."""

import json
import math
from dataclasses import fields, is_dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any

from moneymule.investigation.assessment import (
    AccountInvestigationAssessment,
    build_run_assessments,
)
from moneymule.investigation.engine import InvestigationRun


def to_jsonable(value: Any) -> Any:
    """Convert supported Python objects into strict JSON-compatible values."""

    if value is None or isinstance(value, (str, bool, int)):
        return value

    if isinstance(value, Decimal):
        return str(value)

    if isinstance(value, Enum):
        return to_jsonable(value.value)

    if isinstance(value, (datetime, date)):
        return value.isoformat()

    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("Non-finite floats cannot be serialized.")
        return value

    if is_dataclass(value) and not isinstance(value, type):
        return {
            field.name: to_jsonable(getattr(value, field.name))
            for field in fields(value)
        }

    if isinstance(value, dict):
        return {
            str(key): to_jsonable(item)
            for key, item in value.items()
        }

    if isinstance(value, (tuple, list)):
        return [to_jsonable(item) for item in value]

    if isinstance(value, (set, frozenset)):
        converted = [to_jsonable(item) for item in value]
        return sorted(converted, key=repr)

    raise TypeError(
        f"Unsupported serialization type: {type(value).__name__}"
    )


def assessment_to_dict(
    assessment: AccountInvestigationAssessment,
) -> dict[str, Any]:
    """Convert an account assessment into a JSON-compatible dictionary."""

    result = to_jsonable(assessment)

    if not isinstance(result, dict):
        raise TypeError("Assessment serialization did not produce a dictionary.")

    return result


def assessment_to_json(
    assessment: AccountInvestigationAssessment,
    *,
    indent: int | None = 2,
) -> str:
    """Serialize an account assessment to deterministic JSON."""

    return json.dumps(
        assessment_to_dict(assessment),
        indent=indent,
        ensure_ascii=False,
        sort_keys=True,
        allow_nan=False,
    )

def investigation_run_to_dict(
    run: InvestigationRun,
) -> dict[str, Any]:
    """Serialize a complete investigation run into a structured report."""

    assessments = build_run_assessments(run)
    accounts = [
        assessment_to_dict(assessment)
        for assessment in assessments
    ]

    priority_counts: dict[str, int] = {}

    for account in accounts:
        priority = account["risk"]["priority"]
        priority_counts[priority] = priority_counts.get(priority, 0) + 1

    return {
        "schema_version": "1.0",
        "summary": {
            "total_accounts": len(accounts),
            "priority_counts": dict(sorted(priority_counts.items())),
        },
        "accounts": accounts,
    }


def investigation_run_to_json(
    run: InvestigationRun,
    *,
    indent: int | None = 2,
) -> str:
    """Serialize a complete investigation run as deterministic JSON."""

    return json.dumps(
        investigation_run_to_dict(run),
        indent=indent,
        ensure_ascii=False,
        sort_keys=True,
        allow_nan=False,
    )
