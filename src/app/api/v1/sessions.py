"""API v1 — /sessions endpoints."""

from fastapi import APIRouter, HTTPException

from app.core.domain.models import ChatSession, ConversationTurn
from app.infrastructure.conversation_store import (
    create_session,
    delete_session,
    get_session_messages,
    list_sessions,
)

router = APIRouter(prefix="/sessions", tags=["Sessions"])


@router.post("", response_model=ChatSession)  # type: ignore[misc]
async def create_chat_session() -> ChatSession:
    """Create a new chat session with a provisional title.

    The first message sent to this session will replace the placeholder title
    with the first five words of that prompt.
    """
    return await create_session()


@router.get("", response_model=list[ChatSession])  # type: ignore[misc]
async def get_sessions() -> list[ChatSession]:
    """Return all sessions ordered by most recently updated.

    Used by the SPA sidebar to list conversations.
    """
    return await list_sessions()


@router.get("/{session_id}/messages", response_model=list[ConversationTurn])  # type: ignore[misc]
async def get_messages(session_id: str) -> list[ConversationTurn]:
    """Return the full message history for a session in chronological order.

    Used by the SPA to reload a conversation when the user clicks it in the sidebar.
    """
    return await get_session_messages(session_id)


@router.delete("/{session_id}", status_code=204)  # type: ignore[misc]
async def remove_session(session_id: str) -> None:
    """Delete a session and all its messages.

    Returns 404 if the session does not exist.
    """
    existed = await delete_session(session_id)
    if not existed:
        raise HTTPException(status_code=404, detail="Session not found.")
