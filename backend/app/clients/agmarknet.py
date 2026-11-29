"""Agmarknet (data.gov.in) HTTP Client with in-process cache and provenance tagging.

API: https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070
Source: Directorate of Marketing & Inspection, Ministry of Agriculture & Farmers Welfare, GoI.
Attribution: Required under NDSAP / data.gov.in terms of use.

Provenance tiers:
  live    — API responded; data fetched within MARKET_CACHE_TTL_SECONDS (default 6h)
  cached  — In-process cache hit; data age between 6h and 24h
  unavailable — API key missing, upstream failure, or commodity unmapped

Invariants:
  1. Never fabricate prices. Return 'unavailable' on any failure.
  2. No scraping. Only official REST API used.
  3. API key read from environment; never logged or exposed in responses.
  4. Rate-limit errors (429) are treated as transient failures; cached data returned.
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

# In-process cache: key = (commodity, state) -> (records, fetched_at_utc)
_price_cache: Dict[Tuple[str, str], Tuple[List[Dict[str, Any]], datetime]] = {}
_cache_lock = asyncio.Lock()

AGMARKNET_RESOURCE_ID = "9ef84268-d588-465a-a308-a864a43d0070"
ATTRIBUTION = (
    "Source: Directorate of Marketing & Inspection, "
    "Ministry of Agriculture & Farmers Welfare, Government of India via data.gov.in"
)


def _cache_age_seconds(fetched_at: datetime) -> float:
    return (datetime.now(timezone.utc) - fetched_at).total_seconds()


def _get_provenance(fetched_at: datetime) -> str:
    age = _cache_age_seconds(fetched_at)
    if age <= settings.MARKET_CACHE_TTL_SECONDS:
        return "live"
    if age <= settings.MARKET_MAX_STALE_SECONDS:
        return "cached"
    return "unavailable"


async def fetch_mandi_prices(
    commodity: str,
    state: str = "Karnataka",
    limit: int = 50,
) -> Tuple[List[Dict[str, Any]], str]:
    """
    Fetch today's mandi prices for a commodity from Agmarknet via data.gov.in.

    Returns:
        (records, provenance) where provenance is 'live', 'cached', or 'unavailable'.
        records is [] when provenance is 'unavailable'.

    Raises: Never. All failures are caught and return unavailable.
    """
    if not settings.AGMARKNET_API_KEY:
        logger.warning("AGMARKNET_API_KEY not configured; market prices unavailable.")
        return [], "unavailable"

    cache_key = (commodity.lower(), state.lower())

    async with _cache_lock:
        if cache_key in _price_cache:
            cached_records, fetched_at = _price_cache[cache_key]
            age = _cache_age_seconds(fetched_at)
            if age <= settings.MARKET_MAX_STALE_SECONDS:
                provenance = _get_provenance(fetched_at)
                logger.debug(
                    "Agmarknet cache hit: commodity=%s state=%s age=%.0fs provenance=%s",
                    commodity, state, age, provenance,
                )
                return cached_records, provenance

    # Attempt live fetch
    params = {
        "api-key": settings.AGMARKNET_API_KEY,
        "format": "json",
        "limit": limit,
        "filters[commodity]": commodity,
        "filters[state]": state,
    }
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(
                settings.HTTP_READ_TIMEOUT_SECONDS,
                connect=settings.HTTP_CONNECT_TIMEOUT_SECONDS,
            )
        ) as client:
            url = f"https://api.data.gov.in/resource/{AGMARKNET_RESOURCE_ID}"
            response = await client.get(url, params=params)

        if response.status_code == 429:
            logger.warning("Agmarknet rate limit hit (429) for commodity=%s", commodity)
            # Return stale cache if available
            async with _cache_lock:
                if cache_key in _price_cache:
                    cached_records, fetched_at = _price_cache[cache_key]
                    return cached_records, "cached"
            return [], "unavailable"

        response.raise_for_status()
        data = response.json()
        records: List[Dict[str, Any]] = data.get("records", [])

        # Normalise field names (data.gov.in uses lowercase with underscores)
        normalised = []
        for r in records:
            normalised.append({
                "market": r.get("market", ""),
                "district": r.get("district", ""),
                "state": r.get("state", state),
                "commodity": r.get("commodity", commodity),
                "variety": r.get("variety", ""),
                "min_price_inr": _safe_float(r.get("min_price")),
                "max_price_inr": _safe_float(r.get("max_price")),
                "modal_price_inr": _safe_float(r.get("modal_price")),
                "arrival_date": r.get("arrival_date", ""),
            })

        fetched_at = datetime.now(timezone.utc)
        async with _cache_lock:
            _price_cache[cache_key] = (normalised, fetched_at)

        logger.info(
            "Agmarknet live fetch: commodity=%s state=%s records=%d",
            commodity, state, len(normalised),
        )
        return normalised, "live"

    except httpx.TimeoutException:
        logger.warning("Agmarknet timeout for commodity=%s state=%s", commodity, state)
    except httpx.HTTPStatusError as exc:
        logger.warning("Agmarknet HTTP error %s for commodity=%s", exc.response.status_code, commodity)
    except Exception as exc:
        logger.error("Agmarknet unexpected error: %s", exc)

    # Return stale cache if available
    async with _cache_lock:
        if cache_key in _price_cache:
            cached_records, fetched_at = _price_cache[cache_key]
            if _cache_age_seconds(fetched_at) <= settings.MARKET_MAX_STALE_SECONDS:
                return cached_records, "cached"

    return [], "unavailable"


def _safe_float(value: Any) -> Optional[float]:
    """Convert price string/number to float; return None on failure."""
    if value is None:
        return None
    try:
        return float(str(value).replace(",", "").strip())
    except (ValueError, TypeError):
        return None
