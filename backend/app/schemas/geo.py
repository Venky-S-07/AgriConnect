"""Pydantic v2 schemas for AgriConnect Geocoding API."""

from typing import List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


class GeoSearchResultItem(BaseModel):
    """Candidate place match returned from village/taluk forward search."""
    model_config = ConfigDict(from_attributes=True)

    place_id: str
    display_name: str
    village_or_town: Optional[str] = None
    taluk: Optional[str] = None
    district: Optional[str] = None
    state: str
    country: str
    latitude: float
    longitude: float
    source: Literal["nominatim", "cache"]


class GeoSearchResponse(BaseModel):
    """Response contract for forward place search: GET /api/v1/geo/search?q={query}."""
    model_config = ConfigDict(from_attributes=True)

    query: str
    count: int = Field(..., description="Number of results returned, must equal results.length")
    results: List[GeoSearchResultItem] = []


class GeoReverseResponse(BaseModel):
    """
    Response contract for reverse geocoding: GET /api/v1/geo/reverse?lat={lat}&lon={lon}.
    Original coordinates are strictly preserved even if reverse lookup fails.
    """
    model_config = ConfigDict(from_attributes=True)

    resolved: bool
    reason_code: Literal["SUCCESS", "PLACE_NOT_FOUND", "PROVIDER_UNAVAILABLE"]
    latitude: float
    longitude: float
    display_name: Optional[str] = None
    village_or_town: Optional[str] = None
    taluk: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    source: Literal["nominatim", "cache", "unresolved"]
