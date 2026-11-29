# AgriConnect — Milestone 3 Requirements Specification: External Weather & Geocoding Connectors

> **Document Version:** v1.1 (Revised Discussion Baseline)  
> **Milestone:** Milestone 3 — External Weather & Geocoding Connectors  
> **Master Reference:** `AgriConnect_GSD_Plan.md` (v1.3.1 §12 Task 0.3)  
> **Status:** **REQUIREMENTS REVISED — AWAITING USER APPROVAL TO COMMENCE PLANNING**  
> **Prerequisites:** Milestone 1 (Verified), Milestone 2 (Audited & Archived)

---

## 1. Confirmed Objectives

1. **Weather Integration (`OpenMeteoClient`):**
   - Implement a reusable, resilient `OpenMeteoClient` that queries Open-Meteo for live current weather, a 7-day daily forecast, and next-24-hour forecast in eight consecutive 3-hour intervals using saved farm parcel coordinates.
   - Capture solar radiation ($MJ/m^2$ or $W/m^2$) and dew point in backend data structures for downstream Milestone 4 FAO-56 Penman-Monteith calculations, without displaying them on the primary farmer card.
2. **Weather Fallback Hierarchy:**
   - Enforce the strict sequential fallback order:
     $$\mathbf{live} \longrightarrow \mathbf{fresh\_cache} \longrightarrow \mathbf{stale\_cache} \longrightarrow \mathbf{climatological\_normals} \longrightarrow \mathbf{unavailable}$$
   - **Provider First:** Attempt Open-Meteo first on every farm weather request.
   - **Cache Freshness:** On provider failure, serve in-process cache up to 3 hours old as `fresh_cache`. If older than 3 hours and up to 24 hours old, serve as `stale_cache` with a prominent warning banner and exclude expired intervals. Cache entries older than 24 hours are unusable.
   - **Evidence-Based Historical Normals:** If no cache $\le 24\text{h}$ exists, attempt verified offline IMD district climatological normals.
   - **Graceful Unavailability:** If normals are unmapped or missing, return `unavailable` with structured manual field observation guidance.
   - **Core Invariant:** Never present stale data, forecast probabilities, or historical normals as live current observations or future forecasts.
3. **Geocoding Integration (`GeocodingClient`):**
   - Implement a reusable, rate-limited `GeocodingClient` backed by OpenStreetMap Nominatim.
   - Support forward village/taluk place search (explicit action, $\ge 3$ characters) to auto-fill farm parcel coordinates.
   - Support on-demand reverse geocoding as an optional location confirmation helper for GPS and manual coordinate entry.
   - **Core Invariant:** Geocoding is strictly an assistive convenience; provider failure or lookup miss must **never** block farm parcel creation, editing, or coordinate saving.
4. **Tenant Isolation, Security & Privacy Realism:**
   - Require active data-processing consent (`require_active_consent`) for all M3 endpoints.
   - Enforce farm ownership (cross-farmer weather requests return HTTP 404).
   - Zero farmer PII transmitted to external providers (Open-Meteo receives only numeric coordinates; Nominatim receives only sanitized place query strings or coordinates).
5. **Bilingual Localization:**
   - Complete English (`en`) and Kannada (`kn`) frontend localization for all weather conditions (canonical WMO code mapping), timestamps (IST / `Asia/Kolkata`), provenance badges, place names, error alerts, and manual guidance.

---

## 2. Functional Requirements

### 2.1 Weather Integration (Open-Meteo)
- **FR-W01 (Parcel Scoping):** Weather is requested per farm parcel (`GET /api/v1/farms/{farm_id}/weather`), using the farm's stored latitude and longitude.
- **FR-W02 (Parcel & Crop Context Header):** Display farm parcel name, coordinates, and active crop context (crop name and current growth stage, e.g. *"Tomato • Flowering"*) as metadata on the weather view.
- **FR-W03 (Current Conditions — Nullable Metrics):**
  - Return current observed/modeled metrics from Open-Meteo: `temperature_c`, `relative_humidity_pct`, `precipitation_mm`, `wind_speed_kmh`, `wind_direction_deg`, and `weather_code`.
  - All current metric fields must be nullable (`Optional[float]`). Any metric omitted or unavailable from Open-Meteo must be represented as `null` and displayed on the UI as unavailable (`"--"`).
  - **Strict Separation:** Precipitation probability is a forecast-only metric; it must **never** be copied, fabricated, or mislabeled as a current observation.
- **FR-W04 (7-Day Daily Forecast):** Display a 7-day daily forecast table/cards showing expected max/min temperature (°C), total precipitation sum (mm), precipitation probability (%), canonical WMO weather code, and descriptive forecast horizon metadata (`short_range` for days 1–3, `medium_range` for days 4–7 with explicit uncertainty messaging).
- **FR-W05 (Next-24-Hour Breakdown in 3-Hour Slices):**
  - Return exactly **eight consecutive 3-hour intervals** covering the full upcoming 24-hour window ($8 \times 3 = 24\text{ hours}$).
  - Each slice contains: `time_utc` (UTC ISO 8601), `temperature_c`, `precipitation_mm`, `precipitation_probability_pct`, `wind_speed_kmh`, `weather_code`, and `is_expired` flag.
  - Do not return fewer intervals as though they cover the complete 24-hour period.
- **FR-W06 (Backend Data Ingestion for M4):** Ingest and store solar radiation ($MJ/m^2$ or $W/m^2$) and dew point in backend data structures and cache entries for future M4 FAO-56 calculations; do not expose raw radiation metrics on the primary farmer card.
- **FR-W07 (Zero Unsupported Recommendations in M3):** Milestone 3 must NOT generate spraying recommendations, irrigation advice, fertilizer timings, or disease risk predictions. Weather data is presented as verified meteorological facts only.

---

### 2.2 Weather Fallback Sequence & Semantics

The fallback logic executes strictly in the following sequence:

```
[Incoming Request: GET /farms/{farm_id}/weather]
                       │
                       ▼
         [Attempt Open-Meteo Live API]
          ├── SUCCESS ───────────────────> data_source = "live"
          │                                (Updates in-process cache, returns HTTP 200)
          └── FAILURE (Timeout / 5xx / 429 / Network)
                       │
                       ▼
         [Check In-Process Cache: Age ≤ 3 hrs?]
          ├── YES (≤ 3h) ────────────────> data_source = "fresh_cache"
          │                                (Returns HTTP 200 with Fresh Cache badge)
          └── NO (> 3h or Miss)
                       │
                       ▼
         [Check In-Process Cache: 3 hrs < Age ≤ 24 hrs?]
          ├── YES (≤ 24h) ───────────────> data_source = "stale_cache"
          │                                (Returns HTTP 200 + Warning banner;
          │                                 excludes expired hourly forecast intervals)
          └── NO (> 24h or Miss)
                       │
                       ▼
         [Lookup Verified IMD District Climatological Normals]
          ├── Boundary/Centroid Match ───> data_source = "climatological_normals"
          │   (Supported IMD District)     (Returns HTTP 200 + Historical Baseline card)
          └── Unmapped or Unsupported
                       │
                       ▼
         [Tier 4: Manual Assessment Notice]
          └── No Data Available ─────────> data_source = "unavailable"
                                           (Returns HTTP 200 + Manual Soil/Sky Guidance)
```

- **FR-WF01 (Tier 1 — Live Provider Response):** Attempted first on every request. On success, returns `data_source = "live"` and updates the in-process cache with `fetched_at_utc = now`.
- **FR-WF02 (Tier 2A — Fresh Cache):** On provider failure, if a cache entry exists for the farm's coordinates with age $\le 3\text{ hours}$ ($\le 10,800\text{ seconds}$ from `fetched_at_utc`), returns `data_source = "fresh_cache"`. Badge: *"Fresh Cache • Updated X mins ago"*.
- **FR-WF03 (Tier 2B — Stale Cache):** On provider failure, if no fresh cache exists but an entry exists with age $> 3\text{ hours}$ and $\le 24\text{ hours}$ ($\le 86,400\text{ seconds}$), returns `data_source = "stale_cache"` with `is_stale: true` and an amber warning banner. Expired hourly intervals are excluded; only future intervals are returned.
- **FR-WF04 (Tier 3 — Evidence-Based IMD District Climatological Normals):**
  - Activated only when provider fails and no cache $\le 24\text{h}$ exists.
  - Sourced from offline verified IMD District Climatological Tables stored in `backend/app/knowledge/district_normals.json`.
  - Mapped via offline district-boundary GeoJSON / point-in-polygon first, with Haversine centroid mapping ($\le 60\text{ km}$) as secondary fallback.
  - **Evidence Invariant:** Only districts with verified data from published official IMD sources (e.g., IMD District Climatological Tables) are included. Unsupported, unverified, or out-of-boundary districts return `data_source = "unavailable"` (Tier 4). Zero fabrication, interpolation, or state-average substitution.
  - **Structural Invariant:** Displayed strictly as **Historical Monthly Climate Baseline (IMD)**. The `current` and `forecast` response blocks are `null`. Normals are strictly informational; zero irrigation, disease, spraying, or crop recommendations are derived from normals.
- **FR-WF05 (Tier 4 — Manual Assessment):**
  - Activated when provider fails, cache is absent or $> 24\text{h}$ old, and district normals cannot be mapped or verified.
  - Returns `data_source = "unavailable"` with `current`, `forecast`, and `climatological_normals` as `null`.
  - Provides structured manual observation guidance (soil moisture depth check, sky/wind observation).

---

### 2.3 Cache Semantics & Process Model
- **CS-01 (Update Condition):** The in-process cache updates **only** after a successful live response from Open-Meteo. Failed attempts, cached fallbacks, or climatological lookups never update the cache.
- **CS-02 (Freshness Anchor):** Freshness age is strictly measured as `current_time_utc - fetched_at_utc`.
- **CS-03 (Fresh Cache TTL):** Age $\le 3\text{ hours}$ ($10,800\text{ seconds}$).
- **CS-04 (Stale Cache Horizon):** Age $> 3\text{ hours}$ and $\le 24\text{ hours}$ ($86,400\text{ seconds}$).
- **CS-05 (Hard Eviction / Expiry):** Entries older than 24 hours are expired and unusable. They are dropped from fallback consideration.
- **CS-06 (Process Model):** Process-local in-memory cache protected by asyncio locks. Documented for single-worker backend deployment in Milestone 3.

---

### 2.4 Forward Geocoding (Nominatim Place Search)
- **FR-G01 (Search Endpoint):** `GET /api/v1/geo/search?q={query}` requiring JWT auth and active consent.
- **FR-G02 (Input Sanitization):** Query string stripped, control characters rejected, minimum 3 characters, maximum 100 characters. Input outside limits rejected with **HTTP 422**.
- **FR-G03 (Explicit Action):** Triggered by explicit Search button click or Enter key; continuous per-keystroke autocomplete is strictly prohibited.
- **FR-G04 (Candidate Results):** Returns up to 5 matching places. `count` must exactly equal `results.length`. Empty match returns HTTP 200 with `{"query": "...", "count": 0, "results": []}`.
- **FR-G05 (Administrative Hierarchy & Disambiguation):** Scoped to India (`countrycodes=in`) with preferred Karnataka viewbox bias (without excluding other valid Indian locations). Returns structured hierarchy: `village_or_town`, `taluk`, `district`, `state`, `country`, `latitude`, `longitude`. Missing hierarchy levels return `null`. Non-Karnataka locations accurately display their actual state.
- **FR-G06 (Form Integration):** Selecting a result populates farm `latitude` and `longitude`, preserves manual editability, and indicates "Populated via place search".

---

### 2.5 Reverse Geocoding (Nominatim Coordinate Confirmation)
- **FR-RG01 (Reverse Endpoint):** `GET /api/v1/geo/reverse?lat={lat}&lon={lon}` requiring JWT auth, active consent, and coordinate bounds validation ($-90 \le \text{lat} \le 90$, $-180 \le \text{lon} \le 180$).
- **FR-RG02 (Trigger Policy):** Fired strictly once after successful browser GPS capture, or when the user explicitly clicks "Verify Place Name". Never triggered continuously while typing coordinates.
- **FR-RG03 (Resolution Contract):** Returns `resolved: true` with administrative hierarchy on success; returns `resolved: false` with null place fields and stable `reason_code` (`PLACE_NOT_FOUND`, `PROVIDER_UNAVAILABLE`) on lookup failure. Original coordinates are always preserved.
- **FR-RG04 (Non-Blocking Invariant):** Failure never invalidates coordinates or blocks farm creation/updating. Retains raw coordinates.
- **FR-RG05 (Zero Redundant Lookup):** When a farmer selects a forward search candidate, the forward hierarchy is reused directly; no redundant reverse lookup is made.

---

## 3. Non-Functional Requirements

- **NFR-01 (Nominatim Rate Limiting):** Shared in-process global rate limiter ensuring outbound requests to OpenStreetMap Nominatim never exceed **1 request per second**. Check in-memory cache before issuing external requests.
- **NFR-02 (User-Agent Identification):** Nominatim calls must include a descriptive, identifiable `User-Agent` configured in `config.py` (e.g., `AgriConnect/1.3.1 (https://github.com/Venky-S-07/AgriConnect; contact: dev@agriconnect.local)`).
- **NFR-03 (Timeouts & Safe Error Handling):** Upstream HTTP calls use strict timeouts ($5.0\text{s}$ connect / $10.0\text{s}$ read) with **zero automated retry loops** to prevent retry storms against upstream servers.
- **NFR-04 (In-Process Memory Caching):**
  - Weather Cache: 3-hour TTL, maximum 24-hour stale retention, keyed by coordinates rounded to 3 decimal places ($\approx 110\text{ meters}$).
  - Forward Place Search Cache: 24-hour TTL keyed by sanitized query string.
  - Reverse Geocoding Cache: 24-hour TTL keyed by coordinates rounded to 4 decimal places ($\approx 11\text{ meters}$).
  - Thread-safe and process-local (single backend worker documented for M3).
- **NFR-05 (Zero Third-Party PII Leaks):** Open-Meteo receives only numeric `(lat, lon)`. Nominatim receives only sanitized place query strings or numeric `(lat, lon)`. Zero names, phone numbers, farm names, crops, or soil metadata are transmitted.
- **NFR-06 (Lightweight Monolith):** No Redis, Celery, PostgreSQL, or external message queues. Uses standard Python libraries (`httpx`, `asyncio`, standard in-memory structures).
- **NFR-07 (Bilingual Presentation & Standard Timezone):** All user-facing strings localized in `en.json` and `kn.json`. Frontend maps raw backend WMO codes and status identifiers to localized text. Farm-local presentation uses Indian Standard Time (`Asia/Kolkata` / IST, UTC+05:30) with UTC ISO 8601 timestamps in all API contracts.

---

## 4. API Response Contracts

### 4.1 Weather API: `GET /api/v1/farms/{farm_id}/weather`
- **Headers:** `Authorization: Bearer <token>`
- **Response (HTTP 200 OK — Live / Cached State):**
```json
{
  "farm_id": 1,
  "farm_name": "Main Homestead Parcel",
  "latitude": 13.1332,
  "longitude": 78.1254,
  "timezone": "Asia/Kolkata",
  "active_crop": {
    "crop_id": "tomato",
    "crop_name_en": "Tomato",
    "crop_name_kn": "ಟೊಮೆಟೊ",
    "current_stage": "FLOWERING"
  },
  "provenance": {
    "data_source": "live", // "live" | "fresh_cache" | "stale_cache" | "climatological_normals" | "unavailable"
    "fetched_at_utc": "2026-11-18T05:30:00Z",
    "model_valid_at_utc": "2026-11-18T05:00:00Z",
    "cache_age_seconds": 0,
    "is_stale": false,
    "warning_code": null // "STALE_DATA_WARNING" when is_stale is true
  },
  "current": {
    "temperature_c": 26.4,
    "relative_humidity_pct": 68.0,
    "precipitation_mm": 0.0,
    "wind_speed_kmh": 11.2,
    "wind_direction_deg": 140.0,
    "weather_code": 1
  },
  "forecast": {
    "daily": [
      {
        "date": "2026-11-18",
        "temp_max_c": 29.1,
        "temp_min_c": 18.5,
        "precipitation_sum_mm": 0.0,
        "precipitation_probability_pct": 15,
        "weather_code": 1,
        "forecast_horizon_days": 1,
        "forecast_period": "short_range" // "short_range" (days 1-3) | "medium_range" (days 4-7)
      }
    ],
    "hourly_24h": [
      {
        "time_utc": "2026-11-18T06:00:00Z",
        "temperature_c": 27.0,
        "precipitation_mm": 0.0,
        "precipitation_probability_pct": 10,
        "wind_speed_kmh": 12.0,
        "weather_code": 1,
        "is_expired": false
      }
      // Exactly 8 consecutive 3-hour intervals covering the 24-hour window
    ]
  },
  "climatological_normals": null,
  "manual_assessment": null
}
```

*When `data_source == "climatological_normals"`:*
- `current` and `forecast` are `null`.
- `climatological_normals` contains:
```json
{
  "climatological_normals": {
    "district_id": "kolar",
    "district_name_en": "Kolar",
    "district_name_kn": "ಕೋಲಾರ",
    "month": 11,
    "mean_daily_max_temp_c": 28.4,
    "mean_daily_min_temp_c": 17.8,
    "monthly_rainfall_mm": 48.2,
    "rainy_days_count": 3.4,
    "mean_relative_humidity_pct": 66.0,
    "source_document": "IMD Climatological Normals of District Stations",
    "reference_period": "1981–2010",
    "curation_date": "2026-11-18",
    "verified_by": "AgriConnect Agronomy Core"
  }
}
```

*When `data_source == "unavailable"`:*
- `current`, `forecast`, and `climatological_normals` are `null`.
- `manual_assessment` contains:
```json
{
  "manual_assessment": {
    "guidance_code": "MANUAL_FIELD_ASSESSMENT_REQUIRED",
    "steps": [
      "check_soil_moisture_depth_2_inches",
      "observe_wind_and_cloud_cover"
    ]
  }
}
```

---

### 4.2 Forward Geocoding: `GET /api/v1/geo/search?q={query}`
- **Headers:** `Authorization: Bearer <token>`
- **Response (HTTP 200 OK):**
```json
{
  "query": "Bangarapet",
  "count": 1,
  "results": [
    {
      "place_id": "osm_12345678",
      "display_name": "Bangarapet, Kolar District, Karnataka, India",
      "village_or_town": "Bangarapet",
      "taluk": "Bangarapet",
      "district": "Kolar",
      "state": "Karnataka",
      "country": "India",
      "latitude": 12.9772,
      "longitude": 78.2045,
      "source": "nominatim" // "nominatim" | "cache"
    }
  ]
}
```
*Note: Empty match returns HTTP 200 with `{"query": "...", "count": 0, "results": []}`. Provider outage returns HTTP 503 with `GEOCODING_SERVICE_UNAVAILABLE`.*

---

### 4.3 Reverse Geocoding: `GET /api/v1/geo/reverse?lat={lat}&lon={lon}`
- **Headers:** `Authorization: Bearer <token>`
- **Response (HTTP 200 OK):**
```json
{
  "resolved": true,
  "reason_code": "SUCCESS", // "SUCCESS" | "PLACE_NOT_FOUND" | "PROVIDER_UNAVAILABLE"
  "latitude": 12.9772,
  "longitude": 78.2045,
  "display_name": "Bangarapet, Kolar District, Karnataka, India",
  "village_or_town": "Bangarapet",
  "taluk": "Bangarapet",
  "district": "Kolar",
  "state": "Karnataka",
  "country": "India",
  "source": "nominatim" // "nominatim" | "cache" | "unresolved"
}
```
*Note: If lookup fails, returns HTTP 200 with `resolved: false`, original coordinates preserved, null place fields, and stable `reason_code` (`PLACE_NOT_FOUND` or `PROVIDER_UNAVAILABLE`).*

---

## 5. Security, Privacy & Consent Invariants

1. **Authentication Requirement:** All M3 endpoints require a valid M2 JWT Bearer token (`get_current_farmer`).
2. **Tenant Isolation:** `/farms/{farm_id}/weather` validates that `farm.farmer_id == current_farmer.id`. Cross-farmer access returns **HTTP 404 Not Found**.
3. **Mandatory Active Consent:** All three M3 endpoints (`/farms/{farm_id}/weather`, `/geo/search`, `/geo/reverse`) use `require_active_consent`. If `dpdp_consent == False`, requests are immediately rejected with **HTTP 403 Forbidden** before any external network calls are made.
4. **Third-Party Data Minimization:** No personal data (name, phone, farm name, crops, soil) is ever forwarded to Open-Meteo or Nominatim.
5. **No Open External Proxy:** Coordinates and queries are strictly validated, sanitizing strings and rejecting out-of-range inputs with **HTTP 422**.
6. **Error Masking:** Internal stack traces and raw upstream provider errors are never exposed in API responses.
7. **Statutory Realism Disclaimer:** Technical privacy controls represent development-stage DPDP Act 2023 scaffolding and do not claim full legal certification.

---

## 6. Testing Strategy

1. **Pytest Unit & Mocked Connector Suite:**
   - Mock all external HTTP requests using `respx` or `unittest.mock` (zero real network calls in tests).
   - Test Open-Meteo live parsing with nullable current fields.
   - Test fallback sequence: live $\rightarrow$ fresh cache ($\le 3\text{h}$) $\rightarrow$ stale cache ($> 3\text{h}$, $\le 24\text{h}$ with expired interval exclusion) $\rightarrow$ verified IMD district normals $\rightarrow$ Tier 4 manual assessment.
   - Test verified district normals resolution via polygon and centroid fallback; verify rejection/Tier 4 fallback for unverified districts.
   - Test Nominatim $\le 1$ req/sec rate limiter and search caching.
   - Test reverse geocoding resolution, failure reason codes, and non-blocking behavior.
   - Test tenant isolation (404 on cross-farmer access).
   - Test consent guard (403 on withdrawn consent, verifying zero outbound HTTP calls occur).
   - Test input validation (rejection of queries $>100$ characters and out-of-bounds coordinates with HTTP 422).
2. **Frontend Tests & Typechecking:**
   - Strict TypeScript check (`npx tsc -b`, exit code 0).
   - Production Vite bundle build (`npm run build`, exit code 0).
3. **Automated E2E Walkthrough Script (`verify_m3_e2e.py`):**
   - Automated script executing complete farmer journey: Login $\rightarrow$ Farm creation with place search $\rightarrow$ Weather inspection (Live & Cached) $\rightarrow$ Consent withdrawal block (403) $\rightarrow$ Consent restore $\rightarrow$ Teardown.

---

## 7. Explicit Out-of-Scope Features (Deferred to Future Milestones)

- ❌ **FAO-56 Irrigation Engine:** Water volume and runtime calculations based on $ET_0$ are deferred to **Milestone 4**.
- ❌ **Crop-Stage Disease & Risk Rules:** IMD AAS bulletin risk matrices and pest alerts are deferred to **Milestone 4**.
- ❌ **Computer Vision / Photo Upload:** Disease detection model integration is deferred to **Milestone 4**.
- ❌ **Spraying Recommendations:** Operational spraying advisories based on weather are deferred to **Milestone 4**.
- ❌ **Market Intelligence & Mandi Prices:** Agmarknet integration is deferred to **Phase P2**.
- ❌ **Telegram Bot Adapter:** Deferred to **Phase P2**.
- ❌ **PostgreSQL Migration & Production SMS Gateway:** Deferred to **Phase P4**.
- ❌ **Redis or Celery Infrastructure:** In-process caching and asyncio are maintained for M3.

---

## 8. Unresolved Decisions & External Data Dependencies

- **Resolved Decisions:** All 12 clarification areas have been addressed with zero open policy or contract questions.
- **External Data Verification Dependency for Planning:**
  - In Task 1 of the implementation plan, the curated `district_normals.json` must be seeded using verified historical tables from published IMD documents (e.g. *IMD Climatological Normals of District Stations in India*, 1981–2010), including exact source citations and curation dates.
  - Initial curated district coverage will target pilot Karnataka agricultural districts (e.g. Kolar, Bengaluru Rural, Mandya) with verified published values. Any district lacking published IMD tables will fall through cleanly to Tier 4 (`unavailable`).
