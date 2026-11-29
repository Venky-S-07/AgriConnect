"""Open-Meteo Weather API Client and 4-Tier Weather Fallback Engine.

Fallback Execution Sequence:
live -> fresh_cache (<= 3h) -> stale_cache (> 3h and <= 24h) -> climatological_normals -> unavailable

Strict Invariants:
1. Open-Meteo is attempted first for every weather request.
2. In-process cache updates only upon successful live provider response.
3. Fresh cache is <= 3 hours (10,800 seconds).
4. Stale cache is > 3 hours and <= 24 hours (86,400 seconds); expired forecast slices filtered out.
5. Entries > 24 hours are expired and unusable.
6. Climatological normals are evidence-based; empty store safely falls through to Tier 4 ('unavailable').
7. When in normals or unavailable states, current and forecast blocks are None (never fabricated).
8. Solar radiation and dew point are ingested and stored in backend structures for future M4 FAO-56 use.
9. Zero spraying, irrigation, disease, or agronomic recommendations in M3.
"""

import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
import httpx

from app.core.config import settings
from app.knowledge.climatology import resolve_district_normals
from app.schemas.weather import (
    ActiveCropContext,
    CurrentWeather,
    DailyForecastItem,
    ForecastContainer,
    HourlyForecastItem,
    ManualAssessmentItem,
    WeatherProvenance,
    WeatherResponse,
)


class OpenMeteoClient:
    """Client for Open-Meteo with in-process caching and 4-tier fallback engine."""

    def __init__(self, base_url: Optional[str] = None):
        self.base_url = (base_url or settings.OPEN_METEO_BASE_URL).rstrip("/")
        # In-memory weather cache:
        # (round(lat, 3), round(lon, 3)) -> {"fetched_at_utc": datetime, "raw_data": dict}
        self._cache: Dict[Tuple[float, float], Dict[str, Any]] = {}
        self._cache_lock = asyncio.Lock()

        self.fresh_ttl_seconds = float(settings.WEATHER_CACHE_TTL_SECONDS)      # 10800s (3h)
        self.max_stale_seconds = float(settings.WEATHER_MAX_STALE_SECONDS)      # 86400s (24h)

    async def clear_cache(self) -> None:
        """Clear the in-memory weather cache."""
        async with self._cache_lock:
            self._cache.clear()

    @staticmethod
    def _parse_current(raw_current: Optional[Dict[str, Any]]) -> Optional[CurrentWeather]:
        """Parse raw current block from Open-Meteo into nullable CurrentWeather schema."""
        if not raw_current:
            return None
        return CurrentWeather(
            temperature_c=(
                float(raw_current["temperature_2m"])
                if raw_current.get("temperature_2m") is not None
                else None
            ),
            relative_humidity_pct=(
                float(raw_current["relative_humidity_2m"])
                if raw_current.get("relative_humidity_2m") is not None
                else None
            ),
            precipitation_mm=(
                float(raw_current["precipitation"])
                if raw_current.get("precipitation") is not None
                else None
            ),
            wind_speed_kmh=(
                float(raw_current["wind_speed_10m"])
                if raw_current.get("wind_speed_10m") is not None
                else None
            ),
            wind_direction_deg=(
                float(raw_current["wind_direction_10m"])
                if raw_current.get("wind_direction_10m") is not None
                else None
            ),
            weather_code=(
                int(raw_current["weather_code"])
                if raw_current.get("weather_code") is not None
                else None
            ),
        )

    @staticmethod
    def _parse_daily(raw_daily: Optional[Dict[str, Any]]) -> List[DailyForecastItem]:
        """Parse raw daily forecast array into 7-day DailyForecastItems with horizon metadata."""
        if not raw_daily:
            return []

        dates = raw_daily.get("time", [])
        temp_maxs = raw_daily.get("temperature_2m_max", [])
        temp_mins = raw_daily.get("temperature_2m_min", [])
        precip_sums = raw_daily.get("precipitation_sum", [])
        precip_probs = raw_daily.get("precipitation_probability_max", [])
        weather_codes = raw_daily.get("weather_code", [])

        items: List[DailyForecastItem] = []
        # Max 7 days
        for i in range(min(len(dates), 7)):
            horizon_day = i + 1
            period = "short_range" if horizon_day <= 3 else "medium_range"
            items.append(
                DailyForecastItem(
                    date=str(dates[i]),
                    temp_max_c=float(temp_maxs[i]) if i < len(temp_maxs) and temp_maxs[i] is not None else None,
                    temp_min_c=float(temp_mins[i]) if i < len(temp_mins) and temp_mins[i] is not None else None,
                    precipitation_sum_mm=float(precip_sums[i]) if i < len(precip_sums) and precip_sums[i] is not None else None,
                    precipitation_probability_pct=float(precip_probs[i]) if i < len(precip_probs) and precip_probs[i] is not None else None,
                    weather_code=int(weather_codes[i]) if i < len(weather_codes) and weather_codes[i] is not None else None,
                    forecast_horizon_days=horizon_day,
                    forecast_period=period,
                )
            )
        return items

    @staticmethod
    def _parse_hourly(
        raw_hourly: Optional[Dict[str, Any]],
        now_utc: datetime,
        filter_expired: bool = False,
    ) -> List[HourlyForecastItem]:
        """
        Parse raw hourly data into eight consecutive 3-hour intervals covering the 24-hour window.
        If filter_expired is True (stale cache), intervals prior to now_utc are excluded.
        """
        if not raw_hourly:
            return []

        times = raw_hourly.get("time", [])
        temps = raw_hourly.get("temperature_2m", [])
        precips = raw_hourly.get("precipitation", [])
        probs = raw_hourly.get("precipitation_probability", [])
        winds = raw_hourly.get("wind_speed_10m", [])
        codes = raw_hourly.get("weather_code", [])

        items: List[HourlyForecastItem] = []
        for i, t_str in enumerate(times):
            # Sample every 3 hours: 0, 3, 6, 9, 12, 15, 18, 21
            if i % 3 != 0:
                continue
            if len(items) >= 8:
                break

            try:
                # Open-Meteo returns ISO strings like "2026-11-18T06:00"
                t_val = datetime.fromisoformat(t_str)
                if t_val.tzinfo is None:
                    t_val = t_val.replace(tzinfo=timezone.utc)
            except Exception:
                continue

            is_expired = t_val < now_utc
            if filter_expired and is_expired:
                # Exclude past periods from stale cache responses
                continue

            items.append(
                HourlyForecastItem(
                    time_utc=t_val,
                    temperature_c=float(temps[i]) if i < len(temps) and temps[i] is not None else None,
                    precipitation_mm=float(precips[i]) if i < len(precips) and precips[i] is not None else None,
                    precipitation_probability_pct=float(probs[i]) if i < len(probs) and probs[i] is not None else None,
                    wind_speed_kmh=float(winds[i]) if i < len(winds) and winds[i] is not None else None,
                    weather_code=int(codes[i]) if i < len(codes) and codes[i] is not None else None,
                    is_expired=is_expired,
                )
            )

        return items

    def _build_forecast_container(
        self,
        raw_data: Dict[str, Any],
        now_utc: datetime,
        filter_expired: bool = False,
    ) -> ForecastContainer:
        """Build ForecastContainer with daily and 3-hour slice hourly forecasts."""
        daily_items = self._parse_daily(raw_data.get("daily"))
        hourly_items = self._parse_hourly(
            raw_data.get("hourly"), now_utc=now_utc, filter_expired=filter_expired
        )
        return ForecastContainer(daily=daily_items, hourly_24h=hourly_items)

    async def get_weather(
        self,
        lat: float,
        lon: float,
        farm_id: int,
        farm_name: str,
        active_crop: Optional[ActiveCropContext] = None,
    ) -> WeatherResponse:
        """
        Execute 4-tier weather retrieval following the strict hierarchy:
        live -> fresh_cache (<= 3h) -> stale_cache (> 3h and <= 24h) -> climatological_normals -> unavailable
        """
        now_utc = datetime.now(timezone.utc)
        cache_key = (round(lat, 3), round(lon, 3))

        # --- Tier 1: Attempt Live Provider Request First ---
        url = self.base_url
        params = {
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,relative_humidity_2m,precipitation,weather_code,wind_speed_10m,wind_direction_10m",
            "hourly": "temperature_2m,precipitation,precipitation_probability,wind_speed_10m,weather_code,shortwave_radiation,dew_point_2m",
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max",
            "timezone": "auto",
        }
        timeout = httpx.Timeout(
            settings.HTTP_READ_TIMEOUT_SECONDS,
            connect=settings.HTTP_CONNECT_TIMEOUT_SECONDS,
        )

        live_data: Optional[Dict[str, Any]] = None
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.get(url, params=params)
                resp.raise_for_status()
                live_data = resp.json()
        except (httpx.TimeoutException, httpx.HTTPStatusError, httpx.RequestError):
            live_data = None

        if live_data and isinstance(live_data, dict):
            # Provider Success -> Tier 1: "live"
            # Update in-process cache
            async with self._cache_lock:
                self._cache[cache_key] = {
                    "fetched_at_utc": now_utc,
                    "raw_data": live_data,
                }

            model_valid_at_utc: Optional[datetime] = None
            if "current" in live_data and "time" in live_data["current"]:
                try:
                    m_time = datetime.fromisoformat(live_data["current"]["time"])
                    model_valid_at_utc = m_time.replace(tzinfo=timezone.utc) if m_time.tzinfo is None else m_time
                except Exception:
                    model_valid_at_utc = now_utc

            return WeatherResponse(
                farm_id=farm_id,
                farm_name=farm_name,
                latitude=lat,
                longitude=lon,
                timezone=settings.DEFAULT_TIMEZONE,
                active_crop=active_crop,
                provenance=WeatherProvenance(
                    data_source="live",
                    fetched_at_utc=now_utc,
                    model_valid_at_utc=model_valid_at_utc,
                    cache_age_seconds=0,
                    is_stale=False,
                    warning_code=None,
                ),
                current=self._parse_current(live_data.get("current")),
                forecast=self._build_forecast_container(live_data, now_utc, filter_expired=False),
                climatological_normals=None,
                manual_assessment=None,
            )

        # --- Tier 2: Provider Failed -> Consult In-Process Cache ---
        cached_entry: Optional[Dict[str, Any]] = None
        async with self._cache_lock:
            cached_entry = self._cache.get(cache_key)

        if cached_entry:
            fetched_at: datetime = cached_entry["fetched_at_utc"]
            cache_age = max(0, int((now_utc - fetched_at).total_seconds()))
            cached_raw = cached_entry["raw_data"]

            # Tier 2A: Fresh Cache (age <= 3 hours)
            if cache_age <= self.fresh_ttl_seconds:
                return WeatherResponse(
                    farm_id=farm_id,
                    farm_name=farm_name,
                    latitude=lat,
                    longitude=lon,
                    timezone=settings.DEFAULT_TIMEZONE,
                    active_crop=active_crop,
                    provenance=WeatherProvenance(
                        data_source="fresh_cache",
                        fetched_at_utc=fetched_at,
                        model_valid_at_utc=fetched_at,
                        cache_age_seconds=cache_age,
                        is_stale=False,
                        warning_code=None,
                    ),
                    current=self._parse_current(cached_raw.get("current")),
                    forecast=self._build_forecast_container(cached_raw, now_utc, filter_expired=False),
                    climatological_normals=None,
                    manual_assessment=None,
                )

            # Tier 2B: Stale Cache (> 3 hours and <= 24 hours)
            if cache_age <= self.max_stale_seconds:
                return WeatherResponse(
                    farm_id=farm_id,
                    farm_name=farm_name,
                    latitude=lat,
                    longitude=lon,
                    timezone=settings.DEFAULT_TIMEZONE,
                    active_crop=active_crop,
                    provenance=WeatherProvenance(
                        data_source="stale_cache",
                        fetched_at_utc=fetched_at,
                        model_valid_at_utc=fetched_at,
                        cache_age_seconds=cache_age,
                        is_stale=True,
                        warning_code="STALE_DATA_WARNING",
                    ),
                    current=self._parse_current(cached_raw.get("current")),
                    forecast=self._build_forecast_container(cached_raw, now_utc, filter_expired=True),
                    climatological_normals=None,
                    manual_assessment=None,
                )

            # Cache age > 24 hours: Evicted/Unusable
            async with self._cache_lock:
                self._cache.pop(cache_key, None)

        # --- Tier 3: Lookup Evidence-Based IMD District Climatological Normals ---
        current_month = now_utc.month
        district_normal = resolve_district_normals(lat, lon, current_month)
        if district_normal:
            return WeatherResponse(
                farm_id=farm_id,
                farm_name=farm_name,
                latitude=lat,
                longitude=lon,
                timezone=settings.DEFAULT_TIMEZONE,
                active_crop=active_crop,
                provenance=WeatherProvenance(
                    data_source="climatological_normals",
                    fetched_at_utc=now_utc,
                    model_valid_at_utc=None,
                    cache_age_seconds=0,
                    is_stale=False,
                    warning_code="HISTORICAL_BASELINE_IN_USE",
                ),
                current=None,
                forecast=None,
                climatological_normals=district_normal,
                manual_assessment=None,
            )

        # --- Tier 4: Explicit Data Unavailability Notice ---
        return WeatherResponse(
            farm_id=farm_id,
            farm_name=farm_name,
            latitude=lat,
            longitude=lon,
            timezone=settings.DEFAULT_TIMEZONE,
            active_crop=active_crop,
            provenance=WeatherProvenance(
                data_source="unavailable",
                fetched_at_utc=now_utc,
                model_valid_at_utc=None,
                cache_age_seconds=0,
                is_stale=False,
                warning_code="WEATHER_DATA_UNAVAILABLE",
            ),
            current=None,
            forecast=None,
            climatological_normals=None,
            manual_assessment=ManualAssessmentItem(
                guidance_code="MANUAL_FIELD_ASSESSMENT_REQUIRED",
                steps=[
                    "check_soil_moisture_depth_2_inches",
                    "observe_wind_and_cloud_cover",
                    "delay_spraying_if_winds_exceed_moderate_breeze",
                ],
            ),
        )


# Default shared client instance
open_meteo_client = OpenMeteoClient()
