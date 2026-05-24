"""Albion Online Data API client.

Fetches real-time market price data from the community-run
Albion Online Data API (https://www.albion-online-data.com/).
Item IDs are extracted from natural-language queries using regex
and a display-name-to-API-ID mapping.
"""

import re

import httpx

from app.core.config.settings import (
    ALBION_DATA_API_BASE_URL,
    ALBION_DATA_API_PRICES_ENDPOINT,
    ALBION_DATA_API_TIMEOUT_SECONDS,
)
from app.core.config.constants import ALBION_CITIES
from app.core.config.albion_config import ITEM_NAME_TO_API_ID
from app.core.domain.models import MarketEntry

_CITIES_PARAM = ",".join(ALBION_CITIES)


def _extract_item_ids(query: str) -> list[str]:
    """Extract Albion item API IDs from a natural-language query.

    First tries to match explicit API IDs (e.g. T8_2H_AXE). If none are
    found, falls back to tier + display name matching using ITEM_NAME_TO_API_ID.
    Returns an empty list if no recognisable items are found.
    """
    pattern = r"\b(T[1-8]_[A-Z0-9_]+)\b"
    found = re.findall(pattern, query.upper())
    if found:
        return found

    # Fallback: look for tier mentions and item name keywords
    tier_match = re.search(r"\bT([1-8])\b", query.upper())
    if tier_match:
        tier = f"T{tier_match.group(1)}"
        matched: list[str] = []
        q_lower = query.lower()

        # Use the correct API IDs from the mapping
        for display_name, api_id in ITEM_NAME_TO_API_ID.items():
            if display_name.lower() in q_lower:
                matched.append(f"{tier}_{api_id}")

        if matched:
            return matched

    return []


def _parse_market_entry(raw: dict[str, str | int]) -> MarketEntry | None:
    """Parse a single raw API response dict into a MarketEntry.

    Returns None if required fields are missing or have unexpected types.
    """
    try:
        return MarketEntry(
            item_id=str(raw["item_id"]),
            city=str(raw["city"]),
            sell_price_min=int(raw.get("sell_price_min", 0)),
            sell_price_max=int(raw.get("sell_price_max", 0)),
            buy_price_min=int(raw.get("buy_price_min", 0)),
            buy_price_max=int(raw.get("buy_price_max", 0)),
            last_updated=str(raw.get("sell_price_min_date", "")),
        )
    except (KeyError, ValueError):
        return None


async def fetch_market_prices(query: str) -> list[MarketEntry]:
    """Fetch live market prices for items mentioned in the query.

    Queries all Albion cities and filters out entries where all prices are 0
    (no active listings). Returns an empty list if no item IDs are found or
    no listings are available.
    """
    item_ids = _extract_item_ids(query)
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

    entries = [_parse_market_entry(entry) for entry in raw_entries]
    # Filter out entries where all prices are 0 (no active listings)
    return [
        entry
        for entry in entries
        if entry is not None and (entry.sell_price_min > 0 or entry.buy_price_max > 0)
    ]
