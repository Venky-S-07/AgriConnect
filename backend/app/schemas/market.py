"""Pydantic v2 schemas for M5A Market Intelligence API responses."""

from typing import List, Optional
from pydantic import BaseModel, Field


class MandiRecord(BaseModel):
    market: str
    district: str
    state: str
    commodity: str
    variety: str
    min_price_inr: Optional[float] = None
    max_price_inr: Optional[float] = None
    modal_price_inr: Optional[float] = None
    arrival_date: str
    distance_km: Optional[float] = Field(
        default=None,
        description="Great-circle Haversine distance in km from farm parcel to verified APMC market yard. null if coordinates unverified.",
    )
    proximity_status: str = Field(
        default="STATE_LEVEL",
        description="GEO_RANKED (verified coordinates) | DISTRICT_MATCH (district match only, no coordinates) | STATE_LEVEL (statewide entry, proximity unranked)",
    )
    coordinate_provenance: Optional[str] = Field(
        default=None,
        description="Provenance of mandi coordinates, e.g. verified_apmc_yard_osm, or null if unmapped.",
    )


class SellVsStoreResult(BaseModel):
    signal: str = Field(
        description=(
            "ABOVE_BENCHMARK | NEAR_BENCHMARK | "
            "BELOW_BENCHMARK | UNSUPPORTED | NO_PRICE_DATA"
        )
    )
    modal_price_inr: Optional[float] = None
    benchmark_price_low_inr: Optional[float] = Field(
        default=None,
        description="Lower bound of government seasonal reference benchmark in INR/q.",
    )
    benchmark_price_high_inr: Optional[float] = Field(
        default=None,
        description="Upper bound of government seasonal reference benchmark in INR/q.",
    )
    # Backward-compatible aliases for existing consumers
    seasonal_range_low_inr: Optional[float] = Field(
        default=None,
        description="Alias for benchmark_price_low_inr.",
    )
    seasonal_range_high_inr: Optional[float] = Field(
        default=None,
        description="Alias for benchmark_price_high_inr.",
    )
    benchmark_type: Optional[str] = Field(
        default=None,
        description="GOVERNMENT_MSP | GOVERNMENT_FRP | STATE_PRICE_BULLETIN | null",
    )
    benchmark_year: Optional[str] = Field(
        default=None,
        description="Notification or bulletin year, e.g. 2023-24.",
    )
    reasoning_en: str
    reasoning_kn: str
    reference_source: Optional[str] = None


class MarketPriceResponse(BaseModel):
    farm_id: int
    farm_name: str
    crop_id: str
    crop_name_en: str
    crop_name_kn: str
    current_season: str
    data_provenance: str = Field(
        description="live | cached | unavailable"
    )
    price_date: Optional[str] = Field(
        default=None,
        description="Date of most recent price records (from arrival_date field), or null if unavailable.",
    )
    farm_district: Optional[str] = Field(
        default=None,
        description="Geocoded district of the farm parcel, or null if unresolvable.",
    )
    nearest_mandis: List[MandiRecord]
    sell_vs_store: SellVsStoreResult
    disclaimer_en: str
    disclaimer_kn: str
    attribution: str
    generated_at_utc: str
