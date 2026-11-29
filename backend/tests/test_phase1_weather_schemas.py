"""Unit tests for Milestone 3 — Phase 1: Configuration, Schemas & IMD Climatology Gating."""

from datetime import datetime, timezone
import pytest
from pydantic import ValidationError

from app.core.config import settings
from app.knowledge.climatology import (
    haversine_distance_km,
    load_district_normals,
    resolve_district_normals,
)
from app.schemas.geo import (
    GeoReverseResponse,
    GeoSearchResponse,
    GeoSearchResultItem,
)
from app.schemas.weather import (
    ActiveCropContext,
    CurrentWeather,
    DailyForecastItem,
    DistrictNormalItem,
    ForecastContainer,
    HourlyForecastItem,
    ManualAssessmentItem,
    WeatherProvenance,
    WeatherResponse,
)


# --- 1. Upstream Configuration Tests ---

def test_phase1_config_settings_defaults():
    """Verify that M3 configuration parameters load with approved defaults."""
    assert settings.DEFAULT_TIMEZONE == "Asia/Kolkata"
    assert "open-meteo.com" in settings.OPEN_METEO_BASE_URL
    assert "nominatim.openstreetmap.org" in settings.NOMINATIM_BASE_URL
    assert "AgriConnect" in settings.NOMINATIM_USER_AGENT
    assert settings.HTTP_CONNECT_TIMEOUT_SECONDS == 5.0
    assert settings.HTTP_READ_TIMEOUT_SECONDS == 10.0
    assert settings.WEATHER_CACHE_TTL_SECONDS == 10800  # 3 hours
    assert settings.WEATHER_MAX_STALE_SECONDS == 86400  # 24 hours
    assert settings.GEO_CACHE_TTL_SECONDS == 86400      # 24 hours
    assert settings.NOMINATIM_MIN_INTERVAL_SECONDS == 1.0


# --- 2. Weather Schema Tests ---

def test_current_weather_all_fields_nullable():
    """Verify that all metrics in CurrentWeather are nullable and default to None."""
    current = CurrentWeather()
    assert current.temperature_c is None
    assert current.relative_humidity_pct is None
    assert current.precipitation_mm is None
    assert current.wind_speed_kmh is None
    assert current.wind_direction_deg is None
    assert current.weather_code is None
    assert not hasattr(current, "precipitation_probability_pct")


def test_current_weather_with_valid_values():
    """Verify CurrentWeather serialization with valid numeric values."""
    current = CurrentWeather(
        temperature_c=28.5,
        relative_humidity_pct=65.0,
        precipitation_mm=0.0,
        wind_speed_kmh=12.4,
        wind_direction_deg=180.0,
        weather_code=1,
    )
    assert current.temperature_c == 28.5
    assert current.weather_code == 1


def test_daily_forecast_item_validation():
    """Verify DailyForecastItem requires valid dates and forecast periods."""
    item = DailyForecastItem(
        date="2026-11-18",
        temp_max_c=30.0,
        temp_min_c=18.0,
        precipitation_sum_mm=2.5,
        precipitation_probability_pct=20,
        weather_code=2,
        forecast_horizon_days=1,
        forecast_period="short_range",
    )
    assert item.forecast_period == "short_range"

    # Invalid forecast period should raise ValidationError
    with pytest.raises(ValidationError):
        DailyForecastItem(
            date="2026-11-18",
            forecast_horizon_days=1,
            forecast_period="invalid_period",  # type: ignore
        )

    # Invalid horizon day (>7) should raise ValidationError
    with pytest.raises(ValidationError):
        DailyForecastItem(
            date="2026-11-18",
            forecast_horizon_days=8,
            forecast_period="medium_range",
        )


def test_hourly_forecast_item_utc_timestamp():
    """Verify HourlyForecastItem handles UTC timestamps and default is_expired=False."""
    now_utc = datetime.now(timezone.utc)
    item = HourlyForecastItem(
        time_utc=now_utc,
        temperature_c=25.0,
        precipitation_mm=0.0,
        precipitation_probability_pct=10,
        wind_speed_kmh=8.5,
        weather_code=0,
    )
    assert item.time_utc == now_utc
    assert item.is_expired is False


def test_weather_provenance_enums():
    """Verify WeatherProvenance accepts only the 5 approved data_source enums."""
    valid_sources = [
        "live",
        "fresh_cache",
        "stale_cache",
        "climatological_normals",
        "unavailable",
    ]
    now = datetime.now(timezone.utc)
    for src in valid_sources:
        prov = WeatherProvenance(data_source=src, fetched_at_utc=now)
        assert prov.data_source == src

    with pytest.raises(ValidationError):
        WeatherProvenance(data_source="invalid_source", fetched_at_utc=now)  # type: ignore


def test_unified_weather_response_contract():
    """Verify complete WeatherResponse contract serialization."""
    now = datetime.now(timezone.utc)
    response = WeatherResponse(
        farm_id=10,
        farm_name="Bangarapet Farm",
        latitude=12.9772,
        longitude=78.2045,
        timezone="Asia/Kolkata",
        active_crop=ActiveCropContext(
            crop_id="tomato",
            crop_name_en="Tomato",
            crop_name_kn="ಟೊಮೆಟೊ",
            current_stage="FLOWERING",
        ),
        provenance=WeatherProvenance(
            data_source="live",
            fetched_at_utc=now,
            model_valid_at_utc=now,
            cache_age_seconds=0,
            is_stale=False,
        ),
        current=CurrentWeather(temperature_c=27.5, weather_code=1),
        forecast=ForecastContainer(
            daily=[
                DailyForecastItem(
                    date="2026-11-18",
                    temp_max_c=29.0,
                    temp_min_c=17.5,
                    forecast_horizon_days=1,
                    forecast_period="short_range",
                )
            ],
            hourly_24h=[],
        ),
    )
    assert response.farm_id == 10
    assert response.provenance.data_source == "live"
    assert response.active_crop.crop_id == "tomato"
    assert response.timezone == "Asia/Kolkata"


# --- 3. Geocoding Schema Tests ---

def test_geo_search_response_count_matches_results():
    """Verify GeoSearchResponse schema structure."""
    candidate = GeoSearchResultItem(
        place_id="osm_987",
        display_name="Hosakote, Bengaluru Rural, Karnataka, India",
        village_or_town="Hosakote",
        taluk="Hosakote",
        district="Bengaluru Rural",
        state="Karnataka",
        country="India",
        latitude=13.0699,
        longitude=77.7981,
        source="nominatim",
    )
    resp = GeoSearchResponse(query="Hosakote", count=1, results=[candidate])
    assert resp.count == 1
    assert resp.results[0].place_id == "osm_987"
    assert resp.results[0].source == "nominatim"


def test_geo_reverse_response_preserves_coordinates_on_failure():
    """Verify GeoReverseResponse retains original coordinates even on failure."""
    failure_resp = GeoReverseResponse(
        resolved=False,
        reason_code="PLACE_NOT_FOUND",
        latitude=13.0,
        longitude=78.0,
        source="unresolved",
    )
    assert failure_resp.resolved is False
    assert failure_resp.latitude == 13.0
    assert failure_resp.longitude == 78.0
    assert failure_resp.reason_code == "PLACE_NOT_FOUND"
    assert failure_resp.display_name is None


# --- 4. Climatology & IMD Gating Tests ---

def test_haversine_distance_calculation():
    """Verify Haversine distance accuracy between known coordinates."""
    # Bangalore (12.9716, 77.5946) to Kolar (13.1367, 78.1292) straight-line distance is ~60.75 km
    dist = haversine_distance_km(12.9716, 77.5946, 13.1367, 78.1292)
    assert 58.0 < dist < 63.0


def test_climatology_safety_gate_empty_store_returns_none():
    """
    CRITICAL SAFETY GATE:
    When district_normals.json is empty (unseeded with verified IMD data),
    resolve_district_normals must safely return None (clean fallback to Tier 4).
    """
    normals = load_district_normals(reload=True)
    assert normals == []  # Unseeded, verified IMD tables gated

    result = resolve_district_normals(13.1367, 78.1292, month=11)
    assert result is None  # Gated fallback: zero fabricated values!


def test_climatology_invalid_month_returns_none():
    """Verify that invalid months (outside 1-12) return None immediately."""
    assert resolve_district_normals(13.0, 78.0, month=0) is None
    assert resolve_district_normals(13.0, 78.0, month=13) is None
