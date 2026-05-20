from enum import Enum
from pydantic import BaseModel, Field


class GameMode(str, Enum):
    PVP = "PvP"
    PVE = "PvE"
    GATHERING = "Gathering"
    GENERAL = "General"


class QueryType(str, Enum):
    MARKET = "market"
    BUILD = "build"
    BIOME = "biome"
    DESTINY_BOARD = "destiny_board"
    GENERAL = "general"


class QueryRequest(BaseModel):  # type: ignore[misc]
    query: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="User question about Albion Online",
    )


class MarketEntry(BaseModel):  # type: ignore[misc]
    item_id: str
    city: str
    sell_price_min: int
    sell_price_max: int
    buy_price_min: int
    buy_price_max: int
    last_updated: str


class AgentResponse(BaseModel):  # type: ignore[misc]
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
    allowed: bool
    refusal_message: str | None = None
