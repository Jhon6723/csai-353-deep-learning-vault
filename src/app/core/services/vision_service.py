"""Vision service — GPT-4o image analysis for Albion Online screenshots.

Accepts a raw image bytes payload and an optional user question, encodes
the image as a base64 data URL, and calls GPT-4o with a multimodal message.
The response is returned as a VisionResponse domain model.
"""

import base64
import os
import uuid

from pydantic import SecretStr
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

from app.core.config.settings import LLM_TEMPERATURE
from app.infrastructure.conversation_store import (
    prepare_session_for_message,
    save_turn,
)
from app.core.domain.models import ConversationTurn, VisionResponse

_VISION_MODEL = "gpt-4o-mini"

_SYSTEM_PROMPT = (
    "You are an expert Albion Online advisor. "
    "The user has shared an in-game screenshot. "
    "Analyze the image in detail: identify any items, equipment, builds, "
    "map locations, market listings, or Destiny Board nodes visible. "
    "Provide practical advice based on what you see. "
    "If you cannot determine something with confidence, say so clearly. "
    "Always answer in English."
)

_DEFAULT_QUESTION = (
    "Please analyze this Albion Online screenshot and give me useful advice."
)


def _encode_image(image_bytes: bytes, media_type: str) -> str:
    """Return a base64 data URL for the given image bytes."""
    b64 = base64.b64encode(image_bytes).decode("utf-8")
    return f"data:{media_type};base64,{b64}"


async def analyze_image(
    image_bytes: bytes,
    media_type: str,
    question: str | None,
    session_id: str | None,
) -> VisionResponse:
    """Run GPT-4o vision analysis on an Albion Online screenshot.

    Builds a multimodal message with the system prompt, the base64-encoded
    image, and the user question, then calls GPT-4o and persists the turn.
    """
    user_question = (
        question.strip() if question and question.strip() else _DEFAULT_QUESTION
    )

    session = await prepare_session_for_message(session_id, user_question)

    image_url = _encode_image(image_bytes, media_type)

    message = HumanMessage(
        content=[
            {"type": "text", "text": _SYSTEM_PROMPT},
            {
                "type": "image_url",
                "image_url": {"url": image_url, "detail": "high"},
            },
            {"type": "text", "text": user_question},
        ]
    )

    llm = ChatOpenAI(
        model=_VISION_MODEL,
        temperature=LLM_TEMPERATURE,
        api_key=SecretStr(os.environ["OPENAI_API_KEY"]),
    )

    response = await llm.ainvoke([message])
    analysis: str = str(response.content)

    await save_turn(
        ConversationTurn(
            session_id=session.session_id,
            query=user_question,
            answer=analysis,
            query_type="vision",
            game_mode="General",
        )
    )

    return VisionResponse(
        analysis=analysis,
        session_id=session.session_id,
    )
