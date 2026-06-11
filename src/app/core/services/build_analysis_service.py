"""Build analysis service — Multimodal RAG for Albion Online build screenshots.

Two-step pipeline:
  1. GPT-4o reads the screenshot and extracts the visible item names as text.
  2. That text is used to:
       a. Fetch live market prices via the Albion Online Data API.
       b. Retrieve relevant wiki context from ChromaDB.
       c. Generate an enriched analysis with GPT-4o using image + prices + wiki.
"""

import base64
import json
import logging
import os
import re
from collections.abc import AsyncIterator

import httpx
from fastapi import HTTPException
from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from app.core.config.albion_config import ITEM_NAME_TO_API_ID
from app.core.config.constants import ALBION_CITIES
from app.core.config.settings import (
    ALBION_DATA_API_BASE_URL,
    ALBION_DATA_API_PRICES_ENDPOINT,
    ALBION_DATA_API_TIMEOUT_SECONDS,
    LLM_TEMPERATURE,
    _VISION_BUILD_MODEL,
    _ANALYSIS_PROMPT,
)
from app.core.domain.models import ConversationTurn, MarketEntry, VisionResponse
from app.guardrails.engine import check_guardrails
from app.infrastructure.conversation_store import (
    prepare_session_for_message,
    save_turn,
)
from app.infrastructure.vector_store import get_retriever


def _build_extraction_prompt() -> str:
    """Build the extraction prompt injecting known Albion item names so GPT-4o
    returns exact names that match ITEM_NAME_TO_API_ID keys."""
    known_names = ", ".join(sorted(ITEM_NAME_TO_API_ID.keys()))
    return (
        "You are an Albion Online item recognition system. "
        "Look at this screenshot and identify every visible equipment item (weapons, armor, bags, capes, mounts, consumables). "
        "You MUST use ONLY names from the following official Albion Online item list:\n"
        f"{known_names}\n\n"
        "For each item you recognise, output: T<tier> <ExactItemName> "
        "(e.g. 'T6 Battleaxe', 'T7 Knight Armor', 'T6 Stalker Hood'). "
        "If you cannot match an item to the list, skip it. "
        "Return ONLY a plain comma-separated list, nothing else."
    )


_DEFAULT_QUESTION = "Please analyze this build screenshot and evaluate cost-efficiency."

_CITIES_PARAM = ",".join(ALBION_CITIES)

logger = logging.getLogger(__name__)


def _parse_build_item_ids(extracted: str) -> list[str]:
    """Parse a comma-separated list of 'T<n> <ItemName>' entries into API IDs.

    Processes each item individually so every tier is resolved correctly,
    avoiding the single-tier-for-all-items bug in the shared _extract_item_ids.

    Example input:  'T6 Greataxe, T7 Knight Armor, T5 Bag'
    Example output: ['T6_2H_BATTLEAXE', 'T7_ARMOR_PLATE_SET2']
    """
    result: list[str] = []
    for token in extracted.split(","):
        token = token.strip()
        m = re.match(r"^(T[1-8])\s+(.+)$", token, re.IGNORECASE)
        if not m:
            continue
        tier = m.group(1).upper()
        name = m.group(2).strip()
        api_id = ITEM_NAME_TO_API_ID.get(name)
        if api_id:
            result.append(f"{tier}_{api_id}")
    return result


async def _fetch_build_market_prices(item_ids: list[str]) -> list[MarketEntry]:
    """Fetch live prices for a pre-resolved list of API item IDs."""
    if not item_ids:
        return []
    ids_param = ",".join(item_ids)
    url = (
        f"{ALBION_DATA_API_BASE_URL}{ALBION_DATA_API_PRICES_ENDPOINT}"
        f"/{ids_param}?locations={_CITIES_PARAM}"
    )
    async with httpx.AsyncClient(timeout=ALBION_DATA_API_TIMEOUT_SECONDS) as client:
        response = await client.get(url)
        response.raise_for_status()
        raw_entries: list[dict[str, str | int]] = response.json()

    entries: list[MarketEntry] = []
    for raw in raw_entries:
        try:
            entry = MarketEntry(
                item_id=str(raw["item_id"]),
                city=str(raw["city"]),
                sell_price_min=int(raw.get("sell_price_min", 0)),
                sell_price_max=int(raw.get("sell_price_max", 0)),
                buy_price_min=int(raw.get("buy_price_min", 0)),
                buy_price_max=int(raw.get("buy_price_max", 0)),
                last_updated=str(raw.get("sell_price_min_date", "")),
            )
            if entry.sell_price_min > 0 or entry.buy_price_max > 0:
                entries.append(entry)
        except (KeyError, ValueError):
            continue
    return entries


def _encode_image(image_bytes: bytes, media_type: str) -> str:
    """Return a base64 data URL for the given image bytes."""
    b64 = base64.b64encode(image_bytes).decode("utf-8")
    return f"data:{media_type};base64,{b64}"


def _format_market_context(market_data: list[MarketEntry]) -> str:
    """Format market entries into a prompt-ready string.

    Groups entries by item_id and shows the best (lowest) sell price and
    the city where it is available, reducing prompt noise from 7-city repetition.
    """
    if not market_data:
        return "Market Prices: No live listings found for the detected items.\n\n"

    best: dict[str, MarketEntry] = {}
    for entry in market_data:
        if entry.sell_price_min <= 0:
            continue
        prev = best.get(entry.item_id)
        if prev is None or entry.sell_price_min < prev.sell_price_min:
            best[entry.item_id] = entry

    if not best:
        return (
            "Market Prices: No active sell listings found for the detected items.\n\n"
        )

    lines = ["Market Prices (real-time, best sell price per item):"]
    for item_id, entry in sorted(best.items()):
        lines.append(
            f"  {item_id}: {entry.sell_price_min:,} silver (cheapest in {entry.city})"
        )
    return "\n".join(lines) + "\n\n"


async def analyze_build(
    image_bytes: bytes,
    media_type: str,
    question: str | None,
    session_id: str | None,
    temperature: float | None = None,
    system_prompt: str | None = None,
) -> VisionResponse:
    """Run Multimodal RAG build analysis on an Albion Online build screenshot.

    Step 1 — Item extraction: GPT-4o reads the image and returns a plain-text
    list of identified equipment items with tier numbers.

    Step 2 — Enrichment: the extracted item list is used to fetch live market
    prices from the Albion Online Data API and retrieve wiki context from
    ChromaDB.

    Step 3 — Final analysis: GPT-4o receives the original image, the extracted
    items, the market prices, and the wiki context to generate a detailed build
    evaluation.
    """
    user_question = (
        question.strip() if question and question.strip() else _DEFAULT_QUESTION
    )

    session = await prepare_session_for_message(session_id, user_question)
    image_url = _encode_image(image_bytes, media_type)

    llm = ChatOpenAI(
        model=_VISION_BUILD_MODEL,
        temperature=temperature if temperature is not None else LLM_TEMPERATURE,
        api_key=SecretStr(os.environ["OPENAI_API_KEY"]),
    )

    extraction_message = HumanMessage(
        content=[
            {"type": "text", "text": _build_extraction_prompt()},
            {"type": "image_url", "image_url": {"url": image_url, "detail": "high"}},
        ]
    )
    logger.info(
        "[build_analysis] Extraction prompt sent to LLM (session_id=%s):\n%s",
        session.session_id,
        _build_extraction_prompt(),
    )
    extraction_response = await llm.ainvoke([extraction_message])
    extracted_items: str = str(extraction_response.content).strip()

    logger.info("[build_analysis] extracted_items=%r", extracted_items)

    item_ids = _parse_build_item_ids(extracted_items)
    logger.info("[build_analysis] resolved_item_ids=%r", item_ids)

    if not item_ids:
        raise HTTPException(
            status_code=422,
            detail=(
                "No recognisable Albion Online equipment items were detected in the image. "
                "Please upload a build or inventory screenshot from Albion Online."
            ),
        )

    market_data = await _fetch_build_market_prices(item_ids)
    logger.info(
        "[build_analysis] market_data count=%d entries=%r",
        len(market_data),
        [e.item_id for e in market_data],
    )
    market_context = _format_market_context(market_data)

    retriever = get_retriever()
    wiki_docs = await retriever.ainvoke(extracted_items)
    logger.info(
        "[build_analysis] wiki_docs count=%d sources=%r",
        len(wiki_docs),
        [d.metadata.get("source") for d in wiki_docs],
    )
    wiki_context = "\n\n".join(doc.page_content for doc in wiki_docs)

    analysis_text = _ANALYSIS_PROMPT.format(
        wiki_context=wiki_context or "No specific wiki entries found for these items.",
        market_context=market_context,
        items=extracted_items,
    )

    if system_prompt:
        guardrails_result = await check_guardrails(system_prompt)
        if not guardrails_result.allowed:
            raise HTTPException(
                status_code=422,
                detail=guardrails_result.refusal_message
                or "Custom system prompt rejected by domain guardrails.",
            )
        analysis_text += "\n\nAdditional user instructions:\n" + system_prompt

    analysis_message = HumanMessage(
        content=[
            {"type": "text", "text": analysis_text},
            {"type": "image_url", "image_url": {"url": image_url, "detail": "high"}},
            {"type": "text", "text": user_question},
        ]
    )
    logger.info(
        "[build_analysis] Analysis prompt sent to LLM (session_id=%s):\n%s",
        session.session_id,
        analysis_text,
    )
    final_response = await llm.ainvoke([analysis_message])
    analysis: str = str(final_response.content)

    await save_turn(
        ConversationTurn(
            session_id=session.session_id,
            query=user_question,
            answer=analysis,
            query_type="vision_build",
            game_mode="General",
        )
    )

    return VisionResponse(
        analysis=analysis,
        session_id=session.session_id,
        sources=[
            doc.metadata.get("source", "")
            for doc in wiki_docs
            if doc.metadata.get("source")
        ],
    )


def _sse_event(event: str, data: dict) -> str:
    """Return a single Server-Sent Event payload line."""
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=True)}\n\n"


async def stream_analyze_build(
    image_bytes: bytes,
    media_type: str,
    question: str | None,
    session_id: str | None,
    temperature: float | None = None,
    system_prompt: str | None = None,
) -> AsyncIterator[str]:
    """Stream Multimodal RAG build analysis as SSE events.

    Steps 1–2 (extraction + enrichment) run normally, then Step 3
    (final analysis) is streamed token by token.

    Event types:
      - start: session metadata + sources
      - token: incremental text chunks
      - end: final metadata
      - error: failure details
    """
    user_question = (
        question.strip() if question and question.strip() else _DEFAULT_QUESTION
    )

    session = await prepare_session_for_message(session_id, user_question)
    image_url = _encode_image(image_bytes, media_type)

    llm = ChatOpenAI(
        model=_VISION_BUILD_MODEL,
        temperature=temperature if temperature is not None else LLM_TEMPERATURE,
        api_key=SecretStr(os.environ["OPENAI_API_KEY"]),
    )

    # Step 1 — Item extraction (not streamed, fast)
    extraction_message = HumanMessage(
        content=[
            {"type": "text", "text": _build_extraction_prompt()},
            {"type": "image_url", "image_url": {"url": image_url, "detail": "high"}},
        ]
    )
    extraction_response = await llm.ainvoke([extraction_message])
    extracted_items: str = str(extraction_response.content).strip()

    item_ids = _parse_build_item_ids(extracted_items)
    if not item_ids:
        yield _sse_event(
            "error",
            {
                "message": (
                    "No recognisable Albion Online equipment items were detected in the image. "
                    "Please upload a build or inventory screenshot from Albion Online."
                )
            },
        )
        return

    # Step 2 — Enrichment (market + wiki)
    market_data = await _fetch_build_market_prices(item_ids)
    market_context = _format_market_context(market_data)

    retriever = get_retriever()
    wiki_docs = await retriever.ainvoke(extracted_items)
    wiki_context = "\n\n".join(doc.page_content for doc in wiki_docs)
    sources = [
        doc.metadata.get("source", "")
        for doc in wiki_docs
        if doc.metadata.get("source")
    ]

    # Build analysis prompt
    analysis_text = _ANALYSIS_PROMPT.format(
        wiki_context=wiki_context or "No specific wiki entries found for these items.",
        market_context=market_context,
        items=extracted_items,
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
        analysis_text += "\n\nAdditional user instructions:\n" + system_prompt

    analysis_message = HumanMessage(
        content=[
            {"type": "text", "text": analysis_text},
            {"type": "image_url", "image_url": {"url": image_url, "detail": "high"}},
            {"type": "text", "text": user_question},
        ]
    )

    # Step 3 — Stream the final analysis
    yield _sse_event("start", {"session_id": session.session_id, "sources": sources})

    answer_chunks: list[str] = []
    try:
        async for chunk in llm.astream([analysis_message]):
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
                query_type="vision_build",
                game_mode="General",
            )
        )

        yield _sse_event("end", {"session_id": session.session_id, "sources": sources})
    except Exception as exc:
        yield _sse_event("error", {"message": str(exc)})
