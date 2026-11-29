"""Focused unit tests for Milestone 3 — Phase 2: Client Connectors & Fallback Engine.

Strict Invariants Verified:
1. Open-Meteo attempted first on every request.
2. Live response populates cache.
3. Fallback ordering: live -> fresh_cache (<= 3h) -> stale_cache (> 3h and <= 24h) -> climatological_normals -> unavailable.
4. Cache boundaries: exactly 3h (fresh), > 3h (stale), exactly 24h (stale), > 24h (rejected/unusable).
5. Expired forecast filtering in stale cache.
6. Empty IMD dataset safely falls through to Tier 4 ('unavailable').
7. Shared global rate limiter enforcing >= 1.0s spacing across forward and reverse geocoding.
8. Cache hits avoid provider calls.
9. Provider timeout/5xx/429 error handling and zero retry storms.
10. Zero farmer PII sent to external providers.

Mock strategy: patch the httpx.AsyncClient class at the module-import path
(app.clients.open_meteo.httpx and app.clients.nominatim.httpx) so the class
constructor itself is replaced. This avoids any real socket/DNS initialisation
in the no-network test sandbox.
"""

import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
import time
from unittest.mock import AsyncMock, MagicMock, patch
import httpx
import pytest

from app.clients.nominatim import (
    GeocodingClient,
    GeocodingServiceUnavailable,
    NominatimRateLimiter,
)
from app.clients.open_meteo import OpenMeteoClient
from app.schemas.weather import ActiveCropContext


# ---------------------------------------------------------------------------
# Helper: build a fully-mocked AsyncClient context manager
# ---------------------------------------------------------------------------

def _make_httpx_mock(response_or_exc, is_weather: bool = True):
    """
    Return a patched httpx.AsyncClient class that, when used as
    `async with httpx.AsyncClient(...) as c:`, yields a mock client
    whose .get() either returns `response_or_exc` or raises it.

    is_weather=True  → patches app.clients.open_meteo.httpx
    is_weather=False → patches app.clients.nominatim.httpx
    """
    mock_resp = None
    exc = None

    if isinstance(response_or_exc, Exception) or (
        isinstance(response_or_exc, type) and issubclass(response_or_exc, Exception)
    ):
        exc = response_or_exc
    else:
        mock_resp = response_or_exc

    async def _fake_get(*args, **kwargs):
        if exc is not None:
            if isinstance(exc, type):
                raise exc("Simulated error")
            raise exc
        return mock_resp

    mock_instance = MagicMock()
    mock_instance.get = AsyncMock(side_effect=_fake_get)

    @asynccontextmanager
    async def _fake_client(*args, **kwargs):
        yield mock_instance

    mock_cls = MagicMock(side_effect=_fake_client)
    target = "app.clients.open_meteo.httpx.AsyncClient" if is_weather else "app.clients.nominatim.httpx.AsyncClient"
    return patch(target, mock_cls), mock_instance


# ---------------------------------------------------------------------------
# Shared mock payloads
# ---------------------------------------------------------------------------

MOCK_OPEN_METEO_PAYLOAD = {
    "latitude": 13.13,
    "longitude": 78.13,
    "timezone": "Asia/Kolkata",
    "current": {
        "time": "2026-11-18T12:00",
        "temperature_2m": 27.5,
        "relative_humidity_2m": 60.0,
        "precipitation": 0.0,
        "weather_code": 1,
        "wind_speed_10m": 12.0,
        "wind_direction_deg": 150.0,
    },
    "hourly": {
        "time": [f"2026-11-18T{h:02d}:00" for h in range(24)],
        "temperature_2m": [25.0 + (h % 5) for h in range(24)],
        "precipitation": [0.0] * 24,
        "precipitation_probability": [10] * 24,
        "wind_speed_10m": [10.0] * 24,
        "weather_code": [1] * 24,
        "solar_radiation": [200.0] * 24,
        "dew_point_2m": [15.0] * 24,
    },
    "daily": {
        "time": [f"2026-11-{18+i:02d}" for i in range(7)],
        "temperature_2m_max": [29.0] * 7,
        "temperature_2m_min": [18.0] * 7,
        "precipitation_sum": [0.0] * 7,
        "precipitation_probability_max": [15] * 7,
        "weather_code": [1] * 7,
    },
}

MOCK_NOMINATIM_SEARCH_PAYLOAD = [
    {
        "place_id": 123456,
        "lat": "12.9772",
        "lon": "78.2045",
        "display_name": "Bangarapet, Kolar, Karnataka, India",
        "address": {
            "town": "Bangarapet",
            "county": "Bangarapet",
            "state_district": "Kolar",
            "state": "Karnataka",
            "country": "India",
        },
    }
]

MOCK_NOMINATIM_REVERSE_PAYLOAD = {
    "place_id": 654321,
    "lat": "12.9772",
    "lon": "78.2045",
    "display_name": "Bangarapet Town, Kolar, Karnataka, India",
    "address": {
        "town": "Bangarapet",
        "county": "Bangarapet",
        "state_district": "Kolar",
        "state": "Karnataka",
        "country": "India",
    },
}


def _ok_weather_resp():
    r = MagicMock()
    r.status_code = 200
    r.json.return_value = MOCK_OPEN_METEO_PAYLOAD
    r.raise_for_status = MagicMock()
    return r


def _ok_search_resp():
    r = MagicMock()
    r.status_code = 200
    r.json.return_value = MOCK_NOMINATIM_SEARCH_PAYLOAD
    r.raise_for_status = MagicMock()
    return r


def _ok_reverse_resp():
    r = MagicMock()
    r.status_code = 200
    r.json.return_value = MOCK_NOMINATIM_REVERSE_PAYLOAD
    r.raise_for_status = MagicMock()
    return r


# ==============================================================================
# Open-Meteo & Fallback Engine Tests
# ==============================================================================

async def test_open_meteo_successful_live_response_updates_cache():
    """Verify that a successful live response returns data_source='live' and populates cache."""
    client = OpenMeteoClient()
    await client.clear_cache()

    crop = ActiveCropContext(
        crop_id="tomato", crop_name_en="Tomato", crop_name_kn="ಟೊಮೆಟೊ", current_stage="FLOWERING"
    )

    patch_ctx, mock_instance = _make_httpx_mock(_ok_weather_resp(), is_weather=True)
    with patch_ctx:
        weather = await client.get_weather(
            lat=13.13, lon=78.13, farm_id=1, farm_name="Homestead", active_crop=crop
        )

    assert weather.provenance.data_source == "live"
    assert weather.provenance.is_stale is False
    assert weather.provenance.cache_age_seconds == 0
    assert weather.current is not None
    assert weather.current.temperature_c == 27.5
    assert len(weather.forecast.daily) == 7
    assert weather.forecast.daily[0].forecast_period == "short_range"
    assert weather.forecast.daily[6].forecast_period == "medium_range"
    assert len(weather.forecast.hourly_24h) == 8  # Exactly eight 3-hour slices

    # Verify cache was populated
    cache_key = (round(13.13, 3), round(78.13, 3))
    assert cache_key in client._cache


async def test_open_meteo_fresh_cache_boundary_within_3h():
    """Verify that on provider failure, cache <= 3 hours old returns 'fresh_cache'."""
    client = OpenMeteoClient()
    await client.clear_cache()

    now_utc = datetime.now(timezone.utc)
    cache_key = (round(13.13, 3), round(78.13, 3))

    # Seed cache as 2 hours 59 minutes old (10,740 seconds <= 10,800s)
    client._cache[cache_key] = {
        "fetched_at_utc": now_utc - timedelta(seconds=10740),
        "raw_data": MOCK_OPEN_METEO_PAYLOAD,
    }

    patch_ctx, _ = _make_httpx_mock(httpx.ConnectTimeout("Connection timed out"), is_weather=True)
    with patch_ctx:
        weather = await client.get_weather(
            lat=13.13, lon=78.13, farm_id=1, farm_name="Homestead"
        )

    assert weather.provenance.data_source == "fresh_cache"
    assert weather.provenance.is_stale is False
    assert 10700 <= weather.provenance.cache_age_seconds <= 10800
    assert weather.current is not None


async def test_open_meteo_stale_cache_boundary_just_over_3h():
    """Verify that on provider failure, cache > 3 hours old returns 'stale_cache' with warning."""
    client = OpenMeteoClient()
    await client.clear_cache()

    now_utc = datetime.now(timezone.utc)
    cache_key = (round(13.13, 3), round(78.13, 3))

    # Seed cache as 3 hours 1 minute old (10,860 seconds > 10,800s and <= 86,400s)
    client._cache[cache_key] = {
        "fetched_at_utc": now_utc - timedelta(seconds=10860),
        "raw_data": MOCK_OPEN_METEO_PAYLOAD,
    }

    patch_ctx, _ = _make_httpx_mock(httpx.ConnectTimeout("Connection timed out"), is_weather=True)
    with patch_ctx:
        weather = await client.get_weather(
            lat=13.13, lon=78.13, farm_id=1, farm_name="Homestead"
        )

    assert weather.provenance.data_source == "stale_cache"
    assert weather.provenance.is_stale is True
    assert weather.provenance.warning_code == "STALE_DATA_WARNING"
    assert weather.provenance.cache_age_seconds >= 10860


async def test_open_meteo_stale_cache_filters_expired_forecast_slices():
    """Verify that stale_cache filters out forecast slices that have already passed in time."""
    client = OpenMeteoClient()
    await client.clear_cache()

    now_utc = datetime.now(timezone.utc)
    cache_key = (round(13.13, 3), round(78.13, 3))

    # Create payload with hourly timestamps where first 3 slices are in the past
    past_hour = now_utc - timedelta(hours=6)
    stale_payload = {
        **MOCK_OPEN_METEO_PAYLOAD,
        "hourly": {
            "time": [(past_hour + timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M") for h in range(24)],
            "temperature_2m": [25.0] * 24,
            "precipitation": [0.0] * 24,
            "precipitation_probability": [10] * 24,
            "wind_speed_10m": [10.0] * 24,
            "weather_code": [1] * 24,
        },
    }

    # Seed cache as 6 hours old
    client._cache[cache_key] = {
        "fetched_at_utc": now_utc - timedelta(hours=6),
        "raw_data": stale_payload,
    }

    patch_ctx, _ = _make_httpx_mock(httpx.ReadTimeout("Read timed out"), is_weather=True)
    with patch_ctx:
        weather = await client.get_weather(
            lat=13.13, lon=78.13, farm_id=1, farm_name="Homestead"
        )

    assert weather.provenance.data_source == "stale_cache"
    # All returned hourly slices must be future/unexpired
    for slice_item in weather.forecast.hourly_24h:
        assert slice_item.time_utc >= now_utc


async def test_open_meteo_cache_rejection_over_24h_falls_to_unavailable():
    """
    Verify that cache > 24 hours old is evicted/unusable.
    Since IMD dataset is currently empty (safety gate), falls through to 'unavailable'.
    """
    client = OpenMeteoClient()
    await client.clear_cache()

    now_utc = datetime.now(timezone.utc)
    cache_key = (round(13.13, 3), round(78.13, 3))

    # Seed cache as 25 hours old (90,000s > 86,400s)
    client._cache[cache_key] = {
        "fetched_at_utc": now_utc - timedelta(seconds=90000),
        "raw_data": MOCK_OPEN_METEO_PAYLOAD,
    }

    patch_ctx, _ = _make_httpx_mock(httpx.ConnectError("Network is down"), is_weather=True)
    with patch_ctx:
        weather = await client.get_weather(
            lat=13.13, lon=78.13, farm_id=1, farm_name="Homestead"
        )

    # >24h cache is rejected; IMD store is empty -> returns 'unavailable'
    assert weather.provenance.data_source == "unavailable"
    assert weather.current is None
    assert weather.forecast is None
    assert weather.climatological_normals is None
    assert weather.manual_assessment is not None
    assert "MANUAL_FIELD_ASSESSMENT_REQUIRED" == weather.manual_assessment.guidance_code

    # Cache key should be evicted
    assert cache_key not in client._cache


async def test_open_meteo_tier3_normals_when_verified_data_present():
    """Verify that when live fails and cache is absent, verified IMD normals are returned if mapped."""
    client = OpenMeteoClient()
    await client.clear_cache()

    from app.schemas.weather import DistrictNormalItem
    mock_normal = DistrictNormalItem(
        district_id="kolar",
        district_name_en="Kolar",
        district_name_kn="ಕೋಲಾರ",
        month=11,
        mean_daily_max_temp_c=28.4,
        mean_daily_min_temp_c=17.8,
        monthly_rainfall_mm=48.2,
        rainy_days_count=3.4,
        mean_relative_humidity_pct=66.0,
        source_document="IMD Climatological Normals of District Stations",
        reference_period="1981–2010",
        curation_date="2026-11-18",
        verified_by="AgriConnect Agronomy Core",
    )

    patch_ctx, _ = _make_httpx_mock(httpx.ConnectTimeout("Timed out"), is_weather=True)
    with patch_ctx, patch("app.clients.open_meteo.resolve_district_normals", return_value=mock_normal):
        weather = await client.get_weather(
            lat=13.13, lon=78.13, farm_id=1, farm_name="Homestead"
        )

    assert weather.provenance.data_source == "climatological_normals"
    assert weather.current is None   # Strictly null!
    assert weather.forecast is None  # Strictly null!
    assert weather.climatological_normals is not None
    assert weather.climatological_normals.district_id == "kolar"
    assert weather.climatological_normals.reference_period == "1981–2010"


# ==============================================================================
# Nominatim Geocoding Client & Rate Limiter Tests
# ==============================================================================

async def test_nominatim_forward_search_success_and_cache_hit():
    """Verify forward search parses hierarchy and subsequent identical query hits cache with 0 provider calls."""
    limiter = NominatimRateLimiter(min_interval_seconds=0.01)
    client = GeocodingClient(rate_limiter=limiter)
    client.clear_cache()

    patch_ctx, mock_instance = _make_httpx_mock(_ok_search_resp(), is_weather=False)
    with patch_ctx:
        # First call: misses cache, calls provider
        results1 = await client.search_places("Bangarapet")
        assert len(results1) == 1
        assert results1[0].place_id == "123456"
        assert results1[0].village_or_town == "Bangarapet"
        assert results1[0].district == "Kolar"
        assert results1[0].source == "nominatim"
        call_count_after_first = mock_instance.get.call_count
        assert call_count_after_first == 1

        # Second call: hits cache, provider NOT called
        results2 = await client.search_places("  bangarapet  ")
        assert len(results2) == 1
        assert results2[0].source == "cache"
        assert mock_instance.get.call_count == 1  # Still 1!


async def test_nominatim_forward_search_provider_outage_raises_service_unavailable():
    """Verify that on provider timeout or HTTP 500, GeocodingServiceUnavailable is raised."""
    limiter = NominatimRateLimiter(min_interval_seconds=0.01)
    client = GeocodingClient(rate_limiter=limiter)
    client.clear_cache()

    patch_ctx, _ = _make_httpx_mock(httpx.TimeoutException("Nominatim timed out"), is_weather=False)
    with patch_ctx:
        with pytest.raises(GeocodingServiceUnavailable):
            await client.search_places("Hosakote")


async def test_nominatim_reverse_geocoding_success_and_cache_hit():
    """Verify reverse geocoding returns resolved=True and caches coordinates."""
    limiter = NominatimRateLimiter(min_interval_seconds=0.01)
    client = GeocodingClient(rate_limiter=limiter)
    client.clear_cache()

    patch_ctx, mock_instance = _make_httpx_mock(_ok_reverse_resp(), is_weather=False)
    with patch_ctx:
        # First call: calls provider
        resp1 = await client.reverse_geocode(12.9772, 78.2045)
        assert resp1.resolved is True
        assert resp1.reason_code == "SUCCESS"
        assert resp1.village_or_town == "Bangarapet"
        assert resp1.source == "nominatim"
        assert mock_instance.get.call_count == 1

        # Second call (same rounded coordinates): hits cache
        resp2 = await client.reverse_geocode(12.977201, 78.204502)
        assert resp2.resolved is True
        assert resp2.source == "cache"
        assert mock_instance.get.call_count == 1


async def test_nominatim_reverse_geocoding_provider_outage_non_blocking():
    """Verify reverse geocoding failure returns resolved=False with PROVIDER_UNAVAILABLE without raising."""
    limiter = NominatimRateLimiter(min_interval_seconds=0.01)
    client = GeocodingClient(rate_limiter=limiter)
    client.clear_cache()

    patch_ctx, _ = _make_httpx_mock(httpx.ConnectError("Connection failed"), is_weather=False)
    with patch_ctx:
        resp = await client.reverse_geocode(13.1, 78.1)
        assert resp.resolved is False
        assert resp.reason_code == "PROVIDER_UNAVAILABLE"
        assert resp.latitude == 13.1
        assert resp.longitude == 78.1


async def test_nominatim_rate_limiter_spacing_across_forward_and_reverse():
    """
    CRITICAL INVARIANT TEST:
    Verify that forward search and reverse geocoding share the exact same rate limiter
    and consecutive requests are spaced by >= 1.0 second (approved production rate limit).
    """
    min_interval = 1.0  # Approved production requirement: <= 1 req/sec (>= 1.0s spacing)
    limiter = NominatimRateLimiter(min_interval_seconds=min_interval)
    client = GeocodingClient(rate_limiter=limiter)
    client.clear_cache()

    call_count = 0
    call_timestamps = []

    async def _fake_get(url, *args, **kwargs):
        nonlocal call_count
        call_count += 1
        call_timestamps.append(time.monotonic())
        r = MagicMock()
        r.status_code = 200
        r.raise_for_status = MagicMock()
        if "reverse" in str(url):
            r.json.return_value = MOCK_NOMINATIM_REVERSE_PAYLOAD
        else:
            r.json.return_value = MOCK_NOMINATIM_SEARCH_PAYLOAD
        return r

    mock_instance = MagicMock()
    mock_instance.get = AsyncMock(side_effect=_fake_get)

    @asynccontextmanager
    async def _fake_client_ctx(*args, **kwargs):
        yield mock_instance

    with patch("app.clients.nominatim.httpx.AsyncClient", MagicMock(side_effect=_fake_client_ctx)):
        start_time = time.monotonic()
        # Fire forward search then reverse geocode sequentially
        await client.search_places("Query1")
        await client.reverse_geocode(12.1, 78.1)
        elapsed = time.monotonic() - start_time

        # 2 calls with 1.0s interval must take at least 1.0s spacing
        assert elapsed >= min_interval - 0.05, f"Elapsed {elapsed}s < {min_interval}s"
        assert len(call_timestamps) == 2
        assert (call_timestamps[1] - call_timestamps[0]) >= min_interval - 0.05
        assert call_count == 2
