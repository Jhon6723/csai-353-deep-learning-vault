"""API v1 — /query endpoint.

Exposes POST /api/v1/query which runs the full pipeline:
  1. Guardrails check (deterministic filters + NeMo Guardrails)
  2. RAG chain (vector store retrieval + LLM generation)
"""

from fastapi import APIRouter, HTTPException

from app.guardrails.engine import check_guardrails
from app.core.services.rag_service import run_rag_chain
from app.core.domain.models import AgentResponse, QueryRequest

router = APIRouter(prefix="/query", tags=["Agent"])


@router.post("", response_model=AgentResponse)  # type: ignore[misc]
async def query_agent(request: QueryRequest) -> AgentResponse:
    """Process a user query through guardrails and the RAG chain.

    Raises HTTP 422 if the query is blocked by the guardrail layer,
    with a human-readable refusal message as the error detail.
    """
    guardrails_result = await check_guardrails(request.query)

    if not guardrails_result.allowed:
        raise HTTPException(
            status_code=422,
            detail=guardrails_result.refusal_message
            or "Query rejected by domain guardrails.",
        )

    return await run_rag_chain(request)
