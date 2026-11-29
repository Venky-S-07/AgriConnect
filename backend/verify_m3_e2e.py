"""AgriConnect — Milestone 3, Phase 5: End-to-End Verification Suite.

Exercises the complete M1–M3 application flow using:
  - An isolated temporary SQLite database (never touches dev DB)
  - Mocked Open-Meteo and Nominatim HTTP responses (no live external calls)
  - FastAPI TestClient for deterministic, in-process HTTP verification

Workflows verified (25 scenarios):
  1.  Backend health endpoint
  2.  Farmer signup with mock OTP (dev-login)
  3.  JWT authentication (token validation)
  4.  Farmer profile retrieval (/auth/me)
  5.  Consent validation (unauthenticated 401)
  6.  Farm creation (/farms)
  7.  Farm retrieval and ownership (/farms/{id})
  8.  Crop catalog retrieval (/crops/catalog)
  9.  Active crop assignment (/farms/{id}/crops)
  10. Weather endpoint — mocked live response (/farms/{id}/weather)
  11. Weather endpoint — fresh-cache response
  12. Weather endpoint — stale-cache response
  13. Weather endpoint — provider failure, no normals (unavailable)
  14. Weather endpoint — historical normals (mocked)
  15. Forward geocoding — success (/geo/search)
  16. Forward geocoding — no-match (empty list)
  17. Reverse geocoding — success (/geo/reverse)
  18. Reverse geocoding — provider failure (non-blocking 200)
  19. Cross-farmer access rejection (404)
  20. Consent withdrawal (PATCH /auth/consent)
  21. Zero provider calls after consent withdrawal (403 guard)
  22. Consent re-enable (PATCH /auth/consent)
  23. Successful M3 access restored after re-enable
  24. Existing farm records preserved after withdrawal and re-enable
  25. Existing M1/M2 endpoints remain operational (health, farms, crops)

Exit codes:
  0  — all checks passed
  1  — one or more checks failed
"""

import os
import sys
import tempfile
import time
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from unittest.mock import AsyncMock, MagicMock, patch

# ---------------------------------------------------------------------------
# Point SQLite at a fresh temp database before importing app modules
# ---------------------------------------------------------------------------
_TMP_DB = tempfile.NamedTemporaryFile(suffix=".e2e.db", delete=False)
_TMP_DB_PATH = _TMP_DB.name
_TMP_DB.close()

os.environ["DATABASE_URL"] = f"sqlite:///{_TMP_DB_PATH}"
os.environ.setdefault("SECRET_KEY", "agriconnect_super_secret_dev_key_milestone_2_minimum_32_characters_2026")

# ---------------------------------------------------------------------------
# App imports (after env is set)
# ---------------------------------------------------------------------------
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
from app.main import app

# ---------------------------------------------------------------------------
# Isolated test database setup
# ---------------------------------------------------------------------------
_test_engine = create_engine(
    f"sqlite:///{_TMP_DB_PATH}",
    connect_args={"check_same_thread": False},
)
_TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=_test_engine)

from sqlalchemy import event as _sa_event
@_sa_event.listens_for(_test_engine, "connect")
def _set_fk(conn, _):
    conn.execute("PRAGMA foreign_keys=ON")

Base.metadata.create_all(bind=_test_engine)

def _override_get_db():
    db = _TestSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = _override_get_db
client = TestClient(app, raise_server_exceptions=False)

# ---------------------------------------------------------------------------
# Mock payloads
# ---------------------------------------------------------------------------
_NOW_UTC = datetime.now(timezone.utc)

MOCK_WEATHER_PAYLOAD: Dict[str, Any] = {
    "latitude": 13.13,
    "longitude": 78.13,
    "timezone": "Asia/Kolkata",
    "current": {
        "time": _NOW_UTC.strftime("%Y-%m-%dT%H:%M"),
        "temperature_2m": 27.5,
        "relative_humidity_2m": 60.0,
        "precipitation": 0.0,
        "weather_code": 1,
        "wind_speed_10m": 12.0,
        "wind_direction_10m": 150.0,
    },
    "hourly": {
        "time": [(_NOW_UTC + timedelta(hours=h)).strftime("%Y-%m-%dT%H:00") for h in range(24)],
        "temperature_2m": [25.0 + (h % 5) for h in range(24)],
        "precipitation": [0.0] * 24,
        "precipitation_probability": [10] * 24,
        "wind_speed_10m": [10.0] * 24,
        "weather_code": [1] * 24,
        "solar_radiation": [200.0] * 24,
        "dew_point_2m": [15.0] * 24,
    },
    "daily": {
        "time": [(_NOW_UTC + timedelta(days=d)).strftime("%Y-%m-%d") for d in range(7)],
        "temperature_2m_max": [29.0] * 7,
        "temperature_2m_min": [18.0] * 7,
        "precipitation_sum": [0.0] * 7,
        "precipitation_probability_max": [15] * 7,
        "weather_code": [1] * 7,
    },
}

MOCK_NOMINATIM_SEARCH: List[Dict] = [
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

MOCK_NOMINATIM_REVERSE: Dict = {
    "place_id": 654321,
    "display_name": "Bangarapet Town, Kolar, Karnataka, India",
    "address": {
        "town": "Bangarapet",
        "county": "Bangarapet",
        "state_district": "Kolar",
        "state": "Karnataka",
        "country": "India",
    },
}

def _make_mock_client(payload_or_exc, is_weather: bool = True):
    mock_resp = None
    exc = None
    if isinstance(payload_or_exc, Exception) or (isinstance(payload_or_exc, type) and issubclass(payload_or_exc, Exception)):
        exc = payload_or_exc
    else:
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = payload_or_exc
        mock_resp.raise_for_status = MagicMock()

    async def _fake_get(*args, **kwargs):
        if exc is not None:
            if isinstance(exc, type):
                raise exc("Simulated error")
            raise exc
        return mock_resp

    mock_inst = MagicMock()
    mock_inst.get = AsyncMock(side_effect=_fake_get)

    @asynccontextmanager
    async def _fake_ctx(*args, **kwargs):
        yield mock_inst

    target = "app.clients.open_meteo.httpx.AsyncClient" if is_weather else "app.clients.nominatim.httpx.AsyncClient"
    return patch(target, MagicMock(side_effect=_fake_ctx))


# ---------------------------------------------------------------------------
# Test harness
# ---------------------------------------------------------------------------
_PASSED: List[str] = []
_FAILED: List[str] = []

def _check(name: str, condition: bool, detail: str = "") -> bool:
    if condition:
        _PASSED.append(name)
        print(f"  ✓ {name}")
    else:
        _FAILED.append(name)
        print(f"  ✗ {name}{': ' + detail if detail else ''}")
    return condition

def _header(title: str) -> None:
    print(f"\n{'─' * 60}")
    print(f"  {title}")
    print(f"{'─' * 60}")

_state: Dict[str, Any] = {}


# ---------------------------------------------------------------------------
# Scenario implementations
# ---------------------------------------------------------------------------

def scenario_01_health():
    _header("Scenario 01 — Backend health endpoint")
    r = client.get("/api/v1/health")
    _check("Health endpoint returns 200", r.status_code == 200)
    body = r.json()
    _check("Health status is ok", body.get("status") == "ok")


def scenario_02_farmer_signup():
    _header("Scenario 02 — Farmer signup via dev-login")
    r = client.post(
        "/api/v1/auth/dev-login",
        json={
            "phone_number": "9800000001",
            "otp": "123456",
            "full_name": "E2E Test Farmer",
            "preferred_lang": "kn",
            "dpdp_consent": True,
            "image_training_consent": False,
        },
    )
    _check("Signup returns 200", r.status_code == 200, f"got {r.status_code}: {r.text[:200]}")
    if r.status_code == 200:
        body = r.json()
        token = body.get("access_token")
        _check("Access token returned", bool(token))
        _state["token"] = token
        _state["auth_headers"] = {"Authorization": f"Bearer {token}"}
        farmer = body.get("farmer", {})
        _state["farmer_id"] = farmer.get("id")
        _state["phone"] = "9800000001"


def scenario_03_jwt_auth():
    _header("Scenario 03 — JWT authentication verification")
    _check("Token is non-empty string", bool(_state.get("token")))
    # Verify unauthorized request without header returns 401
    r = client.get("/api/v1/auth/me")
    _check("Missing token returns 401", r.status_code == 401)


def scenario_04_profile():
    _header("Scenario 04 — Farmer profile retrieval")
    if not _state.get("auth_headers"):
        _check("Profile (skipped)", False)
        return
    r = client.get("/api/v1/auth/me", headers=_state["auth_headers"])
    _check("Profile returns 200", r.status_code == 200, f"got {r.status_code}")
    if r.status_code == 200:
        body = r.json()
        _check("Phone matches", body.get("phone_number") == _state["phone"])
        _check("General consent is True", body.get("dpdp_consent") is True)
        _check("Full name matches", body.get("full_name") == "E2E Test Farmer")


def scenario_05_consent_validation():
    _header("Scenario 05 — Consent validation on M3 services")
    # Unauthenticated request
    r = client.get("/api/v1/geo/search?q=Kolar")
    _check("Unauthenticated geo search returns 401", r.status_code == 401)


def scenario_06_farm_creation():
    _header("Scenario 06 — Farm creation")
    if not _state.get("auth_headers"):
        _check("Farm creation (skipped)", False)
        return
    r = client.post(
        "/api/v1/farms",
        json={
            "name": "E2E Test Parcel",
            "latitude": 13.1332,
            "longitude": 78.1254,
            "area_acres": 3.5,
            "water_source": "Borewell",
            "water_availability": "Adequate",
            "irrigation_type": "Drip",
            "soil_type": "Red Soil",
        },
        headers=_state["auth_headers"],
    )
    _check("Farm creation returns 201", r.status_code == 201, f"got {r.status_code}: {r.text[:200]}")
    if r.status_code == 201:
        farm = r.json()
        _state["farm_id"] = farm.get("id")
        _check("Farm ID assigned", bool(_state.get("farm_id")))


def scenario_07_farm_retrieval():
    _header("Scenario 07 — Farm retrieval and ownership")
    farm_id = _state.get("farm_id")
    if not farm_id:
        _check("Farm retrieval (skipped)", False)
        return
    r = client.get(f"/api/v1/farms/{farm_id}", headers=_state["auth_headers"])
    _check("Farm retrieval returns 200", r.status_code == 200, f"got {r.status_code}")
    if r.status_code == 200:
        body = r.json()
        _check("Farm name correct", body.get("name") == "E2E Test Parcel")
        _check("Coordinates preserved", abs(body.get("latitude", 0) - 13.1332) < 0.001)


def scenario_08_crop_catalog():
    _header("Scenario 08 — Crop catalog retrieval")
    r = client.get("/api/v1/crops/catalog", headers=_state.get("auth_headers", {}))
    _check("Crop catalog returns 200", r.status_code == 200, f"got {r.status_code}")
    if r.status_code == 200:
        crops = r.json()
        _check("Catalog contains crops", isinstance(crops, list) and len(crops) > 0)


def scenario_09_crop_assignment():
    _header("Scenario 09 — Active crop assignment")
    farm_id = _state.get("farm_id")
    if not farm_id:
        _check("Crop assignment (skipped)", False)
        return
    r = client.post(
        f"/api/v1/farms/{farm_id}/crops",
        json={
            "crop_id": "tomato",
            "sowing_date": str(date.today()),
            "current_stage": "FLOWERING",
        },
        headers=_state["auth_headers"],
    )
    _check("Crop assignment returns 201", r.status_code == 201, f"got {r.status_code}: {r.text[:200]}")


def scenario_10_weather_live():
    _header("Scenario 10 — Weather endpoint: mocked live response")
    farm_id = _state.get("farm_id")
    if not farm_id:
        _check("Weather live (skipped)", False)
        return

    with _make_mock_client(MOCK_WEATHER_PAYLOAD, is_weather=True):
        r = client.get(f"/api/v1/farms/{farm_id}/weather", headers=_state["auth_headers"])

    _check("Weather live returns 200", r.status_code == 200, f"got {r.status_code}: {r.text[:200]}")
    if r.status_code == 200:
        body = r.json()
        _check("Provenance is 'live'", body["provenance"]["data_source"] == "live")
        _check("Current conditions present", body.get("current") is not None)
        _check("Current temp is 27.5 C", body.get("current", {}).get("temperature_c") == 27.5)
        _check("7 daily forecast items", len(body.get("forecast", {}).get("daily", [])) == 7)
        _check("8 hourly forecast slices", len(body.get("forecast", {}).get("hourly_24h", [])) == 8)
        _check("Active crop context present", body.get("active_crop", {}).get("crop_id") == "tomato")


def scenario_11_weather_fresh_cache():
    _header("Scenario 11 — Weather endpoint: fresh-cache response")
    farm_id = _state.get("farm_id")
    if not farm_id:
        _check("Weather fresh-cache (skipped)", False)
        return

    from app.clients.open_meteo import open_meteo_client
    cache_key = (round(13.1332, 3), round(78.1254, 3))
    open_meteo_client._cache[cache_key] = {
        "fetched_at_utc": datetime.now(timezone.utc) - timedelta(seconds=5400),
        "raw_data": MOCK_WEATHER_PAYLOAD,
    }

    import httpx
    with _make_mock_client(httpx.ConnectTimeout("Offline"), is_weather=True):
        r = client.get(f"/api/v1/farms/{farm_id}/weather", headers=_state["auth_headers"])

    _check("Weather fresh-cache returns 200", r.status_code == 200, f"got {r.status_code}")
    if r.status_code == 200:
        body = r.json()
        _check("Provenance is 'fresh_cache'", body["provenance"]["data_source"] == "fresh_cache")
        _check("is_stale is False", body["provenance"]["is_stale"] is False)


def scenario_12_weather_stale_cache():
    _header("Scenario 12 — Weather endpoint: stale-cache response")
    farm_id = _state.get("farm_id")
    if not farm_id:
        _check("Weather stale-cache (skipped)", False)
        return

    from app.clients.open_meteo import open_meteo_client
    cache_key = (round(13.1332, 3), round(78.1254, 3))
    open_meteo_client._cache[cache_key] = {
        "fetched_at_utc": datetime.now(timezone.utc) - timedelta(hours=5),
        "raw_data": MOCK_WEATHER_PAYLOAD,
    }

    import httpx
    with _make_mock_client(httpx.ConnectTimeout("Offline"), is_weather=True):
        r = client.get(f"/api/v1/farms/{farm_id}/weather", headers=_state["auth_headers"])

    _check("Weather stale-cache returns 200", r.status_code == 200, f"got {r.status_code}")
    if r.status_code == 200:
        body = r.json()
        _check("Provenance is 'stale_cache'", body["provenance"]["data_source"] == "stale_cache")
        _check("is_stale is True", body["provenance"]["is_stale"] is True)
        _check("warning_code is STALE_DATA_WARNING", body["provenance"]["warning_code"] == "STALE_DATA_WARNING")


def scenario_13_weather_unavailable():
    _header("Scenario 13 — Weather endpoint: provider failure, no cache, no normals → unavailable")
    farm_id = _state.get("farm_id")
    if not farm_id:
        _check("Weather unavailable (skipped)", False)
        return

    from app.clients.open_meteo import open_meteo_client
    open_meteo_client._cache.clear()

    import httpx
    with _make_mock_client(httpx.ConnectTimeout("Offline"), is_weather=True):
        r = client.get(f"/api/v1/farms/{farm_id}/weather", headers=_state["auth_headers"])

    _check("Weather unavailable returns 200", r.status_code == 200, f"got {r.status_code}")
    if r.status_code == 200:
        body = r.json()
        _check("Provenance is 'unavailable'", body["provenance"]["data_source"] == "unavailable")
        _check("current is None", body.get("current") is None)
        _check("forecast is None", body.get("forecast") is None)
        _check("manual_assessment present", body.get("manual_assessment") is not None)


def scenario_14_weather_normals():
    _header("Scenario 14 — Weather endpoint: historical normals (mocked)")
    farm_id = _state.get("farm_id")
    if not farm_id:
        _check("Weather normals (skipped)", False)
        return

    from app.clients.open_meteo import open_meteo_client
    from app.schemas.weather import DistrictNormalItem
    open_meteo_client._cache.clear()

    mock_normal = DistrictNormalItem(
        district_id="kolar",
        district_name_en="Kolar",
        district_name_kn="ಕೋಲಾರ",
        month=_NOW_UTC.month,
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

    import httpx
    with _make_mock_client(httpx.ConnectTimeout("Offline"), is_weather=True), \
         patch("app.clients.open_meteo.resolve_district_normals", return_value=mock_normal):
        r = client.get(f"/api/v1/farms/{farm_id}/weather", headers=_state["auth_headers"])

    _check("Weather normals returns 200", r.status_code == 200, f"got {r.status_code}")
    if r.status_code == 200:
        body = r.json()
        _check("Provenance is 'climatological_normals'", body["provenance"]["data_source"] == "climatological_normals")
        _check("current is strictly None", body.get("current") is None)
        _check("forecast is strictly None", body.get("forecast") is None)
        _check("district_id is kolar", body.get("climatological_normals", {}).get("district_id") == "kolar")


def scenario_15_geo_forward_success():
    _header("Scenario 15 — Forward geocoding: success")
    with _make_mock_client(MOCK_NOMINATIM_SEARCH, is_weather=False):
        r = client.get("/api/v1/geo/search?q=Bangarapet", headers=_state["auth_headers"])

    _check("Forward geo returns 200", r.status_code == 200, f"got {r.status_code}: {r.text[:200]}")
    if r.status_code == 200:
        body = r.json()
        _check("count >= 1", body.get("count", 0) >= 1)
        _check("count == len(results)", body.get("count") == len(body.get("results", [])))
        first = (body.get("results") or [{}])[0]
        _check("Result has latitude", "latitude" in first)
        _check("Result district is Kolar", first.get("district") == "Kolar")


def scenario_16_geo_forward_no_match():
    _header("Scenario 16 — Forward geocoding: no-match returns 200 empty")
    with _make_mock_client([], is_weather=False):
        r = client.get("/api/v1/geo/search?q=NoSuchPlaceXYZQQQ", headers=_state["auth_headers"])

    _check("No-match returns 200", r.status_code == 200, f"got {r.status_code}")
    if r.status_code == 200:
        body = r.json()
        _check("count is 0", body.get("count") == 0)
        _check("results is empty list", body.get("results") == [])


def scenario_17_geo_reverse_success():
    _header("Scenario 17 — Reverse geocoding: success")
    with _make_mock_client(MOCK_NOMINATIM_REVERSE, is_weather=False):
        r = client.get("/api/v1/geo/reverse?lat=12.9772&lon=78.2045", headers=_state["auth_headers"])

    _check("Reverse geo returns 200", r.status_code == 200, f"got {r.status_code}: {r.text[:200]}")
    if r.status_code == 200:
        body = r.json()
        _check("resolved is True", body.get("resolved") is True)
        _check("reason_code is SUCCESS", body.get("reason_code") == "SUCCESS")
        _check("Coordinates preserved", abs(body.get("latitude", 0) - 12.9772) < 0.0001)


def scenario_18_geo_reverse_provider_failure():
    _header("Scenario 18 — Reverse geocoding: provider failure (non-blocking 200)")
    from app.clients.nominatim import nominatim_client
    nominatim_client.clear_cache()

    import httpx
    with _make_mock_client(httpx.ConnectError("Offline"), is_weather=False):
        r = client.get("/api/v1/geo/reverse?lat=13.1111&lon=78.1111", headers=_state["auth_headers"])

    _check("Reverse failure returns 200", r.status_code == 200, f"got {r.status_code}")
    if r.status_code == 200:
        body = r.json()
        _check("resolved is False", body.get("resolved") is False)
        _check("reason_code is PROVIDER_UNAVAILABLE", body.get("reason_code") == "PROVIDER_UNAVAILABLE")
        _check("Original lat preserved", abs(body.get("latitude", 0) - 13.1111) < 0.0001)


def scenario_19_cross_farmer_access():
    _header("Scenario 19 — Cross-farmer access rejection (404)")
    farm_id = _state.get("farm_id")
    if not farm_id:
        _check("Cross-farmer (skipped)", False)
        return

    # Sign up a second farmer
    r2 = client.post(
        "/api/v1/auth/dev-login",
        json={
            "phone_number": "9800000002",
            "otp": "123456",
            "full_name": "E2E Farmer Two",
            "preferred_lang": "en",
            "dpdp_consent": True,
        },
    )
    if r2.status_code != 200:
        _check("Farmer 2 signup failed", False, f"{r2.status_code}")
        return

    token2 = r2.json()["access_token"]
    headers2 = {"Authorization": f"Bearer {token2}"}

    r_cross = client.get(f"/api/v1/farms/{farm_id}/weather", headers=headers2)
    _check("Cross-farmer weather access returns 404", r_cross.status_code == 404, f"got {r_cross.status_code}")


def scenario_20_consent_withdrawal():
    _header("Scenario 20 — Consent withdrawal")
    r = client.patch(
        "/api/v1/auth/consent",
        json={"dpdp_consent": False},
        headers=_state["auth_headers"],
    )
    _check("Consent withdrawal returns 200", r.status_code == 200, f"got {r.status_code}: {r.text[:200]}")
    if r.status_code == 200:
        body = r.json()
        _check("dpdp_consent is False", body.get("dpdp_consent") is False)


def scenario_21_zero_provider_calls_post_withdrawal():
    _header("Scenario 21 — Zero provider calls after consent withdrawal (403 block)")
    farm_id = _state.get("farm_id")
    if not farm_id:
        _check("Zero provider (skipped)", False)
        return

    call_count = 0
    def _counted_mock():
        nonlocal call_count
        async def _fake(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            return MagicMock()
        inst = MagicMock()
        inst.get = AsyncMock(side_effect=_fake)
        @asynccontextmanager
        async def _ctx(*args, **kwargs):
            yield inst
        return patch("app.clients.open_meteo.httpx.AsyncClient", MagicMock(side_effect=_ctx))

    with _counted_mock():
        r_weather = client.get(f"/api/v1/farms/{farm_id}/weather", headers=_state["auth_headers"])
        r_geo = client.get("/api/v1/geo/search?q=Kolar", headers=_state["auth_headers"])

    _check("Weather blocked with 403", r_weather.status_code == 403, f"got {r_weather.status_code}")
    _check("Geo search blocked with 403", r_geo.status_code == 403, f"got {r_geo.status_code}")
    _check("Zero external provider calls made", call_count == 0, f"got {call_count} calls")


def scenario_22_consent_re_enable():
    _header("Scenario 22 — Consent re-enable")
    r = client.patch(
        "/api/v1/auth/consent",
        json={"dpdp_consent": True},
        headers=_state["auth_headers"],
    )
    _check("Consent re-enable returns 200", r.status_code == 200, f"got {r.status_code}: {r.text[:200]}")
    if r.status_code == 200:
        body = r.json()
        _check("dpdp_consent restored to True", body.get("dpdp_consent") is True)


def scenario_23_access_restored_after_re_enable():
    _header("Scenario 23 — M3 access restored after re-enable")
    farm_id = _state.get("farm_id")
    if not farm_id:
        _check("Access restored (skipped)", False)
        return

    with _make_mock_client(MOCK_WEATHER_PAYLOAD, is_weather=True):
        r = client.get(f"/api/v1/farms/{farm_id}/weather", headers=_state["auth_headers"])

    _check("Weather returns 200 after consent re-enabled", r.status_code == 200, f"got {r.status_code}")


def scenario_24_farm_records_preserved():
    _header("Scenario 24 — Farm records preserved after withdrawal and re-enable")
    farm_id = _state.get("farm_id")
    if not farm_id:
        _check("Farm records (skipped)", False)
        return
    r = client.get(f"/api/v1/farms/{farm_id}", headers=_state["auth_headers"])
    _check("Farm record intact (returns 200)", r.status_code == 200, f"got {r.status_code}")
    if r.status_code == 200:
        body = r.json()
        _check("Farm parcel name unchanged", body.get("name") == "E2E Test Parcel")


def scenario_25_m1_m2_endpoints_operational():
    _header("Scenario 25 — Existing M1/M2 endpoints remain operational")
    r_health = client.get("/api/v1/health")
    _check("Health check returns 200", r_health.status_code == 200)

    r_farms = client.get("/api/v1/farms", headers=_state["auth_headers"])
    _check("Farms list returns 200", r_farms.status_code == 200, f"got {r_farms.status_code}")
    if r_farms.status_code == 200:
        _check("At least 1 farm returned", len(r_farms.json()) >= 1)

    r_crops = client.get("/api/v1/crops/catalog", headers=_state.get("auth_headers", {}))
    _check("Crop catalog returns 200", r_crops.status_code == 200, f"got {r_crops.status_code}")


# ---------------------------------------------------------------------------
# Main runner
# ---------------------------------------------------------------------------
def run_all():
    print("\n" + "=" * 60)
    print("  AgriConnect M3 — End-to-End Verification Suite")
    print("  Isolated DB:", _TMP_DB_PATH)
    print("=" * 60)

    scenarios = [
        scenario_01_health,
        scenario_02_farmer_signup,
        scenario_03_jwt_auth,
        scenario_04_profile,
        scenario_05_consent_validation,
        scenario_06_farm_creation,
        scenario_07_farm_retrieval,
        scenario_08_crop_catalog,
        scenario_09_crop_assignment,
        scenario_10_weather_live,
        scenario_11_weather_fresh_cache,
        scenario_12_weather_stale_cache,
        scenario_13_weather_unavailable,
        scenario_14_weather_normals,
        scenario_15_geo_forward_success,
        scenario_16_geo_forward_no_match,
        scenario_17_geo_reverse_success,
        scenario_18_geo_reverse_provider_failure,
        scenario_19_cross_farmer_access,
        scenario_20_consent_withdrawal,
        scenario_21_zero_provider_calls_post_withdrawal,
        scenario_22_consent_re_enable,
        scenario_23_access_restored_after_re_enable,
        scenario_24_farm_records_preserved,
        scenario_25_m1_m2_endpoints_operational,
    ]

    for s in scenarios:
        try:
            s()
        except Exception as exc:
            name = s.__name__.replace("scenario_", "Scenario ").replace("_", " ")
            _FAILED.append(name)
            print(f"  ✗ {name}: EXCEPTION — {exc}")

    total = len(_PASSED) + len(_FAILED)
    print("\n" + "=" * 60)
    print(f"  RESULTS: {len(_PASSED)}/{total} checks passed")
    if _FAILED:
        print(f"\n  FAILED checks ({len(_FAILED)}):")
        for f in _FAILED:
            print(f"    • {f}")
    else:
        print("\n  ALL 25 END-TO-END SCENARIOS PASSED CLEANLY.")
    print("=" * 60 + "\n")

    try:
        os.unlink(_TMP_DB_PATH)
    except Exception:
        pass

    return 0 if not _FAILED else 1


if __name__ == "__main__":
    sys.exit(run_all())
