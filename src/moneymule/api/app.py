
"""FastAPI application for MoneyMule."""

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware

from moneymule.api.schemas import InvestigationRequest, SyntheticInvestigationRequest
from moneymule.ingestion import validate_transactions
from moneymule.investigation.copilot_context import build_copilot_context
from moneymule.investigation.copilot_grounding import CopilotGroundingError
from moneymule.investigation.copilot_provider import (
    CopilotProviderError,
    create_copilot_provider,
)
from moneymule.investigation.copilot_schemas import CopilotResponse
from moneymule.investigation.copilot_service import CopilotService
from moneymule.investigation.engine import run_investigation
from moneymule.investigation.serialization import (
    investigation_run_to_dict,
)
from moneymule.scenarios import (
    SCENARIOS,
    generate_scenario_transactions,
)
from moneymule.schemas import Transaction
from moneymule.storage.investigations import (
    get_investigation,
    list_investigations,
    save_investigation,
)

app = FastAPI(
    title="MoneyMule API",
    description=(
        "Explainable financial transaction investigation "
        "and risk triage API."
    ),
    version="0.1.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health_check() -> dict[str, str]:
    """Return API health status."""

    return {"status": "ok"}


@app.post("/investigate")
def investigate(request: InvestigationRequest) -> dict:
    """Run and persist a transaction investigation."""

    records = [
        transaction.model_dump()
        for transaction in request.transactions
    ]

    dataframe = pd.DataFrame(records)
    ingestion_result = validate_transactions(dataframe)

    if ingestion_result.rejected_count:
        error_detail = {
            "message": (
                "One or more transactions failed "
                "ingestion validation."
            ),
            "rejected_records": ingestion_result.rejected_records,
        }

        raise HTTPException(
            status_code=422,
            detail=jsonable_encoder(error_detail),
        )

    validated_records = [
        transaction.model_dump()
        for transaction in ingestion_result.valid_transactions
    ]

    validated_dataframe = pd.DataFrame(validated_records)

    run = run_investigation(validated_dataframe)
    result = investigation_run_to_dict(run)

    return save_investigation(result)

@app.get("/investigations")
def retrieve_investigation_history(
    limit: int = Query(default=20, ge=1, le=100),
) -> dict:
    """List recent investigations."""
    investigations = list_investigations(limit=limit)

    return {
        "count": len(investigations),
        "investigations": investigations,
    }

@app.get("/investigations/{investigation_id}")
def retrieve_investigation(
    investigation_id: str,
) -> dict:
    """Retrieve a previously saved investigation."""

    investigation = get_investigation(investigation_id)

    if investigation is None:
        raise HTTPException(
            status_code=404,
            detail="Investigation not found.",
        )

    return investigation


@app.get(
    "/investigations/{investigation_id}/accounts/{account_id}"
)
def retrieve_account_assessment(
    investigation_id: str,
    account_id: str,
) -> dict:
    """Retrieve one account assessment from an investigation."""

    investigation = get_investigation(investigation_id)

    if investigation is None:
        raise HTTPException(
            status_code=404,
            detail="Investigation not found.",
        )

    accounts = investigation["result"].get("accounts", [])

    account = next(
        (
            item
            for item in accounts
            if item.get("account_id") == account_id
        ),
        None,
    )

    if account is None:
        raise HTTPException(
            status_code=404,
            detail="Account not found in this investigation.",
        )

    return {
        "investigation_id": investigation_id,
        "account": account,
    }


@app.post(
    "/investigations/{investigation_id}/accounts/{account_id}/copilot",
    response_model=CopilotResponse,
)
async def generate_account_copilot(
    investigation_id: str,
    account_id: str,
):
    investigation = get_investigation(investigation_id)

    if investigation is None:
        raise HTTPException(
            status_code=404,
            detail="Investigation not found",
        )

    result = investigation.get("result", {})
    accounts = result.get("accounts", [])

    account_assessment = next(
        (
            account
            for account in accounts
            if account.get("account_id") == account_id
        ),
        None,
    )

    if account_assessment is None:
        raise HTTPException(
            status_code=404,
            detail="Account not found in investigation",
        )

    try:
        provider = create_copilot_provider()
    except CopilotProviderError:
        raise HTTPException(
            status_code=503,
            detail="Analyst Copilot is currently unavailable",
        ) from None

    service = CopilotService(
        provider=provider,
        context_builder=build_copilot_context,
    )

    try:
        response = await service.generate(account_assessment)
        return response

    except CopilotGroundingError:
        raise HTTPException(
            status_code=502,
            detail="Copilot response failed evidence validation",
        ) from None

    except CopilotProviderError:
        raise HTTPException(
            status_code=503,
            detail="Analyst Copilot is currently unavailable",
        ) from None

    finally:
        await provider.close()


@app.post("/investigations/generate")
def generate_investigation(
    request: SyntheticInvestigationRequest,
) -> dict:
    """Generate a synthetic scenario and investigate it."""

    transactions = generate_scenario_transactions(
        request.scenario,
        seed=request.seed,
        transaction_count=request.transaction_count,
    )

    records = [
        Transaction.model_validate(row).model_dump()
        for row in transactions
    ]

    dataframe = pd.DataFrame(records)
    ingestion_result = validate_transactions(dataframe)

    if ingestion_result.rejected_count:
        raise HTTPException(
            status_code=422,
            detail=jsonable_encoder({
                "message": "Generated scenario failed validation.",
                "rejected_records": ingestion_result.rejected_records,
            }),
        )

    validated_records = [
        transaction.model_dump()
        for transaction in ingestion_result.valid_transactions
    ]

    validated_dataframe = pd.DataFrame(validated_records)

    run = run_investigation(validated_dataframe)
    result = investigation_run_to_dict(run)

    result["metadata"] = {
        "source": "synthetic",
        "scenario": request.scenario,
        "title": SCENARIOS[request.scenario],
        "seed": request.seed,
        "transaction_count": len(transactions),
        "synthetic_notice": (
            "Fictitious data for demonstration and testing only."
        ),
    }

    return save_investigation(result)
