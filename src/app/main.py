"""Application entry point.

Creates the FastAPI app, registers API routers, and starts the Uvicorn server.
Environment variables are loaded from a .env file via python-dotenv.
"""

import os
import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI

from app.api.v1.query import router as query_router

load_dotenv()

app = FastAPI(
    title="Albion Online AI Agent",
    description=(
        "Phase 1 — Text-based RAG agent for Albion Online. "
        "Answers questions about builds, economy, biomes, and Destiny Board progression. "
        "Protected by NeMo Guardrails for domain safety."
    ),
    version="1.0.0",
)

app.include_router(query_router, prefix="/api/v1")


def main() -> None:
    """Start the Uvicorn server.

    Reads UVICORN_RELOAD from the environment to enable hot-reload in
    development without changing code. Defaults to False (production mode).
    """
    reload = os.environ.get("UVICORN_RELOAD", "false").lower() == "true"
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=reload)


if __name__ == "__main__":
    main()
