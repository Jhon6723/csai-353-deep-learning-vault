"""Build analysis service — Multimodal RAG for Albion Online build screenshots.

Two-step pipeline:
  1. GPT-4o reads the screenshot and extracts the visible item names as text.
  2. That text is used to:
       a. Fetch live market prices via the Albion Online Data API.
       b. Retrieve relevant wiki context from ChromaDB.
       c. Generate an enriched analysis with GPT-4o using image + prices + wiki.
"""

import base64
import logging
import os
import re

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
)
from app.core.domain.models import ConversationTurn, MarketEntry, VisionResponse
from app.infrastructure.conversation_store import (
    prepare_session_for_message,
    save_turn,
)
from app.infrastructure.vector_store import get_retriever

_VISION_MODEL = "gpt-4o"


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


_ANALYSIS_PROMPT = (
    "You are an expert Albion Online build advisor. "
    "The user has shared a build screenshot. "
    "Below you have:\n"
    "  - The identified equipment items\n"
    "  - Real-time market prices for those items\n"
    "  - Relevant wiki context\n\n"
    "Wiki Context:\n{wiki_context}\n\n"
    "{market_context}"
    "Identified items: {items}\n\n"
    "Provide a detailed analysis: evaluate the build's strengths and weaknesses, "
    "comment on the total cost based on the market prices, and suggest improvements. "
    "Always answer in English."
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
        model=_VISION_MODEL,
        temperature=LLM_TEMPERATURE,
        api_key=SecretStr(os.environ["OPENAI_API_KEY"]),
    )

    extraction_message = HumanMessage(
        content=[
            {"type": "text", "text": _build_extraction_prompt()},
            {"type": "image_url", "image_url": {"url": image_url, "detail": "high"}},
        ]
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

    analysis_message = HumanMessage(
        content=[
            {"type": "text", "text": analysis_text},
            {"type": "image_url", "image_url": {"url": image_url, "detail": "high"}},
            {"type": "text", "text": user_question},
        ]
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
