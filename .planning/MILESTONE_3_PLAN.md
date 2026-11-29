# AgriConnect — Milestone 3 Implementation Plan: External Weather & Geocoding Connectors

> **Milestone:** Milestone 3 — External Weather & Geocoding Connectors  
> **Document Version:** v1.1 (Post-Review Revision)  
> **Requirements Baseline:** [`.planning/MILESTONE_3_REQUIREMENTS.md`](file:///c:/Users/Venkatesh%20A%20S/Desktop/AgriHUB/.planning/MILESTONE_3_REQUIREMENTS.md) (v1.1)  
> **Master Reference:** `AgriConnect_GSD_Plan.md` (v1.3.1 §12 Task 0.3)  
> **Status:** **PLANNING ONLY — AWAITING USER APPROVAL**  
> **Prerequisites:** Milestone 1 (Verified), Milestone 2 (Audited & Archived)

---

## 1. Goal & Architecture Overview

Milestone 3 equips AgriConnect with external data connectors for weather and location, enabling smallholder farmers to access live, localized meteorological intelligence and easily configure farm coordinates through village/taluk place search.

### Core Architecture Principles:
1. **Weather Fallback Hierarchy:**
   Strict sequential order:
   $$\mathbf{live} \longrightarrow \mathbf{fresh\_cache} \longrightarrow \mathbf{stale\_cache} \longrightarrow \mathbf{climatological\_normals} \longrightarrow \mathbf{unavailable}$$
   - **Provider First:** Open-Meteo is attempted first on every weather request.
   - **Cache Freshness:** On provider failure, in-process cache $\le 3\text{ hours}$ old is served as `fresh_cache`. Cache $> 3\text{ hours}$ and $\le 24\text{ hours}$ old is served as `stale_cache` with a prominent warning banner and expired forecast intervals excluded. Entries older than 24 hours are unusable.
   - **Evidence-Based Historical Normals:** If no cache $\le 24\text{ hours}$ exists, offline verified IMD district climatological normals are served.
   - **Graceful Unavailability:** If unmapped or missing, structured manual field observation steps are returned.
   - **Truth in Agronomy:** Never present stale data, forecast probabilities, or historical normals as live current observations or upcoming forecasts.
2. **Geocoding as an Assistive Convenience:**
   - OpenStreetMap Nominatim forward search provides village/taluk coordinate auto-fill.
   - Reverse geocoding provides on-demand location confirmation.
   - Shared in-process global rate limiter strictly enforces $\le 1$ outbound request per second to Nominatim.
   - Geocoding failure must **never** block farm parcel creation, editing, or saving. Manual coordinate entry and GPS auto-fill remain primary fallbacks.
3. **Tenant Isolation, Security & Privacy Realism:**
   - All M3 endpoints require JWT Bearer authentication and active data-processing consent (`require_active_consent`), returning HTTP 403 when consent is inactive.
   - Farm parcel ownership is enforced; cross-farmer access returns HTTP 404.
   - Zero farmer PII is transmitted to external providers (numeric coordinates or sanitized place query strings only).
4. **Bilingual Localization & Fixed Timezone:**
   - Full English (`en`) and Kannada (`kn`) localization for canonical WMO weather codes, provenance badges, error states, and manual guidance.
   - Localized presentation uses Indian Standard Time (`Asia/Kolkata` / IST, UTC+05:30) with UTC ISO 8601 timestamps in all API contracts.
5. **Zero M4 Scope Leakage:**
   - No irrigation calculations, no disease detection models, no spraying advisories, no market intelligence. Solar radiation and dew point are ingested and stored for M4 without displaying raw radiation metrics on the primary farmer card.

---

## 2. Dependencies & Infrastructure Impact

### 2.1 Python Dependencies
- **No new external libraries required.**
- Existing installed environment provides:
  - `fastapi` (0.162.0) & `pydantic` (2.14.1) for API routes and validation.
  - `httpx` (0.28.1) for asynchronous HTTP client calls to Open-Meteo and Nominatim.
  - `pytest` (9.1.1) and standard library `unittest.mock` for comprehensive mocked connector tests.
  - `asyncio` for in-process semaphores and rate-limiting locks.
- **Explicit Constraint:** Do NOT introduce Redis, Celery, PostgreSQL, microservices, or complex geospatial GIS extensions.

### 2.2 Database & Migration Impact
- **Zero schema changes to SQLite.**
- The existing Milestone 2 `farms` table already stores `latitude` (Float) and `longitude` (Float).
- All weather data, forward geocoding results, and reverse geocoding results are cached in-process in memory.
- Existing M1/M2 database models and cascades remain 100% untouched.

### 2.3 External Data Dependencies & Curation Gating
- **IMD District Climatological Normals Source Citation & Gating:**
  - Official published source: *IMD Climatological Normals of District Stations in India (1981–2010)*, Climate Diagnostics and Services Directorate, India Meteorological Department, Pune (Ministry of Earth Sciences, Govt. of India).
  - **Gated Implementation Prerequisite:** The repository does not currently contain official IMD district tables. Therefore, Task 1.3 is explicitly gated: if authoritative verified IMD tables are not supplied at implementation time, `district_normals.json` MUST be initialized as an empty registry (`[]`), and the climatology loader will return `None`, cleanly defaulting to Tier 4 (`unavailable`).
  - Zero fabrication, interpolation, or silent state-average substitution is permitted under any circumstances.
  - Any district lacking verified published IMD tables will return `data_source = "unavailable"` (Tier 4).

---

## 3. Phase-by-Phase Implementation Plan

```
Phase 1: Configuration, Schemas & Knowledge Base
Phase 2: Client Connectors, In-Process Caching & Fallback Engine
Phase 3: Backend API Routers & Tenant Isolation Integration
Phase 4: Frontend Weather & Geocoding User Interface
Phase 5: Verification, Test Automation & E2E Walkthrough
```

---

### Phase 1: Configuration, Schemas & Knowledge Base

#### Task 1.1: Upstream Configuration & Settings
- **Files Affected:** `backend/app/core/config.py`
- **Implementation Responsibility:** Add external provider configuration parameters to `Settings`.
- **Details:**
  - `OPEN_METEO_BASE_URL: str = "https://api.open-meteo.com/v1/forecast"`
  - `NOMINATIM_BASE_URL: str = "https://nominatim.openstreetmap.org"`
  - `NOMINATIM_USER_AGENT: str = "AgriConnect/1.3.1 (https://github.com/Venky-S-07/AgriConnect; contact: dev@agriconnect.local)"`
  - `HTTP_CONNECT_TIMEOUT_SECONDS: float = 5.0`
  - `HTTP_READ_TIMEOUT_SECONDS: float = 10.0`
  - `WEATHER_CACHE_TTL_SECONDS: int = 10800` (3 hours)
  - `WEATHER_MAX_STALE_SECONDS: int = 86400` (24 hours)
  - `GEO_CACHE_TTL_SECONDS: int = 86400` (24 hours)
  - `NOMINATIM_MIN_INTERVAL_SECONDS: float = 1.0` (1 request per second rate limit)
- **Dependencies:** None.
- **Acceptance Criteria:** Settings load cleanly from environment with sensible, secure defaults.
- **M1/M2 Compatibility:** Preserves all existing database and JWT configuration.

#### Task 1.2: Pydantic v2 Schemas for Weather and Geocoding
- **Files Affected:**
  - `backend/app/schemas/weather.py` (New)
  - `backend/app/schemas/geo.py` (New)
  - `backend/app/schemas/__init__.py` (Re-export new schemas)
- **Implementation Responsibility:** Define strict Pydantic v2 schemas matching `.planning/MILESTONE_3_REQUIREMENTS.md` v1.1 §4.
- **Details:**
  - **Weather Schemas:**
    - `CurrentWeather`: `temperature_c: Optional[float] = None`, `relative_humidity_pct: Optional[float] = None`, `precipitation_mm: Optional[float] = None`, `wind_speed_kmh: Optional[float] = None`, `wind_direction_deg: Optional[float] = None`, `weather_code: Optional[int] = None`. (Strictly no precipitation probability in current).
    - `DailyForecastItem`: `date: str`, `temp_max_c: Optional[float]`, `temp_min_c: Optional[float]`, `precipitation_sum_mm: Optional[float]`, `precipitation_probability_pct: Optional[float]`, `weather_code: Optional[int]`, `forecast_horizon_days: int`, `forecast_period: Literal["short_range", "medium_range"]`.
    - `HourlyForecastItem`: `time_utc: datetime`, `temperature_c: Optional[float]`, `precipitation_mm: Optional[float]`, `precipitation_probability_pct: Optional[float]`, `wind_speed_kmh: Optional[float]`, `weather_code: Optional[int]`, `is_expired: bool = False`.
    - `DistrictNormalItem`: `district_id: str`, `district_name_en: str`, `district_name_kn: str`, `month: int`, `mean_daily_max_temp_c: float`, `mean_daily_min_temp_c: float`, `monthly_rainfall_mm: float`, `rainy_days_count: float`, `mean_relative_humidity_pct: float`, `source_document: str`, `reference_period: str`, `curation_date: str`, `verified_by: str`.
    - `ManualAssessmentItem`: `guidance_code: str`, `steps: List[str]`.
    - `WeatherProvenance`: `data_source: Literal["live", "fresh_cache", "stale_cache", "climatological_normals", "unavailable"]`, `fetched_at_utc: datetime`, `model_valid_at_utc: Optional[datetime]`, `cache_age_seconds: int`, `is_stale: bool`, `warning_code: Optional[str]`.
    - `WeatherResponse`: Unified contract combining parcel context, active crop context, provenance, current, forecast (daily + exactly 8 3-hour slices), `climatological_normals`, and `manual_assessment`.
  - **Geocoding Schemas:**
    - `GeoSearchResultItem`: `place_id: str`, `display_name: str`, `village_or_town: Optional[str]`, `taluk: Optional[str]`, `district: Optional[str]`, `state: str`, `country: str`, `latitude: float`, `longitude: float`, `source: Literal["nominatim", "cache"]`.
    - `GeoSearchResponse`: `query: str`, `count: int`, `results: List[GeoSearchResultItem]`.
    - `GeoReverseResponse`: `resolved: bool`, `reason_code: Literal["SUCCESS", "PLACE_NOT_FOUND", "PROVIDER_UNAVAILABLE"]`, `latitude: float`, `longitude: float`, `display_name: Optional[str]`, `village_or_town: Optional[str]`, `taluk: Optional[str]`, `district: Optional[str]`, `state: Optional[str]`, `country: Optional[str]`, `source: Literal["nominatim", "cache", "unresolved"]`.
- **Dependencies:** Task 1.1.
- **Acceptance Criteria:** Schemas serialize and validate cleanly with Pydantic V2 (`model_config = ConfigDict(from_attributes=True)`).

#### Task 1.3: Evidence-Based IMD District Climatological Normals & Mapping Engine (GATED TASK)
- **Files Affected:**
  - `backend/app/knowledge/district_normals.json` (New)
  - `backend/app/knowledge/climatology.py` (New)
- **Implementation Responsibility:** Curate verified monthly normals from official IMD tables and implement spatial mapping with strict offline fallback gating.
- **Gated Prerequisite & Safe Unavailability Behavior:**
  - **Explicit Gating Condition:** Task 1.3 depends strictly on verified, authentic IMD source tables from published official documents (*IMD Climatological Normals of District Stations in India*, 1981–2010 / IMD Pune).
  - **Zero Fabrication Invariant:** If official verified IMD source documents or tables are not available in the repository at implementation time, `district_normals.json` MUST be initialized with an empty dataset (`[]`).
  - **Safe Fallback Behavior:** When `district_normals.json` is empty or a farm coordinate cannot be mapped to a verified district, `resolve_district_normals` returns `None`, causing the fallback engine to proceed cleanly and deterministically to Tier 4 (`unavailable` / manual assessment).
  - Under no circumstances will fabricated, interpolated, state-average, or mock climate values be introduced.
- **Details:**
  - Where authoritative IMD tables are verified, store full provenance metadata for each district: `district_id`, `district_name_en`, `district_name_kn`, `source_document: "IMD Climatological Normals of District Stations"`, `reference_period: "1981–2010"`, `curation_date: "2026-11-18"`, `verified_by: "AgriConnect Agronomy Core"`.
  - Implement `resolve_district_normals(lat: float, lon: float, month: int) -> Optional[DistrictNormalItem]`:
    - Checks bounding polygon or centroid distance using Haversine formula ($\le 60\text{ km}$).
    - Returns the district's monthly profile if verified.
    - If unmapped, out-of-boundary, or district data is missing, returns `None` (triggering Tier 4 `unavailable`).
- **Dependencies:** Task 1.2; Gated by availability of verified IMD source data.
- **Acceptance Criteria:** Verified district coordinates resolve to correct IMD profile; unmapped coordinates or missing district tables return `None` (Tier 4 `unavailable`); zero fabricated or interpolated numbers exist in `district_normals.json`.

---

### Phase 2: Client Connectors, In-Process Caching & Fallback Engine

#### Task 2.1: Shared Global Rate Limiter & Geocoding Client
- **Files Affected:** `backend/app/clients/nominatim.py` (New)
- **Implementation Responsibility:** Implement `GeocodingClient` with shared in-process rate-limiting and dual caching.
- **Details:**
  - **Single-Worker Operation Assumption:** The in-process rate limiter and dual caches are process-local (`asyncio` lock and in-memory dicts); Milestone 3 runs strictly on a single backend worker.
  - **Global Rate Limiter:** An `asyncio.Lock` / monotonic timestampTracker ensuring outbound calls to Nominatim are spaced by $\ge 1.0\text{ second}$ across both forward and reverse lookups.
  - **In-Memory Caching:**
    - Forward search cache: dictionary keyed by sanitized lowercase query, 24-hour TTL.
    - Reverse geocoding cache: dictionary keyed by `(round(lat, 4), round(lon, 4))`, 24-hour TTL.
    - Always check cache *before* calling external provider or acquiring rate limiter.
  - **Forward Search (`search_places(query: str)`):**
    - Scoped to India (`countrycodes=in`) with preferred Karnataka viewbox (`viewbox=74.0,11.5,78.5,18.5&bounded=0`).
    - Explicit User-Agent header from `settings.NOMINATIM_USER_AGENT`.
    - Parses up to 5 results with administrative hierarchy.
    - Empty results return empty list (HTTP 200). Provider errors or timeouts return HTTP 503 (`GEOCODING_SERVICE_UNAVAILABLE`).
  - **Reverse Geocoding (`reverse_geocode(lat: float, lon: float)`):**
    - Calls `/reverse?lat={lat}&lon={lon}&format=jsonv2`.
    - Always preserves original input coordinates.
    - On miss or failure, returns `resolved=False` with `reason_code="PLACE_NOT_FOUND"` or `"PROVIDER_UNAVAILABLE"`.
  - **Zero PII transmission:** Transmits only sanitized place queries or coordinates.
  - **Zero automated retry loops:** Failures return immediately to avoid retry storms.
- **Dependencies:** Task 1.1, Task 1.2.
- **Acceptance Criteria:** Nominatim requests are spaced by $\ge 1.0\text{s}$; repeated identical queries hit cache with zero network calls; failures return structured schemas without raising unhandled exceptions.

#### Task 2.2: Open-Meteo Client & 4-Tier Fallback Engine
- **Files Affected:** `backend/app/clients/open_meteo.py` (New)
- **Implementation Responsibility:** Implement `OpenMeteoClient` and the complete 4-tier weather fallback engine.
- **Details:**
  - **In-Memory Weather Cache:**
    - Keyed by `(round(lat, 3), round(lon, 3))` ($\approx 110\text{ meters}$).
    - Stores raw response payload, `fetched_at_utc`, and timestamps.
    - Thread-safe via asyncio lock.
  - **Fallback Execution Sequence:**
    1. **Live Provider Attempt:** Call Open-Meteo API for current, hourly, and daily metrics:
       `current=temperature_2m,relative_humidity_2m,precipitation,weather_code,wind_speed_10m,wind_direction_10m`
       `hourly=temperature_2m,precipitation,precipitation_probability,wind_speed_10m,weather_code,solar_radiation,dew_point_2m`
       `daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max`
       `timezone=auto`
       - On Success: return `data_source = "live"` and update cache with `fetched_at_utc = now`.
    2. **Provider Failure (Timeout / 5xx / 429 / Network):**
       - Check cache:
         - If cache age $\le 3\text{ hours}$ ($10,800\text{s}$): return `data_source = "fresh_cache"`.
         - If cache age $> 3\text{ hours}$ and $\le 24\text{ hours}$ ($86,400\text{s}$): return `data_source = "stale_cache"` with `is_stale: true`, `warning_code: "STALE_DATA_WARNING"`, and filter out expired 3-hour intervals.
         - If cache age $> 24\text{ hours}$ or cache miss: proceed to Tier 3.
    3. **Tier 3 (Climatological Normals):**
       - Call `resolve_district_normals(lat, lon, current_month)` from `backend/app/knowledge/climatology.py`.
       - If verified profile found: return `data_source = "climatological_normals"` with `current = null` and `forecast = null`.
       - If unmapped: proceed to Tier 4.
    4. **Tier 4 (Manual Assessment Notice):**
       - Return `data_source = "unavailable"` with `manual_assessment` steps (`"check_soil_moisture_depth_2_inches"`, `"observe_wind_and_cloud_cover"`).
  - **Forecast Horizon Metadata:**
    - Days 1–3: `forecast_period = "short_range"`
    - Days 4–7: `forecast_period = "medium_range"`
  - **Hourly Slicing:** Extracts exactly eight consecutive 3-hour intervals covering the 24-hour window from the current hour ($t, t+3, \dots, t+21$).
  - **Backend M4 Data Capture:** Stores solar radiation ($MJ/m^2$ or $W/m^2$) and dew point in internal client models for future M4 consumption.
- **Dependencies:** Task 1.1, Task 1.2, Task 1.3.
- **Acceptance Criteria:** Fallback sequence executes in exact order; expired intervals excluded from stale cache; normals returned only when cache $\le 24\text{h}$ is absent; zero fabricated values.

---

### Phase 3: Backend API Routers & Tenant Isolation Integration

#### Task 3.1: Weather API Router
- **Files Affected:** `backend/app/api/weather.py` (New)
- **Implementation Responsibility:** Implement `GET /api/v1/farms/{farm_id}/weather`.
- **Details:**
  - Dependencies:
    - `current_farmer: Farmer = Depends(require_active_consent)` (Mandatory active consent guard; returns HTTP 403 if withdrawn).
    - `db: Session = Depends(get_db)`
  - Tenant Isolation:
    - Query `Farm` where `Farm.id == farm_id` and `Farm.farmer_id == current_farmer.id`.
    - If not found: raise `HTTPException(status_code=404, detail="Farm parcel not found or access denied")`.
  - Active Crop Context:
    - Query active crop (`CropOnFarm.is_active == True`).
    - Resolve localized crop names from `crops_catalog.json` (e.g. `crop_name_en`, `crop_name_kn`).
  - Connector Invocation:
    - Call `open_meteo_client.get_weather(farm.latitude, farm.longitude, farm.name, active_crop_context)`.
  - Response: Unified `WeatherResponse` schema.
- **Dependencies:** Task 1.2, Task 2.2.
- **Acceptance Criteria:** Returns 401 without auth, 403 when consent withdrawn, 404 on cross-farmer access, 200 with structured response on valid access.

#### Task 3.2: Geocoding API Router
- **Files Affected:** `backend/app/api/geo.py` (New)
- **Implementation Responsibility:** Implement `GET /api/v1/geo/search` and `GET /api/v1/geo/reverse`.
- **Details:**
  - Both endpoints depend on `require_active_consent` (HTTP 403 if withdrawn).
  - **Forward Search (`GET /api/v1/geo/search?q={query}`):**
    - Validates query: stripped, rejected if $<3$ or $>100$ characters (HTTP 422).
    - Calls `geocoding_client.search_places(q)`.
    - Returns `GeoSearchResponse`. On provider outage, returns HTTP 503 (`GEOCODING_SERVICE_UNAVAILABLE`).
  - **Reverse Geocoding (`GET /api/v1/geo/reverse?lat={lat}&lon={lon}`):**
    - Validates coordinates: $-90 \le \text{lat} \le 90$ and $-180 \le \text{lon} \le 180$ (HTTP 422 if invalid; no clamping).
    - Calls `geocoding_client.reverse_geocode(lat, lon)`.
    - Returns `GeoReverseResponse` (HTTP 200 even if unresolvable, with `resolved: false` and stable `reason_code`).
- **Dependencies:** Task 1.2, Task 2.1.
- **Acceptance Criteria:** Strict validation; 403 on withdrawn consent; search returns candidates or 503; reverse returns resolution or non-blocking failure schema.

#### Task 3.3: App Router Registration & Lifespan Verification
- **Files Affected:** `backend/app/main.py`
- **Implementation Responsibility:** Register new routers in FastAPI application.
- **Details:**
  - Include `weather_router` with prefix `settings.API_V1_STR`.
  - Include `geo_router` with prefix `settings.API_V1_STR`.
- **Dependencies:** Task 3.1, Task 3.2.
- **Acceptance Criteria:** `/api/v1/farms/{farm_id}/weather`, `/api/v1/geo/search`, and `/api/v1/geo/reverse` appear in OpenAPI documentation (`/docs`) and respond correctly.

---

### Phase 4: Frontend Weather & Geocoding User Interface

#### Task 4.1: API Client & TypeScript Interfaces
- **Files Affected:** `frontend/src/services/api.ts`
- **Implementation Responsibility:** Add TypeScript interfaces and API methods for M3 endpoints.
- **Details:**
  - Interfaces: `WeatherResponse`, `WeatherProvenance`, `CurrentWeather`, `DailyForecastItem`, `HourlyForecastItem`, `DistrictNormalItem`, `ManualAssessmentItem`, `GeoSearchResultItem`, `GeoReverseResponse`.
  - Methods:
    - `api.getFarmWeather(farmId: number): Promise<WeatherResponse>`
    - `api.searchPlaces(query: str): Promise<GeoSearchResponse>`
    - `api.reverseGeocode(lat: number, lon: number): Promise<GeoReverseResponse>`
  - Handles HTTP 403 consent errors, 404 farm errors, and 503 geocoding errors cleanly.
- **Dependencies:** Phase 3.
- **Acceptance Criteria:** Full TypeScript strict compliance with zero `any` types for M3 models.

#### Task 4.2: Bilingual Localization (English & Kannada)
- **Files Affected:**
  - `frontend/src/locales/en.json`
  - `frontend/src/locales/kn.json`
- **Implementation Responsibility:** Add all M3 translations.
- **Details:**
  - Canonical WMO weather code mapping:
    - `0`: "Clear sky" / "ಸ್ವಚ್ಛ ಆಕಾಶ"
    - `1`: "Mainly clear" / "ಹೆಚ್ಚಾಗಿ ಸ್ವಚ್ಛ"
    - `2`: "Partly cloudy" / "ಭಾಗಶಃ ಮೋಡ"
    - `3`: "Overcast" / "ಮೋಡ ಕವಿದ ವಾತಾವರಣ"
    - `51, 53, 55`: "Drizzle" / "ತುಂತುರು ಮಳೆ"
    - `61, 63, 65`: "Rain" / "ಮಳೆ"
    - `80, 81, 82`: "Rain showers" / "ಮಳೆಯ ಅಬ್ಬರ"
    - `95`: "Thunderstorm" / "ಗುಡುಗು ಸಹಿತ ಮಳೆ"
    - Fallback for unknown codes: "Weather data available" / "ಹವಾಮಾನ ಮಾಹಿತಿ ಲಭ್ಯವಿದೆ"
  - Data Provenance Badges:
    - Live: "Live" / "ಲೈವ್"
    - Fresh Cache: "Fresh Cache" / "ತಾಜಾ ಸಂಗ್ರಹ"
    - Stale Data: "Stale Data" / "ಹಳೆಯ ಮಾಹಿತಿ"
    - Historical Baseline: "Historical Climate Baseline" / "ಐತಿಹಾಸಿಕ ಹವಾಮಾನ ಮಾಹಿತಿ"
    - Unavailable: "Weather Unavailable" / "ಹವಾಮಾನ ಮಾಹಿತಿ ಲಭ್ಯವಿಲ್ಲ"
  - Stale warning banners and uncertainty notes for medium-range forecasts.
  - Manual assessment action steps.
  - Place search labels, placeholders, and error messages.
- **Dependencies:** None.
- **Acceptance Criteria:** Every user-facing M3 string exists in both `en.json` and `kn.json`.

#### Task 4.3: Geocoding Search & Coordinate Auto-Fill in Farm Setup Wizard & Edit Modal
- **Files Affected:**
  - `frontend/src/pages/FarmSetupWizard.tsx`
  - `frontend/src/pages/Dashboard.tsx`
- **Implementation Responsibility:** Add place search and reverse verification into farm parcel setup.
- **Details:**
  - **Village / Taluk Search Input:**
    - Placed in Step 1 (Farm Infrastructure) above coordinate inputs.
    - Explicit "Search" button and Enter key trigger (requires min 3 characters).
    - Displays candidate cards with administrative hierarchy (`Village` $\rightarrow$ `Taluk` $\rightarrow$ `District` $\rightarrow$ `State`).
    - Selecting a candidate fills `latitude` and `longitude`, displays a tag *"Populated via place search"*, and leaves coordinates editable.
    - Gracefully handles empty results (`"No matching village or taluk found"`) and 503 provider outages (`"Place search temporarily unavailable. Use GPS or enter coordinates manually"`).
  - **Reverse Geocoding Confirmation:**
    - Fired once after GPS button capture, or via an explicit link *"Verify Place Name"*.
    - Displays resolved locality name below coordinates as a confirmation helper.
    - On failure, displays *"Place name lookup unavailable. Coordinates retained."* Never blocks form submission.
- **Dependencies:** Task 4.1, Task 4.2.
- **Acceptance Criteria:** Farmer can search village, select candidate, auto-fill coordinates, and save farm parcel; GPS and manual entry remain fully functional if search fails.

#### Task 4.4: Weather Card Component on Farmer Dashboard
- **Files Affected:**
  - `frontend/src/components/WeatherCard.tsx` (New)
  - `frontend/src/pages/Dashboard.tsx` (Mount weather card per farm parcel)
- **Implementation Responsibility:** Build the bilingual, multi-tier weather card.
- **Details:**
  - **Context Header:** Displays Farm name, coordinates, and active crop context (`Active Crop: Tomato (Flowering)`).
  - **Provenance Badge:** Distinct color-coded badge (Live = Green, Fresh Cache = Blue/Green, Stale = Amber, Historical = Purple, Unavailable = Gray) with fetch timestamp in `Asia/Kolkata`.
  - **Warning Banner:** Rendered prominently when `is_stale: true`, advising that data is outdated.
  - **Current Snapshot:** Temperature (°C), Humidity (%), Precipitation (mm), Wind speed (km/h), and condition icon. Null values display as `"--"`.
  - **Expandable 7-Day Daily Forecast:** High/Low temps, rain mm, rain chance %, WMO condition, and horizon indicators (Days 1–3 short-range, Days 4–7 medium-range with uncertainty notice).
  - **24-Hour 3-Hour Interval Timeline:** 8 consecutive intervals with time, temp, rain, and wind.
  - **Historical Climate Baseline View (Tier 3):** Rendered when `data_source == "climatological_normals"`, displaying monthly average high/low, monthly rainfall, and explicit disclosure that live weather is unavailable.
  - **Manual Assessment View (Tier 4):** Rendered when `data_source == "unavailable"`, displaying soil moisture test steps.
  - **Consent Guard:** When HTTP 403 is received, displays an alert: *"Data processing consent has been withdrawn. Please re-enable consent in settings to view farm weather."*
- **Dependencies:** Task 4.1, Task 4.2.
- **Acceptance Criteria:** Renders cleanly on mobile viewports; visually distinguishes all 4 fallback states; never shows M4 recommendations.

---

### Phase 5: Verification, Test Automation & E2E Walkthrough

#### Task 5.1: Backend Pytest Suite
- **Files Affected:**
  - `backend/tests/test_weather.py` (New)
  - `backend/tests/test_geo.py` (New)
  - `backend/tests/test_climatology.py` (New)
- **Implementation Responsibility:** Author comprehensive unit and integration tests with mocked external providers.
- **Details:**
  - **Mocked HTTP:** All calls to `api.open-meteo.com` and `nominatim.openstreetmap.org` are mocked (zero real network calls).
  - **Mandatory Boundary & Edge Case Test Cases:**
    - **Cache Boundary Tests:**
      - Age $= 10,800\text{s}$ (exactly 3 hours): verifies `data_source = "fresh_cache"`.
      - Age $= 10,801\text{s}$ (just over 3 hours): verifies `data_source = "stale_cache"` with warning code.
      - Age $= 86,400\text{s}$ (exactly 24 hours): verifies `data_source = "stale_cache"`.
      - Age $= 86,401\text{s}$ (just over 24 hours): verifies cache entry is rejected/evicted, falling through to Tier 3/4.
    - **Stale Forecast Slicing Test:**
      - Verifies that when serving `stale_cache`, past 3-hour forecast intervals are filtered out and only future intervals are returned.
    - **Geocoding Query Length Boundary Tests:**
      - Query length $= 0, 1, 2$ characters: returns HTTP 422.
      - Query length $= 3$ characters: returns HTTP 200.
      - Query length $= 100$ characters: returns HTTP 200.
      - Query length $= 101$ characters: returns HTTP 422.
    - **Coordinate Validation Boundary Tests:**
      - Latitude $= -90.0, 90.0$ and Longitude $= -180.0, 180.0$: valid (HTTP 200).
      - Latitude $= -90.1, 90.1$ and Longitude $= -180.1, 180.1$: rejected with HTTP 422 (never clamped).
    - **Rate Limiter Boundary Test:**
      - Verifies sequential spacing of $\ge 1.0\text{s}$ between outbound Nominatim calls under concurrent load.
    - **Consent Boundary Tests:**
      - Withdrawn consent (`dpdp_consent = False`): asserts HTTP 403 on `/farms/{id}/weather`, `/geo/search`, and `/geo/reverse`, and asserts zero external provider HTTP calls occur.
      - Restored consent (`dpdp_consent = True`): asserts full functionality restored.
    - **Tenant Isolation Test:**
      - Farmer A accessing Farmer B's farm weather returns HTTP 404.
    - **Provider Outage Simulation Tests:**
      - Open-Meteo timeout, HTTP 500, HTTP 429: verifies graceful cascade through hierarchy.
      - Nominatim timeout, HTTP 500: forward returns HTTP 503; reverse returns HTTP 200 with `resolved: false` and `reason_code = "PROVIDER_UNAVAILABLE"`.
    - **IMD Normals Unavailability Test:**
      - Unmapped coordinates or missing district tables return `data_source = "unavailable"` (Tier 4).
- **Dependencies:** Phase 1, Phase 2, Phase 3.
- **Acceptance Criteria:** `python -m pytest tests -v` passes 100% of tests (all existing M1/M2 tests + new M3 tests).

#### Task 5.2: Frontend Typecheck & Production Build
- **Files Affected:** `frontend/`
- **Implementation Responsibility:** Verify TypeScript strict compilation and Vite bundling.
- **Commands:**
  - `npx tsc -b` (Exit code 0, 0 type errors).
  - `npm run build` (Exit code 0, production bundle built).
- **Acceptance Criteria:** Zero build warnings or type errors.

#### Task 5.3: Automated End-to-End Walkthrough Script
- **Files Affected:**
  - `backend/verify_m3_e2e.py` (New)
  - `backend/run_m3_e2e.py` (New)
- **Implementation Responsibility:** Build an automated E2E script covering the full Milestone 3 journey.
- **Walkthrough Steps:**
  1. M1 Health check (`/api/v1/health`).
  2. Dev login with mock OTP & mandatory consent.
  3. Forward place search for village ("Bangarapet" $\rightarrow$ coordinates).
  4. Reverse geocoding verification for coordinates.
  5. Farm parcel creation with resolved coordinates.
  6. Active crop registration on parcel.
  7. Fetch live farm weather (`/farms/{id}/weather`) -> verifies `data_source = "live"`.
  8. Repeat fetch -> verifies `data_source = "fresh_cache"`.
  9. Simulate provider failure with expired cache -> verifies `data_source = "stale_cache"` with warning code.
  10. Simulate provider failure with no cache on supported district -> verifies `data_source = "climatological_normals"`.
  11. Simulate provider failure on unsupported district -> verifies `data_source = "unavailable"` with manual assessment steps.
  12. Withdraw general consent -> verifies `/farms/{id}/weather`, `/geo/search`, and `/geo/reverse` return HTTP 403.
  13. Re-enable general consent -> verifies full access restored.
  14. Cross-farmer weather access -> verifies HTTP 404.
  15. Account deletion cleanup and verification of cascade.
- **Dependencies:** Phases 1–4.
- **Acceptance Criteria:** Script executes against local uvicorn instance and exits with code 0.

---

## 4. Plan Consistency Review against `MILESTONE_3_REQUIREMENTS.md`

| Requirement Area | Plan Section Addressing It | Verification & Compliance |
|---|---|:---:|
| **Fallback Sequence** (`live → fresh_cache → stale_cache → normals → unavailable`) | §1, §3 (Task 2.2, Task 3.1) | Full compliance; live attempted first, cache tested $\le 3\text{h}$ and $\le 24\text{h}$, normals, then manual. |
| **Evidence-Based IMD Normals** | §2.3, §3 (Task 1.3) | Curation strictly from verified IMD tables (*Climatological Normals 1981–2010*); zero fabrication; unsupported districts return `unavailable`. |
| **Nullable Current Metrics** | §3 (Task 1.2, Task 2.2) | All current metrics `Optional[float]`; no precipitation probability in current; missing values display as `"--"`. |
| **Hourly Forecast (8 x 3h Slices)** | §3 (Task 1.2, Task 2.2, Task 4.4) | Exactly eight 3-hour intervals covering 24h; expired intervals filtered from stale cache. |
| **Cache Semantics & TTLs** | §1, §3 (Task 1.1, Task 2.1, Task 2.2) | Fresh $\le 3\text{h}$, stale $>3\text{h}$ and $\le 24\text{h}$, expired $>24\text{h}$ unusable; updates only on live success; process-local single worker. |
| **NFR-03 Timeouts (No "Circuit Breakers")** | §3 (Task 1.1, Task 2.1, Task 2.2) | Strict $5\text{s}/10\text{s}$ timeouts; zero automated retry loops; no vague circuit breaker terminology. |
| **Standardized Timezone** | §1, §3 (Task 3.1, Task 4.4) | `Asia/Kolkata` fixed for frontend presentation; UTC ISO 8601 in all API payloads. |
| **Nominatim Rate Limiting** | §3 (Task 1.1, Task 2.1) | Shared in-process global rate limiter guaranteeing $\le 1$ outbound req/sec. |
| **Explicit Forward Search** | §3 (Task 2.1, Task 4.3) | Min 3 chars, max 100 chars, explicit search button/Enter; no keystroke autocomplete. |
| **Non-Blocking Reverse Geocoding** | §3 (Task 2.1, Task 4.3) | Optional confirmation helper; failures return HTTP 200 with `resolved: false`; coordinates retained; save unblocked. |
| **Zero Farmer PII to Third Parties** | §1, §3 (Task 2.1, Task 2.2, Task 5.1) | Open-Meteo receives only numeric coords; Nominatim receives only sanitized place query or coords. |
| **Consent Guard (HTTP 403)** | §3 (Task 3.1, Task 3.2, Task 5.1) | `require_active_consent` on all 3 endpoints; blocks external calls immediately when consent withdrawn. |
| **Tenant Isolation (HTTP 404)** | §3 (Task 3.1, Task 5.1) | Farm ownership check enforces isolation; cross-farmer access returns 404. |
| **Bilingual Localization** | §3 (Task 4.2) | Complete English and Kannada mapping for WMO codes, badges, error alerts, and manual steps. |
| **Preservation of M1/M2 Code** | §1, §2.2 | Existing M1 health check and M2 farmer/farm/crop/privacy models, schemas, and routes preserved unchanged. |
| **Strict Scope Boundary** | §1, §5 | Zero M4 FAO-56 irrigation engines, disease vision models, spraying recommendations, or mandi price connectors. |

---

## 5. Potential Risks & Mitigation Strategies

1. **Risk: Upstream Provider Downtime during Real-World Use**
   - *Mitigation:* The 4-tier fallback hierarchy ensures that even if Open-Meteo is completely down, farmers receive fresh cache ($\le 3\text{h}$), stale cache ($\le 24\text{h}$ with warning), or historical IMD district normals, gracefully falling back to manual soil moisture guidance.
2. **Risk: Nominatim Rate-Limiting Violations**
   - *Mitigation:* The shared global rate limiter enforces a strict 1-second delay between outbound requests across both forward and reverse lookups, coupled with a 24-hour place cache to eliminate redundant requests.
3. **Risk: Inaccurate or Interpolated Climate Data**
   - *Mitigation:* `district_normals.json` is strictly seeded with published IMD tables (*Climatological Normals 1981–2010*). If a farm coordinate falls outside supported districts, the system cleanly drops to Tier 4 (`unavailable`) rather than fabricating numbers.
4. **Risk: Unwanted Presentation of Outdated Forecasts**
   - *Mitigation:* When serving `stale_cache`, any 3-hour forecast intervals that have already passed in real time are filtered out, preventing the UI from showing past hours as upcoming forecasts.

---

## 6. Definition of Done (DoD) for Milestone 3

- [ ] All 3 new API endpoints operational: `/api/v1/farms/{farm_id}/weather`, `/api/v1/geo/search`, `/api/v1/geo/reverse`.
- [ ] Fallback hierarchy verified across all 4 tiers (`live`, `fresh_cache`, `stale_cache`, `climatological_normals`, `unavailable`).
- [ ] Offline IMD district normals verified against official published IMD tables with full metadata.
- [ ] Nominatim global rate limiter verifiably enforces $\le 1$ outbound request per second.
- [ ] Forward search auto-fills coordinates; reverse geocoding provides non-blocking place confirmation.
- [ ] Mandatory consent guard verified (HTTP 403 when consent withdrawn; zero external calls).
- [ ] Tenant isolation verified (HTTP 404 on cross-farmer farm weather access).
- [ ] Zero farmer PII transmitted to Open-Meteo or Nominatim.
- [ ] Pytest suite passes 100% of tests with mocked external providers.
- [ ] Strict TypeScript (`npx tsc -b`) and Vite production build (`npm run build`) pass cleanly with exit code 0.
- [ ] Automated E2E verification walkthrough script exits with code 0.
- [ ] All existing Milestone 1 and Milestone 2 tests and functionality continue to pass without regression.
- [ ] Zero out-of-scope features (no irrigation calculation engines, disease detection models, or spraying recommendations).
