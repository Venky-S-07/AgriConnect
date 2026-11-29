"""Geocoding API router for AgriConnect.

Endpoints:
- GET /api/v1/geo/search?q={query}
- GET /api/v1/geo/reverse?lat={lat}&lon={lon}
"""

import unicodedata
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.clients.nominatim import (
    GeocodingClient,
    GeocodingServiceUnavailable,
    nominatim_client,
)
from app.core.security import require_active_consent
from app.models import Farmer
from app.schemas.geo import GeoReverseResponse, GeoSearchResponse

router = APIRouter(prefix="/geo", tags=["Geocoding"])


def get_geocoding_client() -> GeocodingClient:
    """Dependency provider for GeocodingClient."""
    return nominatim_client


def _contains_control_characters(text: str) -> bool:
    """Detect ASCII or Unicode control characters."""
    for ch in text:
        if ord(ch) < 32 or (127 <= ord(ch) <= 159) or unicodedata.category(ch).startswith("C"):
            return True
    return False


@router.get("/search", response_model=GeoSearchResponse)
async def search_places(
    q: str = Query(..., description="Village or taluk place search query"),
    current_farmer: Farmer = Depends(require_active_consent),
    geocoding_client: GeocodingClient = Depends(get_geocoding_client),
) -> GeoSearchResponse:
    """
    Forward village/taluk geocoding search.
    - Scoped to India with Karnataka viewbox bias.
    - Requires active DPDP general consent (HTTP 403 if withdrawn).
    - Query must be between 3 and 100 characters; control characters rejected (HTTP 422).
    - Returns up to 5 candidate results.
    - On provider outage/timeout, returns HTTP 503 with GEOCODING_SERVICE_UNAVAILABLE.
    """
    # 1. Reject control characters
    if _contains_control_characters(q):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Search query contains invalid control characters",
        )

    # 2. Trim whitespace and check length bounds
    clean_q = q.strip()
    if len(clean_q) < 3:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Search query must be at least 3 characters long",
        )
    if len(clean_q) > 100:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Search query must not exceed 100 characters",
        )

    # 3. Call Geocoding client
    try:
        results = await geocoding_client.search_places(clean_q)
        return GeoSearchResponse(
            query=clean_q,
            count=len(results),
            results=results,
        )
    except GeocodingServiceUnavailable as err:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"GEOCODING_SERVICE_UNAVAILABLE: {str(err)}",
        )


@router.get("/reverse", response_model=GeoReverseResponse)
async def reverse_geocode(
    lat: float = Query(..., description="Latitude coordinate"),
    lon: float = Query(..., description="Longitude coordinate"),
    current_farmer: Farmer = Depends(require_active_consent),
    geocoding_client: GeocodingClient = Depends(get_geocoding_client),
) -> GeoReverseResponse:
    """
    Reverse geocoding confirmation helper.
    - Validates coordinate bounds: -90 <= lat <= 90 and -180 <= lon <= 180 (HTTP 422).
    - Never clamps coordinates; preserves original full-precision values.
    - Non-blocking: on lookup failure or provider outage, returns HTTP 200 with resolved=False.
    """
    # 1. Coordinate bounds validation (no silent clamping)
    if not (-90.0 <= lat <= 90.0) or not (-180.0 <= lon <= 180.0):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid coordinates: latitude must be between -90 and 90, longitude must be between -180 and 180",
        )

    # 2. Call Geocoding client
    result = await geocoding_client.reverse_geocode(lat=lat, lon=lon)
    return result
