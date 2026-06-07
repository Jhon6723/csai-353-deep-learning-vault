"""API v1 — /query endpoint.

Exposes POST /api/v1/query which runs the full pipeline:
  1. Guardrails check (deterministic filters + NeMo Guardrails)
  2. RAG chain (vector store retrieval + LLM generation)

Also exposes POST /api/v1/query/stream for SSE token streaming.
"""

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.guardrails.engine import check_guardrails
from app.core.services.rag_service import run_rag_chain, stream_rag_events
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


@router.post("/stream")
async def query_agent_stream(request: QueryRequest) -> StreamingResponse:
    """Process a user query and stream the answer as SSE events.

    Raises HTTP 422 if the query is blocked by guardrails before opening
    the stream.
    """
    guardrails_result = await check_guardrails(request.query)

    if not guardrails_result.allowed:
        raise HTTPException(
            status_code=422,
            detail=guardrails_result.refusal_message
            or "Query rejected by domain guardrails.",
        )

    return StreamingResponse(
        stream_rag_events(request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
