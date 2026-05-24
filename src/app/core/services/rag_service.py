"""RAG (Retrieval-Augmented Generation) service.

Orchestrates the full answer pipeline:
  1. Detect query type (market, build, biome, destiny board, general)
  2. Detect game mode (PvP, PvE, Gathering, General)
  3. Fetch live market data from the Albion Online Data API if needed
  4. Retrieve relevant wiki documents from the ChromaDB vector store
  5. Generate an answer using the OpenAI LLM with the retrieved context
"""

import os

from pydantic import SecretStr
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.documents import Document

from app.core.config.settings import (
    LLM_MODEL,
    LLM_TEMPERATURE,
    MARKET_QUERY_KEYWORDS,
)
from app.infrastructure.vector_store import get_retriever
from app.infrastructure.albion_api import fetch_market_prices
from app.core.domain.models import (
    AgentResponse,
    GameMode,
    MarketEntry,
    QueryRequest,
    QueryType,
)

_SYSTEM_PROMPT = (
    "You are an expert Albion Online advisor helping new players. "
    "Answer using the context and market data provided below. "
    "If the wiki context does not have enough information, say so. "
    "Always specify the game mode (PvP, PvE, or Gathering) when discussing builds. "
    "Include Fame and resource requirements when discussing Destiny Board progression. "
    "Never invent game data — only use what is in the context or market data.\n\n"
    "Wiki Context:\n{context}\n\n"
    "{market_context}"
    "Always answer in English, regardless of the user's question language."
)

_RAG_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", _SYSTEM_PROMPT),
        ("human", "{question}"),
    ]
)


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


async def run_rag_chain(request: QueryRequest) -> AgentResponse:
    """Run the full RAG pipeline for a validated query.

    Fetches market data when the query is market-related, retrieves the most
    relevant wiki documents, then calls the LLM with the combined context.
    """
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

    # Retrieve documents outside the chain to avoid global state (thread-safe)
    retriever = get_retriever()
    docs = retriever.invoke(request.query)
    context = _format_docs(docs)
    sources = list({doc.metadata.get("source", "Albion Wiki") for doc in docs})

    llm = ChatOpenAI(
        model=LLM_MODEL,
        temperature=LLM_TEMPERATURE,
        api_key=SecretStr(os.environ["OPENAI_API_KEY"]),
    )

    messages = _RAG_PROMPT.format_messages(
        context=context,
        question=request.query,
        market_context=market_context,
    )
    response = await llm.ainvoke(messages)
    answer: str = str(response.content)

    return AgentResponse(
        answer=answer,
        query_type=query_type,
        game_mode=game_mode,
        sources=sources,
        market_data=market_data,
    )
