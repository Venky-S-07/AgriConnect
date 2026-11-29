"""Pydantic v2 schemas for AgriConnect Weather API."""

from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


WeatherDataSource = Literal[
    "live",
    "fresh_cache",
    "stale_cache",
    "climatological_normals",
    "unavailable",
]

ForecastPeriod = Literal["short_range", "medium_range"]


class CurrentWeather(BaseModel):
    """
    Current observed or modeled meteorological metrics from Open-Meteo.
    All metrics are nullable: any omitted provider variable is null (never fabricated).
    Precipitation probability is strictly forecast-only and omitted from current conditions.
    """
    model_config = ConfigDict(from_attributes=True)

    temperature_c: Optional[float] = None
    relative_humidity_pct: Optional[float] = None
    precipitation_mm: Optional[float] = None
    wind_speed_kmh: Optional[float] = None
    wind_direction_deg: Optional[float] = None
    weather_code: Optional[int] = None


class DailyForecastItem(BaseModel):
    """Daily forecast item in the 7-day forecast horizon."""
    model_config = ConfigDict(from_attributes=True)

    date: str = Field(..., description="Date string YYYY-MM-DD")
    temp_max_c: Optional[float] = None
    temp_min_c: Optional[float] = None
    precipitation_sum_mm: Optional[float] = None
    precipitation_probability_pct: Optional[float] = None
    weather_code: Optional[int] = None
    forecast_horizon_days: int = Field(..., ge=1, le=7)
    forecast_period: ForecastPeriod = Field(
        ...,
        description="'short_range' for days 1-3; 'medium_range' for days 4-7",
    )


class HourlyForecastItem(BaseModel):
    """Consecutive 3-hour forecast interval covering the next 24 hours."""
    model_config = ConfigDict(from_attributes=True)

    time_utc: datetime
    temperature_c: Optional[float] = None
    precipitation_mm: Optional[float] = None
    precipitation_probability_pct: Optional[float] = None
    wind_speed_kmh: Optional[float] = None
    weather_code: Optional[int] = None
    is_expired: bool = False


class DistrictNormalItem(BaseModel):
    """Evidence-based IMD monthly climatological normal profile for a verified district."""
    model_config = ConfigDict(from_attributes=True)

    district_id: str
    district_name_en: str
    district_name_kn: str
    month: int = Field(..., ge=1, le=12)
    mean_daily_max_temp_c: float
    mean_daily_min_temp_c: float
    monthly_rainfall_mm: float
    rainy_days_count: float
    mean_relative_humidity_pct: float
    source_document: str
    reference_period: str
    curation_date: str
    verified_by: str


class ManualAssessmentItem(BaseModel):
    """Structured Tier 4 manual observation guidance when no data is available."""
    model_config = ConfigDict(from_attributes=True)

    guidance_code: str = "MANUAL_FIELD_ASSESSMENT_REQUIRED"
    steps: List[str]


class WeatherProvenance(BaseModel):
    """Provenance and freshness metadata for weather responses."""
    model_config = ConfigDict(from_attributes=True)

    data_source: WeatherDataSource
    fetched_at_utc: datetime
    model_valid_at_utc: Optional[datetime] = None
    cache_age_seconds: int = 0
    is_stale: bool = False
    warning_code: Optional[str] = None


class ActiveCropContext(BaseModel):
    """Active crop cultivation context associated with the farm parcel."""
    model_config = ConfigDict(from_attributes=True)

    crop_id: str
    crop_name_en: str
    crop_name_kn: str
    current_stage: str


class ForecastContainer(BaseModel):
    """Container for daily and hourly forecast slices."""
    model_config = ConfigDict(from_attributes=True)

    daily: List[DailyForecastItem] = []
    hourly_24h: List[HourlyForecastItem] = []


class WeatherResponse(BaseModel):
    """
    Unified Weather API response contract for GET /api/v1/farms/{farm_id}/weather.
    When data_source is 'climatological_normals', current and forecast are null.
    When data_source is 'unavailable', current, forecast, and climatological_normals are null.
    """
    model_config = ConfigDict(from_attributes=True)

    farm_id: int
    farm_name: str
    latitude: float
    longitude: float
    timezone: str = "Asia/Kolkata"
    active_crop: Optional[ActiveCropContext] = None
    provenance: WeatherProvenance
    current: Optional[CurrentWeather] = None
    forecast: Optional[ForecastContainer] = None
    climatological_normals: Optional[DistrictNormalItem] = None
    manual_assessment: Optional[ManualAssessmentItem] = None
