"""Domain models for the Albion Online AI Agent.

Defines Pydantic models and enumerations used across all layers of the
application. These are the core data contracts — they do not depend on
any infrastructure or framework-specific code.
"""

from enum import Enum
from pydantic import BaseModel, Field


class GameMode(str, Enum):
    """Albion Online game modes used to contextualise build and strategy answers."""

    PVP = "PvP"
    PVE = "PvE"
    GATHERING = "Gathering"
    GENERAL = "General"


class QueryType(str, Enum):
    """Category of the user's query, detected automatically by the RAG service."""

    MARKET = "market"
    BUILD = "build"
    BIOME = "biome"
    DESTINY_BOARD = "destiny_board"
    GENERAL = "general"


class QueryRequest(BaseModel):  # type: ignore[misc]
    """Incoming request body for the /query endpoint."""

    query: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="User question about Albion Online",
    )


class MarketEntry(BaseModel):  # type: ignore[misc]
    """A single item price entry returned by the Albion Online Data API."""

    item_id: str
    city: str
    sell_price_min: int
    sell_price_max: int
    buy_price_min: int
    buy_price_max: int
    last_updated: str


class AgentResponse(BaseModel):  # type: ignore[misc]
    """Full response returned by the RAG agent to the API client."""

    answer: str = Field(..., description="Agent response text")
    query_type: QueryType = Field(..., description="Detected type of query")
    game_mode: GameMode = Field(..., description="Relevant game mode")
    sources: list[str] = Field(
        default_factory=list, description="Sources used for this answer"
    )
    market_data: list[MarketEntry] | None = Field(
        None, description="Live market data if the query is market-related"
    )


class GuardrailsResult(BaseModel):  # type: ignore[misc]
    """Result of the guardrails check for a given query.

    allowed: True if the query passed all guardrail layers.
    refusal_message: Human-readable explanation shown to the user when blocked.
    """

    allowed: bool
    refusal_message: str | None = None
