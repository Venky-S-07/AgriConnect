"""OpenStreetMap Nominatim Geocoding Client with shared rate limiting and 24-hour in-process caching.

Strict Invariants:
1. Shared process-wide rate limiter enforcing <= 1 outbound request per second.
2. In-process cache (24h TTL) checked BEFORE acquiring the limiter or making external calls.
3. Explicit User-Agent header complying with Nominatim usage policy.
4. Zero farmer PII transmitted (sanitized place query or numeric coordinates only).
5. No automated retry loops.
6. Reverse lookup failure returns non-blocking structured schema preserving original coordinates.
"""

import asyncio
from datetime import datetime, timezone
import time
from typing import Dict, List, Optional, Tuple
import httpx

from app.core.config import settings
from app.schemas.geo import GeoReverseResponse, GeoSearchResultItem


class GeocodingServiceUnavailable(Exception):
    """Raised when external geocoding provider fails, times out, or rate limits."""
    pass


class NominatimRateLimiter:
    """Process-wide rate limiter guaranteeing >= min_interval seconds between outbound requests."""

    def __init__(self, min_interval_seconds: float = 1.0):
        self.min_interval = min_interval_seconds
        self._lock: Optional[asyncio.Lock] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._last_request_time: float = 0.0

    @property
    def lock(self) -> asyncio.Lock:
        try:
            current_loop = asyncio.get_running_loop()
        except RuntimeError:
            current_loop = None

        if self._lock is None or (current_loop is not None and self._loop != current_loop):
            self._lock = asyncio.Lock()
            self._loop = current_loop
        return self._lock

    async def acquire(self) -> None:
        async with self.lock:
            now = time.monotonic()
            elapsed = now - self._last_request_time
            if elapsed < self.min_interval:
                await asyncio.sleep(self.min_interval - elapsed)
            self._last_request_time = time.monotonic()

    def reset(self) -> None:
        """Reset the rate limiter timestamp and lock state (primarily for tests)."""
        self._last_request_time = 0.0
        self._lock = None
        self._loop = None


# Module-level shared rate limiter instance
_SHARED_LIMITER = NominatimRateLimiter(settings.NOMINATIM_MIN_INTERVAL_SECONDS)


class GeocodingClient:
    """Client for OpenStreetMap Nominatim forward search and reverse geocoding."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        user_agent: Optional[str] = None,
        rate_limiter: Optional[NominatimRateLimiter] = None,
    ):
        self.base_url = (base_url or settings.NOMINATIM_BASE_URL).rstrip("/")
        self.user_agent = user_agent or settings.NOMINATIM_USER_AGENT
        self.rate_limiter = rate_limiter or _SHARED_LIMITER

        # In-memory process-local caches:
        # Forward: sanitized_query -> (timestamp_monotonic, List[GeoSearchResultItem])
        self._forward_cache: Dict[str, Tuple[float, List[GeoSearchResultItem]]] = {}
        # Reverse: (round(lat, 4), round(lon, 4)) -> (timestamp_monotonic, GeoReverseResponse)
        self._reverse_cache: Dict[Tuple[float, float], Tuple[float, GeoReverseResponse]] = {}

        self.cache_ttl_seconds = float(settings.GEO_CACHE_TTL_SECONDS)

    def clear_cache(self) -> None:
        """Clear both forward and reverse in-memory caches."""
        self._forward_cache.clear()
        self._reverse_cache.clear()

    @staticmethod
    def _sanitize_query(query: str) -> str:
        """Trim whitespace and normalize query string."""
        return query.strip()

    @staticmethod
    def _extract_hierarchy(address: Dict[str, str]) -> Tuple[Optional[str], Optional[str], Optional[str], str, str]:
        """
        Extract administrative hierarchy from Nominatim address dict:
        (village_or_town, taluk, district, state, country)
        """
        village_or_town = (
            address.get("village")
            or address.get("town")
            or address.get("hamlet")
            or address.get("suburb")
            or address.get("city")
        )
        taluk = (
            address.get("county")
            or address.get("taluk")
            or address.get("subdistrict")
            or address.get("tehsil")
        )
        district = (
            address.get("state_district")
            or address.get("district")
        )
        state = address.get("state", "Unknown")
        country = address.get("country", "India")
        return village_or_town, taluk, district, state, country

    async def search_places(self, query: str) -> List[GeoSearchResultItem]:
        """
        Forward village/taluk geocoding.
        1. Checks in-memory cache first (24h TTL).
        2. Acquires shared rate limiter (<= 1 req/sec).
        3. Calls Nominatim /search with India scoping and Karnataka viewbox bias.
        4. Returns up to 5 candidates.
        """
        clean_q = self._sanitize_query(query)
        cache_key = clean_q.lower()

        # Step 1: Pre-call Cache Lookup
        now_mono = time.monotonic()
        if cache_key in self._forward_cache:
            ts, cached_items = self._forward_cache[cache_key]
            if (now_mono - ts) <= self.cache_ttl_seconds:
                # Return cached candidates marked with source="cache"
                return [
                    GeoSearchResultItem(
                        place_id=item.place_id,
                        display_name=item.display_name,
                        village_or_town=item.village_or_town,
                        taluk=item.taluk,
                        district=item.district,
                        state=item.state,
                        country=item.country,
                        latitude=item.latitude,
                        longitude=item.longitude,
                        source="cache",
                    )
                    for item in cached_items
                ]

        # Step 2: Outbound Provider Request (Rate Limiter acquired inside client context)
        url = f"{self.base_url}/search"
        params = {
            "q": clean_q,
            "format": "jsonv2",
            "addressdetails": 1,
            "limit": 5,
            "countrycodes": "in",
            "viewbox": "74.0,11.5,78.5,18.5",  # Karnataka bounding box bias
            "bounded": 0,
        }
        headers = {
            "User-Agent": self.user_agent,
            "Accept": "application/json",
        }
        timeout = httpx.Timeout(
            settings.HTTP_READ_TIMEOUT_SECONDS,
            connect=settings.HTTP_CONNECT_TIMEOUT_SECONDS,
        )

        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                await self.rate_limiter.acquire()
                resp = await client.get(url, params=params, headers=headers)
                resp.raise_for_status()
                raw_data = resp.json()
        except (httpx.TimeoutException, httpx.HTTPStatusError, httpx.RequestError) as err:
            raise GeocodingServiceUnavailable(
                f"Geocoding service temporarily unavailable: {str(err)}"
            ) from err

        if not isinstance(raw_data, list):
            raw_data = []

        results: List[GeoSearchResultItem] = []
        for entry in raw_data[:5]:
            try:
                lat = float(entry["lat"])
                lon = float(entry["lon"])
                address = entry.get("address", {})
                v_town, taluk, dist, st, cntry = self._extract_hierarchy(address)

                results.append(
                    GeoSearchResultItem(
                        place_id=str(entry.get("place_id", "")),
                        display_name=entry.get("display_name", clean_q),
                        village_or_town=v_town,
                        taluk=taluk,
                        district=dist,
                        state=st,
                        country=cntry,
                        latitude=lat,
                        longitude=lon,
                        source="nominatim",
                    )
                )
            except (KeyError, ValueError, TypeError):
                continue

        # Cache successful search results (even if empty list)
        self._forward_cache[cache_key] = (time.monotonic(), results)
        return results

    async def reverse_geocode(self, lat: float, lon: float) -> GeoReverseResponse:
        """
        Reverse geocoding confirmation helper.
        1. Checks in-memory cache first (24h TTL, rounded to 4 decimals ~11m).
        2. Acquires shared rate limiter (<= 1 req/sec).
        3. Calls Nominatim /reverse.
        4. Preserves original coordinates on both success and failure (non-blocking).
        """
        cache_key = (round(lat, 4), round(lon, 4))
        now_mono = time.monotonic()

        # Step 1: Pre-call Cache Lookup
        if cache_key in self._reverse_cache:
            ts, cached_resp = self._reverse_cache[cache_key]
            if (now_mono - ts) <= self.cache_ttl_seconds:
                # Return cached copy with original requested coordinates and source="cache"
                return GeoReverseResponse(
                    resolved=cached_resp.resolved,
                    reason_code=cached_resp.reason_code,
                    latitude=lat,
                    longitude=lon,
                    display_name=cached_resp.display_name,
                    village_or_town=cached_resp.village_or_town,
                    taluk=cached_resp.taluk,
                    district=cached_resp.district,
                    state=cached_resp.state,
                    country=cached_resp.country,
                    source="cache" if cached_resp.resolved else cached_resp.source,
                )

        # Step 2: Outbound Provider Request (Rate Limiter acquired inside client context)
        url = f"{self.base_url}/reverse"
        params = {
            "lat": lat,
            "lon": lon,
            "format": "jsonv2",
            "addressdetails": 1,
        }
        headers = {
            "User-Agent": self.user_agent,
            "Accept": "application/json",
        }
        timeout = httpx.Timeout(
            settings.HTTP_READ_TIMEOUT_SECONDS,
            connect=settings.HTTP_CONNECT_TIMEOUT_SECONDS,
        )

        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                await self.rate_limiter.acquire()
                resp = await client.get(url, params=params, headers=headers)
                if resp.status_code == 404 or resp.status_code == 400:
                    failure_resp = GeoReverseResponse(
                        resolved=False,
                        reason_code="PLACE_NOT_FOUND",
                        latitude=lat,
                        longitude=lon,
                        source="unresolved",
                    )
                    self._reverse_cache[cache_key] = (time.monotonic(), failure_resp)
                    return failure_resp

                resp.raise_for_status()
                data = resp.json()

                if not isinstance(data, dict) or "error" in data or not data.get("display_name"):
                    failure_resp = GeoReverseResponse(
                        resolved=False,
                        reason_code="PLACE_NOT_FOUND",
                        latitude=lat,
                        longitude=lon,
                        source="unresolved",
                    )
                    self._reverse_cache[cache_key] = (time.monotonic(), failure_resp)
                    return failure_resp

                address = data.get("address", {})
                v_town, taluk, dist, st, cntry = self._extract_hierarchy(address)

                success_resp = GeoReverseResponse(
                    resolved=True,
                    reason_code="SUCCESS",
                    latitude=lat,
                    longitude=lon,
                    display_name=data.get("display_name"),
                    village_or_town=v_town,
                    taluk=taluk,
                    district=dist,
                    state=st,
                    country=cntry,
                    source="nominatim",
                )
                self._reverse_cache[cache_key] = (time.monotonic(), success_resp)
                return success_resp

        except (httpx.TimeoutException, httpx.HTTPStatusError, httpx.RequestError):
            # Provider failure: non-blocking, returns resolved=False with PROVIDER_UNAVAILABLE
            return GeoReverseResponse(
                resolved=False,
                reason_code="PROVIDER_UNAVAILABLE",
                latitude=lat,
                longitude=lon,
                source="unresolved",
            )


# Default shared client instance
nominatim_client = GeocodingClient()
