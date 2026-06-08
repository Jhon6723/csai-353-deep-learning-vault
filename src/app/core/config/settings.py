"""Application settings and configuration."""

import os
from pathlib import Path

# --- Directory paths ---
_APP_DIR = Path(__file__).resolve().parent.parent.parent
_SRC_DIR = _APP_DIR.parent

DATA_DIR = _SRC_DIR / "data"
WIKI_DOCS_DIR = DATA_DIR / "wiki_docs"
VECTOR_STORE_DIR = DATA_DIR / "vector_store"
GUARDRAILS_CONFIG_DIR = _APP_DIR / "guardrails" / "config"

# --- Albion Online Data API ---
ALBION_DATA_API_BASE_URL = "https://west.albion-online-data.com/api/v2"
ALBION_DATA_API_PRICES_ENDPOINT = "/stats/prices"
ALBION_DATA_API_TIMEOUT_SECONDS = 10

# --- Model / vector store config ---
CHROMA_COLLECTION_NAME = "albion_knowledge"
EMBEDDING_MODEL = "text-embedding-3-small"
API_URL = os.getenv("API_URL", "http://localhost:8000")
LLM_MODEL = "gpt-4o-mini"
LLM_TEMPERATURE = 0.2
MAX_RETRIEVED_DOCS = 4

# --- Market query detection keywords ---
MARKET_QUERY_KEYWORDS = [
    "price",
    "market",
    "sell",
    "buy",
    "silver",
    "t4",
    "t5",
    "t6",
    "t7",
    "t8",
    "profit",
    "trade",
    "worth",
]

# --- Guardrails markers ---
GUARDRAILS_BLOCKED_MARKER = "[BLOCKED]"
GUARDRAILS_PASS_MARKER = "[PASS]"

# --- MongoDB conversation history ---
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27018")
MONGODB_DATABASE = "albion_agent"
MONGODB_TURNS_COLLECTION = "conversation_turns"
MONGODB_SESSIONS_COLLECTION = "sessions"
CONVERSATION_WINDOW_SIZE = 5
DEFAULT_SESSION_TITLE = "Nueva conversacion"
