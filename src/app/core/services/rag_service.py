"""RAG (Retrieval-Augmented Generation) service.

Orchestrates the full answer pipeline:
  1. Detect query type (market, build, biome, destiny board, general)
  2. Detect game mode (PvP, PvE, Gathering, General)
  3. Fetch live market data from the Albion Online Data API if needed
  4. Retrieve relevant wiki documents from the ChromaDB vector store
  5. Generate an answer using the OpenAI LLM with the retrieved context
"""

import json
import logging
import os
import uuid
from dataclasses import dataclass, field
from collections.abc import AsyncIterator

from pydantic import SecretStr
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.documents import Document

from fastapi import HTTPException

from app.core.config.settings import (
    LLM_MODEL,
    LLM_TEMPERATURE,
    MARKET_QUERY_KEYWORDS,
    _SYSTEM_RAG_PROMPT,
)
from app.guardrails.engine import check_guardrails
from app.infrastructure.vector_store import get_retriever
from app.infrastructure.albion_api import fetch_market_prices
from app.infrastructure.conversation_store import (
    get_recent_turns,
    prepare_session_for_message,
    save_turn,
)
from app.core.domain.models import (
    AgentResponse,
    ConversationTurn,
    GameMode,
    MarketEntry,
    QueryRequest,
    QueryType,
)

_RAG_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", "{system_prompt}"),
        ("human", "{question}"),
    ]
)

logger = logging.getLogger(__name__)


@dataclass
class _RagContext:
    """Intermediate data shared by non-stream and stream RAG execution paths."""

    query_type: QueryType
    game_mode: GameMode
    market_data: list[MarketEntry] | None
    market_context: str
    sources: list[str]
    messages: list
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))


def _format_docs(docs: list[Document]) -> str:
    """Concatenate retrieved document chunks into a single context string."""
    return "\n\n".join(doc.page_content for doc in docs)


def _detect_query_type(query: str) -> QueryType:
    """Classify the user query into one of the supported QueryType categories.

    Mechanics/how-to questions are always classified as GENERAL to avoid
    incorrectly triggering a live market data fetch.
    """
    lower = query.lower()

    # Mechanics questions should be GENERAL, not MARKET/BUILD
    # Examples: "how to sell", "how does market work", "how do I craft"
    mechanics_patterns = [
        "how to",
        "how do i",
        "how do you",
        "how does",
        "how can i",
        "can you explain",
        "explain how",
        "what is the process",
        "steps to",
        "guide to",
        "tutorial",
    ]
    if any(pattern in lower for pattern in mechanics_patterns):
        return QueryType.GENERAL

    # Price/market data queries
    if any(kw in lower for kw in MARKET_QUERY_KEYWORDS):
        return QueryType.MARKET
    if any(kw in lower for kw in ["build", "weapon", "armor", "gear", "tier"]):
        return QueryType.BUILD
    if any(kw in lower for kw in ["biome", "fiber", "ore", "wood", "hide", "rock"]):
        return QueryType.BIOME
    if any(kw in lower for kw in ["destiny", "fame", "unlock", "progression", "board"]):
        return QueryType.DESTINY_BOARD
    return QueryType.GENERAL


def _detect_game_mode(query: str) -> GameMode:
    """Detect the Albion game mode relevant to the query."""
    lower = query.lower()
    if "pvp" in lower or "gvg" in lower or "hellgate" in lower:
        return GameMode.PVP
    if "pve" in lower or "dungeon" in lower or "expedition" in lower:
        return GameMode.PVE
    if "gather" in lower or "farm" in lower or "harvest" in lower:
        return GameMode.GATHERING
    return GameMode.GENERAL


def _format_history(turns: list) -> str:
    """Format conversation history turns into a prompt-ready string."""
    if not turns:
        return ""
    lines = ["Conversation History (most recent session context):"]
    for turn in turns:
        lines.append(f"  [User]: {turn.query}")
        lines.append(f"  [Agent]: {turn.answer}")
    return "\n".join(lines) + "\n\n"


def _format_prompt_for_log(messages: list) -> str:
    """Render the final chat messages into a readable log string."""
    lines: list[str] = []
    for message in messages:
        role = getattr(message, "type", message.__class__.__name__)
        content = getattr(message, "content", "")
        lines.append(f"[{role}]\n{content}")
    return "\n\n".join(lines)


def _log_prompt(messages: list, session_id: str) -> None:
    """Log the exact prompt payload right before sending it to the LLM."""
    logger.info(
        "Prompt sent to LLM for session_id=%s:\n%s",
        session_id,
        _format_prompt_for_log(messages),
    )


async def _build_rag_context(request: QueryRequest) -> _RagContext:
    """Build all data required to run the RAG LLM call."""
    query_type = _detect_query_type(request.query)
    game_mode = _detect_game_mode(request.query)

    market_data: list[MarketEntry] | None = None
    market_context = ""
    if query_type == QueryType.MARKET:
        market_data = await fetch_market_prices(request.query)
        if market_data:
            lines = [
                "Real-time Market Prices from Albion Online Data API "
                "(use these exact prices in your answer):"
            ]
            for entry in market_data:
                lines.append(
                    f"  • {entry.item_id} in {entry.city}: "
                    f"min sell={entry.sell_price_min:,} silver, "
                    f"max sell={entry.sell_price_max:,} silver, "
                    f"buy={entry.buy_price_max:,} silver "
                    f"(last updated: {entry.last_updated})"
                )
            market_context = "\n".join(lines) + "\n\n"
        else:
            market_context = (
                "Market Data: No active listings were found for the requested item(s) "
                "at this time. Inform the user that the item may not have current listings.\n\n"
            )

    retriever = get_retriever()
    docs = retriever.invoke(request.query)
    context = _format_docs(docs)
    sources = list({doc.metadata.get("source", "Albion Wiki") for doc in docs})

    session = await prepare_session_for_message(request.session_id, request.query)
    prior_turns = await get_recent_turns(session.session_id)
    history_context = _format_history(prior_turns)

    if request.system_prompt:
        guardrails_result = await check_guardrails(request.system_prompt)
        if not guardrails_result.allowed:
            raise HTTPException(
                status_code=422,
                detail=guardrails_result.refusal_message
                or "Custom system prompt rejected by domain guardrails.",
            )
        base_prompt = (
            _SYSTEM_RAG_PROMPT + "\n\n"
            "Additional user instructions:\n" + request.system_prompt
        )
    else:
        base_prompt = _SYSTEM_RAG_PROMPT

    effective_prompt = (
        f"{base_prompt}\n\n"
        f"Wiki Context:\n{context}\n\n"
        f"{market_context}"
        f"{history_context}"
        "Always answer in English, regardless of the user's question language."
    )

    messages = _RAG_PROMPT.format_messages(
        system_prompt=effective_prompt,
        question=request.query,
    )

    return _RagContext(
        query_type=query_type,
        game_mode=game_mode,
        market_data=market_data,
        market_context=market_context,
        sources=sources,
        messages=messages,
        session_id=session.session_id,
    )


def _build_llm(
    temperature_override: float | None = None,
) -> ChatOpenAI:
    """Create the OpenAI chat model client used by the RAG pipeline."""
    return ChatOpenAI(
        model=LLM_MODEL,
        temperature=(
            temperature_override
            if temperature_override is not None
            else LLM_TEMPERATURE
        ),
        api_key=SecretStr(os.environ["OPENAI_API_KEY"]),
    )


def _sse_event(event: str, data: dict) -> str:
    """Return a single Server-Sent Event payload line."""
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=True)}\n\n"


async def stream_rag_events(request: QueryRequest) -> AsyncIterator[str]:
    """Yield RAG response as SSE events.

    Event types:
      - start: metadata before token generation
      - token: incremental text chunks
      - end: final metadata after token generation
      - error: failure details
    """
    try:
        rag = await _build_rag_context(request)
    except HTTPException as exc:
        yield _sse_event("error", {"message": exc.detail})
        return

    llm = _build_llm(request.temperature)
    _log_prompt(rag.messages, rag.session_id)

    yield _sse_event(
        "start",
        {
            "query_type": rag.query_type.value,
            "game_mode": rag.game_mode.value,
            "sources": rag.sources,
        },
    )

    answer_chunks: list[str] = []
    try:
        async for chunk in llm.astream(rag.messages):
            text = getattr(chunk, "content", "")
            if isinstance(text, str) and text:
                answer_chunks.append(text)
                yield _sse_event("token", {"text": text})

        full_answer = "".join(answer_chunks)
        await save_turn(
            ConversationTurn(
                session_id=rag.session_id,
                query=request.query,
                answer=full_answer,
                query_type=rag.query_type.value,
                game_mode=rag.game_mode.value,
            )
        )

        yield _sse_event(
            "end",
            {
                "query_type": rag.query_type.value,
                "game_mode": rag.game_mode.value,
                "sources": rag.sources,
                "session_id": rag.session_id,
                "market_data": (
                    [entry.model_dump() for entry in rag.market_data]
                    if rag.market_data
                    else None
                ),
            },
        )
    except Exception as exc:
        yield _sse_event("error", {"message": str(exc)})


async def run_rag_chain(request: QueryRequest) -> AgentResponse:
    """Run the full RAG pipeline for a validated query.

    Fetches market data when the query is market-related, retrieves the most
    relevant wiki documents, then calls the LLM with the combined context.
    """
    rag = await _build_rag_context(request)
    llm = _build_llm(request.temperature)
    _log_prompt(rag.messages, rag.session_id)
    response = await llm.ainvoke(rag.messages)
    answer: str = str(response.content)

    await save_turn(
        ConversationTurn(
            session_id=rag.session_id,
            query=request.query,
            answer=answer,
            query_type=rag.query_type.value,
            game_mode=rag.game_mode.value,
        )
    )

    return AgentResponse(
        answer=answer,
        query_type=rag.query_type,
        game_mode=rag.game_mode,
        sources=rag.sources,
        market_data=rag.market_data,
        session_id=rag.session_id,
    )
