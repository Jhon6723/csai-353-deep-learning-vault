"""Domain models for the Albion Online AI Agent.

Defines Pydantic models and enumerations used across all layers of the
application. These are the core data contracts — they do not depend on
any infrastructure or framework-specific code.
"""

from datetime import datetime
from enum import Enum
from pydantic import AliasChoices, BaseModel, ConfigDict, Field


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

    model_config = ConfigDict(populate_by_name=True)

    query: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="User question about Albion Online",
    )
    session_id: str | None = Field(
        None,
        validation_alias=AliasChoices("session_id", "conversation_id"),
        serialization_alias="session_id",
        description="Session ID to continue an existing conversation. "
        "Omit to start a new conversation.",
    )
    temperature: float | None = Field(
        None,
        ge=0.0,
        le=1.0,
        description="LLM temperature override (0.0–1.0). Uses server default when omitted.",
    )
    system_prompt: str | None = Field(
        None,
        max_length=4000,
        description="Additional system prompt instructions appended to the default. Uses server default when omitted.",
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


class ConversationTurn(BaseModel):  # type: ignore[misc]
    """A single question/answer turn stored in MongoDB."""

    session_id: str
    query: str
    answer: str
    query_type: str
    game_mode: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ChatSession(BaseModel):  # type: ignore[misc]
    """A chat session shown in the SPA conversation list."""

    session_id: str
    title: str
    is_title_placeholder: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class AgentResponse(BaseModel):  # type: ignore[misc]
    """Full response returned by the RAG agent to the API client."""

    model_config = ConfigDict(populate_by_name=True)

    answer: str = Field(..., description="Agent response text")
    query_type: QueryType = Field(..., description="Detected type of query")
    game_mode: GameMode = Field(..., description="Relevant game mode")
    sources: list[str] = Field(
        default_factory=list, description="Sources used for this answer"
    )
    market_data: list[MarketEntry] | None = Field(
        None, description="Live market data if the query is market-related"
    )
    session_id: str = Field(
        ..., description="Session ID to continue this conversation in the next request"
    )


class VisionResponse(BaseModel):  # type: ignore[misc]
    """Response returned by the vision analysis endpoint."""

    analysis: str = Field(
        ..., description="GPT-4o description and analysis of the image"
    )
    session_id: str = Field(
        ..., description="Session ID to continue this conversation in the next request"
    )
    sources: list[str] = Field(
        default_factory=list,
        description="Wiki sources used to enrich the analysis (empty for vision-only mode)",
    )


class GuardrailsResult(BaseModel):  # type: ignore[misc]
    """Result of the guardrails check for a given query.

    allowed: True if the query passed all guardrail layers.
    refusal_message: Human-readable explanation shown to the user when blocked.
    """

    allowed: bool
    refusal_message: str | None = None
