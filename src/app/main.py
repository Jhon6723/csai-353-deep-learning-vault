"""Application entry point.

Creates the FastAPI app, registers API routers, and starts the Uvicorn server.
Environment variables are loaded from a .env file via python-dotenv.
"""

import logging
import os
from contextlib import asynccontextmanager

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI

from app.api.v1.analyze import router as analyze_router
from app.api.v1.query import router as query_router
from app.api.v1.sessions import router as sessions_router

load_dotenv()
logging.basicConfig(level=logging.INFO)
logging.getLogger("nemoguardrails").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)


def _validate_required_env() -> None:
    """Fail fast if required environment variables are missing."""
    if not os.getenv("OPENAI_API_KEY", "").strip():
        raise RuntimeError(
            "Missing OPENAI_API_KEY. Copy .env.example to .env and set "
            "OPENAI_API_KEY before starting the application."
        )


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Validate required runtime configuration when the app boots."""
    _validate_required_env()
    yield


app = FastAPI(
    title="Albion Online AI Agent",
    description=(
        "Phase 1 — Text-based RAG agent for Albion Online. "
        "Answers questions about builds, economy, biomes, and Destiny Board progression. "
        "Protected by NeMo Guardrails for domain safety."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health", tags=["Health"])
async def health() -> dict[str, str]:
    """Liveness probe — returns 200 OK if the server is running."""
    return {"status": "ok"}


app.include_router(query_router, prefix="/api/v1")
app.include_router(sessions_router, prefix="/api/v1")
app.include_router(analyze_router, prefix="/api/v1")


def main() -> None:
    """Start the Uvicorn server.

    Reads UVICORN_RELOAD from the environment to enable hot-reload in
    development without changing code. Defaults to False (production mode).
    """
    _validate_required_env()
    reload = os.environ.get("UVICORN_RELOAD", "false").lower() == "true"
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=reload)


if __name__ == "__main__":
    main()
