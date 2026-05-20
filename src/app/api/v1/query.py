from fastapi import APIRouter, HTTPException

from app.guardrails.engine import check_guardrails
from app.core.services.rag_service import run_rag_chain
from app.core.domain.models import AgentResponse, QueryRequest

router = APIRouter(prefix="/query", tags=["Agent"])


@router.post("", response_model=AgentResponse)  # type: ignore[misc]
async def query_agent(request: QueryRequest) -> AgentResponse:
    guardrails_result = await check_guardrails(request.query)

    if not guardrails_result.allowed:
        raise HTTPException(
            status_code=422,
            detail=guardrails_result.refusal_message
            or "Query rejected by domain guardrails.",
        )

    return await run_rag_chain(request)
