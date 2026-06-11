"""Vision service — GPT-4o image analysis for Albion Online screenshots.

Accepts a raw image bytes payload and an optional user question, encodes
the image as a base64 data URL, and calls GPT-4o with a multimodal message.
The response is returned as a VisionResponse domain model.
"""

import base64
import json
import logging
import os
import uuid
from collections.abc import AsyncIterator

from pydantic import SecretStr
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

from fastapi import HTTPException

from app.core.config.settings import (
    LLM_TEMPERATURE,
    _SYSTEM_VISION_PROMPT,
    _VISION_MODEL,
)
from app.guardrails.engine import check_guardrails

from app.infrastructure.conversation_store import (
    prepare_session_for_message,
    save_turn,
)
from app.core.domain.models import ConversationTurn, VisionResponse

logger = logging.getLogger(__name__)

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
    temperature: float | None = None,
    system_prompt: str | None = None,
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

    if system_prompt:
        guardrails_result = await check_guardrails(system_prompt)
        if not guardrails_result.allowed:
            raise HTTPException(
                status_code=422,
                detail=guardrails_result.refusal_message
                or "Custom system prompt rejected by domain guardrails.",
            )
        effective_prompt = (
            _SYSTEM_VISION_PROMPT + "\n\n"
            "Additional user instructions:\n" + system_prompt
        )
    else:
        effective_prompt = _SYSTEM_VISION_PROMPT

    message = HumanMessage(
        content=[
            {"type": "text", "text": effective_prompt},
            {
                "type": "image_url",
                "image_url": {"url": image_url, "detail": "high"},
            },
            {"type": "text", "text": user_question},
        ]
    )

    llm = ChatOpenAI(
        model=_VISION_MODEL,
        temperature=temperature if temperature is not None else LLM_TEMPERATURE,
        api_key=SecretStr(os.environ["OPENAI_API_KEY"]),
    )

    logger.info(
        "[vision] Prompt sent to LLM (session_id=%s):\n[system]\n%s\n\n[human]\n%s",
        session.session_id,
        _SYSTEM_VISION_PROMPT,
        user_question,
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


def _sse_event(event: str, data: dict) -> str:
    """Return a single Server-Sent Event payload line."""
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=True)}\n\n"


async def stream_analyze_image(
    image_bytes: bytes,
    media_type: str,
    question: str | None,
    session_id: str | None,
    temperature: float | None = None,
    system_prompt: str | None = None,
) -> AsyncIterator[str]:
    """Stream GPT-4o vision analysis as SSE events.

    Event types:
      - start: session metadata
      - token: incremental text chunks
      - end: final metadata after generation completes
      - error: failure details
    """
    user_question = (
        question.strip() if question and question.strip() else _DEFAULT_QUESTION
    )

    if system_prompt:
        guardrails_result = await check_guardrails(system_prompt)
        if not guardrails_result.allowed:
            yield _sse_event(
                "error",
                {
                    "message": guardrails_result.refusal_message
                    or "Custom system prompt rejected by domain guardrails."
                },
            )
            return

    session = await prepare_session_for_message(session_id, user_question)
    image_url = _encode_image(image_bytes, media_type)

    if system_prompt:
        effective_prompt = (
            _SYSTEM_VISION_PROMPT + "\n\n"
            "Additional user instructions:\n" + system_prompt
        )
    else:
        effective_prompt = _SYSTEM_VISION_PROMPT

    message = HumanMessage(
        content=[
            {"type": "text", "text": effective_prompt},
            {
                "type": "image_url",
                "image_url": {"url": image_url, "detail": "high"},
            },
            {"type": "text", "text": user_question},
        ]
    )

    llm = ChatOpenAI(
        model=_VISION_MODEL,
        temperature=temperature if temperature is not None else LLM_TEMPERATURE,
        api_key=SecretStr(os.environ["OPENAI_API_KEY"]),
    )

    yield _sse_event("start", {"session_id": session.session_id})

    answer_chunks: list[str] = []
    try:
        async for chunk in llm.astream([message]):
            text = getattr(chunk, "content", "")
            if isinstance(text, str) and text:
                answer_chunks.append(text)
                yield _sse_event("token", {"text": text})

        full_answer = "".join(answer_chunks)
        await save_turn(
            ConversationTurn(
                session_id=session.session_id,
                query=user_question,
                answer=full_answer,
                query_type="vision",
                game_mode="General",
            )
        )

        yield _sse_event("end", {"session_id": session.session_id})
    except Exception as exc:
        yield _sse_event("error", {"message": str(exc)})
