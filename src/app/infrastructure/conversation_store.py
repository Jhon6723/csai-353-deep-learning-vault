"""MongoDB chat session and conversation history store."""

from datetime import datetime
import uuid

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorCollection

from app.core.config.settings import (
    CONVERSATION_WINDOW_SIZE,
    DEFAULT_SESSION_TITLE,
    MONGODB_DATABASE,
    MONGODB_SESSIONS_COLLECTION,
    MONGODB_TURNS_COLLECTION,
    MONGODB_URI,
)
from app.core.domain.models import ChatSession, ConversationTurn

_client: AsyncIOMotorClient | None = None  # type: ignore[type-arg]


def _get_turns_collection() -> AsyncIOMotorCollection:  # type: ignore[type-arg]
    """Return the conversation_turns collection, creating the client once."""
    global _client
    if _client is None:
        _client = AsyncIOMotorClient(MONGODB_URI)
    db = _client[MONGODB_DATABASE]
    return db[MONGODB_TURNS_COLLECTION]


def _get_sessions_collection() -> AsyncIOMotorCollection:  # type: ignore[type-arg]
    """Return the sessions collection, creating the client once."""
    global _client
    if _client is None:
        _client = AsyncIOMotorClient(MONGODB_URI)
    db = _client[MONGODB_DATABASE]
    return db[MONGODB_SESSIONS_COLLECTION]


def _title_from_prompt(prompt: str) -> str:
    """Generate a short session title from the first user prompt."""
    words = prompt.strip().split()
    if not words:
        return DEFAULT_SESSION_TITLE
    return " ".join(words[:5])


async def create_session(
    title: str = DEFAULT_SESSION_TITLE,
    *,
    session_id: str | None = None,
    is_title_placeholder: bool = True,
) -> ChatSession:
    """Create a new chat session with a provisional or final title."""
    session = ChatSession(
        session_id=session_id or str(uuid.uuid4()),
        title=title,
        is_title_placeholder=is_title_placeholder,
    )
    collection = _get_sessions_collection()
    await collection.insert_one(session.model_dump())
    return session


async def get_session(session_id: str) -> ChatSession | None:
    """Retrieve a chat session by id."""
    collection = _get_sessions_collection()
    raw_session = await collection.find_one({"session_id": session_id}, {"_id": 0})
    if raw_session is None:
        return None
    return ChatSession(**raw_session)


async def prepare_session_for_message(
    session_id: str | None,
    prompt: str,
) -> ChatSession:
    """Ensure a session exists and finalize its title on the first prompt.

    Explicit sessions can start with a provisional title. When the first
    message arrives, the title is replaced by the first five prompt words.
    Implicit sessions follow the same rule immediately after creation.
    """
    session = await get_session(session_id) if session_id is not None else None
    if session is None:
        session = await create_session(session_id=session_id)

    if session.is_title_placeholder:
        final_title = _title_from_prompt(prompt)
        collection = _get_sessions_collection()
        now = datetime.utcnow()
        await collection.update_one(
            {"session_id": session.session_id},
            {
                "$set": {
                    "title": final_title,
                    "is_title_placeholder": False,
                    "updated_at": now,
                }
            },
        )
        session.title = final_title
        session.is_title_placeholder = False
        session.updated_at = now

    return session


async def save_turn(turn: ConversationTurn) -> None:
    """Persist a single conversation turn to MongoDB."""
    turns_collection = _get_turns_collection()
    await turns_collection.insert_one(turn.model_dump())

    sessions_collection = _get_sessions_collection()
    await sessions_collection.update_one(
        {"session_id": turn.session_id},
        {"$set": {"updated_at": datetime.utcnow()}},
    )


async def list_sessions() -> list[ChatSession]:
    """Return all sessions ordered by most recently updated."""
    collection = _get_sessions_collection()
    cursor = collection.find({}, {"_id": 0}).sort("updated_at", -1)
    raw_sessions = await cursor.to_list(length=None)
    return [ChatSession(**doc) for doc in raw_sessions]


async def get_session_messages(session_id: str) -> list[ConversationTurn]:
    """Return all turns for a session in chronological order."""
    collection = _get_turns_collection()
    cursor = collection.find({"session_id": session_id}, {"_id": 0}).sort(
        "created_at", 1
    )
    raw_turns = await cursor.to_list(length=None)
    return [ConversationTurn(**doc) for doc in raw_turns]


async def delete_session(session_id: str) -> bool:
    """Delete a session and all its turns. Returns True if the session existed."""
    sessions_collection = _get_sessions_collection()
    result = await sessions_collection.delete_one({"session_id": session_id})
    turns_collection = _get_turns_collection()
    await turns_collection.delete_many({"session_id": session_id})
    return result.deleted_count > 0


async def get_recent_turns(session_id: str) -> list[ConversationTurn]:
    """Retrieve the last CONVERSATION_WINDOW_SIZE turns for a session.

    Returns turns in chronological order (oldest first) so the LLM
    reads the history in natural reading order.
    """
    collection = _get_turns_collection()
    cursor = (
        collection.find({"session_id": session_id}, {"_id": 0})
        .sort("created_at", -1)
        .limit(CONVERSATION_WINDOW_SIZE)
    )
    raw_turns = await cursor.to_list(length=CONVERSATION_WINDOW_SIZE)
    turns = [ConversationTurn(**doc) for doc in raw_turns]
    return list(reversed(turns))
