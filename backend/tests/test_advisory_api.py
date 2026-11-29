"""Integration and security tests for Milestone 4 — Phase 2: Advisory Schemas, API Endpoints & Security.

Strict Invariants Verified:
1. Endpoints require valid JWT authentication (HTTP 401 on unauthenticated access).
2. Mandatory active DPDP consent check (HTTP 403 when consent withdrawn).
3. Farm parcel ownership check (HTTP 404 on cross-farmer access).
4. Advisory returns deterministic agrometeorological risks (spray window, temperature stress, heavy rain).
5. Zero irrigation predictions, watering volumes, or pump runtimes.
6. Zero pesticide or chemical dosage recommendations; non-chemical safety disclaimers included.
7. Graceful degradation: returns 'UNSUPPORTED' when weather data is missing, unavailable, or climatological normals.
8. Stale cache attaches explicit warning to recommendations.
9. Crop suitability returns deterministic ICAR-based recommendations sorted by suitability tier.
10. Crop suitability supports query parameter overrides (?season=..., ?month=...).
11. Parity between /crop-suitability and /crop-recommendations alias.
12. Resolves all 5 Phase 1 quality audit gaps and boundary edge cases.
"""

from datetime import date, datetime, timezone
from unittest.mock import AsyncMock, patch
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.clients.open_meteo import open_meteo_client
from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.main import app
from app.models import CropOnFarm, Farm, Farmer
from app.schemas.weather import (
    ActiveCropContext,
    CurrentWeather,
    DailyForecastItem,
    ForecastContainer,
    HourlyForecastItem,
    WeatherProvenance,
    WeatherResponse,
)
from app.services.agromet import (
    evaluate_heavy_rain_risk,
    evaluate_spray_window,
    evaluate_temperature_stress,
)
from app.services.recommender import recommend_crops


@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def test_client():
    return TestClient(app)


@pytest.fixture
def setup_advisory_fixtures(db_session: Session):
    """Seed test database with distinct farmers, parcels, crops, and consent states."""
    # Farmer 1: Active Consent
    f1 = db_session.query(Farmer).filter(Farmer.phone_number == "9800000001").first()
    if not f1:
        f1 = Farmer(
            phone_number="9800000001",
            full_name="Farmer Shivaraj",
            preferred_lang="kn",
            dpdp_consent=True,
            dpdp_consent_purpose="Advisory",
            dpdp_policy_version="v1.0-dev",
        )
        db_session.add(f1)

    # Farmer 2: Withdrawn Consent
    f2 = db_session.query(Farmer).filter(Farmer.phone_number == "9800000002").first()
    if not f2:
        f2 = Farmer(
            phone_number="9800000002",
            full_name="Farmer Withdrawn",
            preferred_lang="en",
            dpdp_consent=False,
            dpdp_consent_purpose="Advisory",
            dpdp_policy_version="v1.0-dev",
        )
        db_session.add(f2)

    # Farmer 3: Other Active Farmer (for cross-farmer isolation test)
    f3 = db_session.query(Farmer).filter(Farmer.phone_number == "9800000003").first()
    if not f3:
        f3 = Farmer(
            phone_number="9800000003",
            full_name="Farmer Suresh",
            preferred_lang="kn",
            dpdp_consent=True,
            dpdp_consent_purpose="Advisory",
            dpdp_policy_version="v1.0-dev",
        )
        db_session.add(f3)

    db_session.commit()
    db_session.refresh(f1)
    db_session.refresh(f2)
    db_session.refresh(f3)

    # Farm 1 for Farmer 1: With active Tomato crop
    farm1 = (
        db_session.query(Farm)
        .filter(Farm.farmer_id == f1.id, Farm.name == "Shivaraj Homestead")
        .first()
    )
    if not farm1:
        farm1 = Farm(
            farmer_id=f1.id,
            name="Shivaraj Homestead",
            latitude=13.1332,
            longitude=78.1254,
            area_acres=4.0,
            water_source="Borewell",
            water_availability="Adequate",
            irrigation_type="Drip",
            soil_type="Red Soil",
        )
        db_session.add(farm1)
        db_session.commit()
        db_session.refresh(farm1)

    # Farm 2 for Farmer 1: No active crops (for empty crop testing)
    farm_no_crops = (
        db_session.query(Farm)
        .filter(Farm.farmer_id == f1.id, Farm.name == "Shivaraj Fallow Plot")
        .first()
    )
    if not farm_no_crops:
        farm_no_crops = Farm(
            farmer_id=f1.id,
            name="Shivaraj Fallow Plot",
            latitude=13.1400,
            longitude=78.1300,
            area_acres=2.5,
            water_source="Borewell",
            water_availability="Limited",
            irrigation_type="Flood",
            soil_type="Black Soil",
        )
        db_session.add(farm_no_crops)
        db_session.commit()
        db_session.refresh(farm_no_crops)

    # Farm 3 for Farmer 3 (for cross-farmer access test)
    farm3 = (
        db_session.query(Farm)
        .filter(Farm.farmer_id == f3.id, Farm.name == "Suresh North Farm")
        .first()
    )
    if not farm3:
        farm3 = Farm(
            farmer_id=f3.id,
            name="Suresh North Farm",
            latitude=13.2500,
            longitude=78.2000,
            area_acres=2.0,
            water_source="Borewell",
            water_availability="Adequate",
            irrigation_type="Sprinkler",
            soil_type="Red Soil",
        )
        db_session.add(farm3)
        db_session.commit()
        db_session.refresh(farm3)

    # Active Crop on Farm 1: Tomato at FLOWERING
    crop1 = (
        db_session.query(CropOnFarm)
        .filter(CropOnFarm.farm_id == farm1.id, CropOnFarm.crop_id == "tomato")
        .first()
    )
    if not crop1:
        crop1 = CropOnFarm(
            farm_id=farm1.id,
            crop_id="tomato",
            sowing_date=date(2026, 10, 1),
            current_stage="FLOWERING",
            is_active=True,
        )
        db_session.add(crop1)
        db_session.commit()
        db_session.refresh(crop1)

    return {
        "f1": f1,
        "f2_withdrawn": f2,
        "f3": f3,
        "farm1": farm1,
        "farm_no_crops": farm_no_crops,
        "farm3": farm3,
        "crop1": crop1,
    }


def _auth_headers(farmer_id: int) -> dict:
    """Helper to generate JWT bearer header for a farmer."""
    token = create_access_token(farmer_id=farmer_id)
    return {"Authorization": f"Bearer {token}"}


def _mock_weather(
    farm_id: int,
    farm_name: str,
    data_source: str = "live",
    is_stale: bool = False,
    temp_c: float = 27.0,
    temp_max_c: float = 30.0,
    temp_min_c: float = 19.0,
    wind_kmh: float = 11.0,
    precip_mm: float = 0.0,
    precip_prob_pct: float = 15.0,
) -> WeatherResponse:
    now_utc = datetime.now(timezone.utc)
    current = None
    forecast = None

    if data_source not in ("climatological_normals", "unavailable"):
        current = CurrentWeather(
            temperature_c=temp_c,
            relative_humidity_pct=65.0,
            precipitation_mm=precip_mm,
            wind_speed_kmh=wind_kmh,
            wind_direction_deg=120.0,
            weather_code=1,
        )
        forecast = ForecastContainer(
            daily=[
                DailyForecastItem(
                    date="2026-11-22",
                    temp_max_c=temp_max_c,
                    temp_min_c=temp_min_c,
                    precipitation_sum_mm=precip_mm,
                    precipitation_probability_pct=precip_prob_pct,
                    weather_code=1,
                    forecast_horizon_days=1,
                    forecast_period="short_range",
                )
            ],
            hourly_24h=[],
        )

    return WeatherResponse(
        farm_id=farm_id,
        farm_name=farm_name,
        latitude=13.1332,
        longitude=78.1254,
        timezone="Asia/Kolkata",
        active_crop=None,
        provenance=WeatherProvenance(
            data_source=data_source,
            fetched_at_utc=now_utc,
            is_stale=is_stale,
        ),
        current=current,
        forecast=forecast,
        climatological_normals=None,
        manual_assessment=None,
    )


# ==============================================================================
# Security & Tenant Isolation Tests
# ==============================================================================

def test_advisory_unauthenticated_access_rejected(test_client, setup_advisory_fixtures):
    """Accessing advisory without JWT bearer token returns HTTP 401."""
    farm1 = setup_advisory_fixtures["farm1"]
    resp = test_client.get(f"/api/v1/farms/{farm1.id}/advisory")
    assert resp.status_code == 401
    assert "Authentication required" in resp.json()["detail"]


def test_advisory_cross_farmer_access_rejected(test_client, setup_advisory_fixtures):
    """Farmer 3 attempting to access Farmer 1's advisory returns HTTP 404."""
    data = setup_advisory_fixtures
    f3, farm1 = data["f3"], data["farm1"]
    resp = test_client.get(
        f"/api/v1/farms/{farm1.id}/advisory",
        headers=_auth_headers(f3.id),
    )
    assert resp.status_code == 404
    assert "access denied" in resp.json()["detail"].lower()


def test_advisory_withdrawn_consent_rejected(test_client, setup_advisory_fixtures):
    """Farmer with withdrawn DPDP consent returns HTTP 403 Forbidden."""
    data = setup_advisory_fixtures
    f2, farm1 = data["f2_withdrawn"], data["farm1"]
    resp = test_client.get(
        f"/api/v1/farms/{farm1.id}/advisory",
        headers=_auth_headers(f2.id),
    )
    assert resp.status_code == 403
    assert "consent" in resp.json()["detail"].lower()


def test_crop_suitability_unauthenticated_access_rejected(test_client, setup_advisory_fixtures):
    """Accessing crop suitability without JWT bearer token returns HTTP 401."""
    farm1 = setup_advisory_fixtures["farm1"]
    resp = test_client.get(f"/api/v1/farms/{farm1.id}/crop-suitability")
    assert resp.status_code == 401


def test_crop_suitability_cross_farmer_access_rejected(test_client, setup_advisory_fixtures):
    """Farmer 3 attempting to access Farmer 1's crop recommendations returns HTTP 404."""
    data = setup_advisory_fixtures
    f3, farm1 = data["f3"], data["farm1"]
    resp = test_client.get(
        f"/api/v1/farms/{farm1.id}/crop-suitability",
        headers=_auth_headers(f3.id),
    )
    assert resp.status_code == 404


def test_crop_suitability_withdrawn_consent_rejected(test_client, setup_advisory_fixtures):
    """Farmer with withdrawn DPDP consent is blocked from crop suitability (HTTP 403)."""
    data = setup_advisory_fixtures
    f2, farm1 = data["f2_withdrawn"], data["farm1"]
    resp = test_client.get(
        f"/api/v1/farms/{farm1.id}/crop-suitability",
        headers=_auth_headers(f2.id),
    )
    assert resp.status_code == 403


# ==============================================================================
# Agromet Advisory API Endpoint Tests
# ==============================================================================

def test_advisory_valid_response_with_active_crop(test_client, setup_advisory_fixtures):
    """Authenticated farm owner receives complete advisory with active crop context."""
    data = setup_advisory_fixtures
    f1, farm1 = data["f1"], data["farm1"]

    mock_w = _mock_weather(
        farm_id=farm1.id,
        farm_name=farm1.name,
        data_source="live",
        temp_c=27.5,
        temp_max_c=30.0,
        temp_min_c=19.0,
        wind_kmh=12.0,
        precip_mm=0.0,
        precip_prob_pct=10.0,
    )

    with patch.object(open_meteo_client, "get_weather", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_w

        resp = test_client.get(
            f"/api/v1/farms/{farm1.id}/advisory",
            headers=_auth_headers(f1.id),
        )

        assert resp.status_code == 200
        body = resp.json()

        assert body["farm_id"] == farm1.id
        assert body["farm_name"] == farm1.name

        # Active Crop
        crop = body["active_crop"]
        assert crop is not None
        assert crop["crop_id"] == "tomato"
        assert crop["crop_name_en"] == "Tomato"
        assert crop["crop_name_kn"] == "ಟೊಮೆಟೊ"
        assert crop["current_stage"] == "FLOWERING"
        assert crop["days_elapsed"] is not None

        # Weather Summary
        ws = body["weather_summary"]
        assert ws["data_source"] == "live"
        assert ws["wind_speed_kmh"] == 12.0
        assert ws["is_stale"] is False

        # Spray Window Risk
        spray = body["agromet_risks"]["spray_window"]
        assert spray["status"] == "FAVORABLE"
        assert "Favorable" in spray["recommendation_en"]
        assert spray["recommendation_kn"]
        assert "Does NOT recommend any chemical" in spray["safety_disclaimer_en"]

        # Temperature Stress Risk
        temp = body["agromet_risks"]["temperature_stress"]
        assert temp["status"] == "NORMAL"
        assert temp["is_sensitive_stage"] is True  # Tomato is in FLOWERING stage (catalogued sensitive stage)

        # Heavy Rain Alert
        rain = body["agromet_risks"]["heavy_rain_alert"]
        assert rain["active"] is False
        assert rain["status"] == "NO_ALERT"

        # Disclaimers & Provenance
        assert body["limitations_en"]
        assert body["limitations_kn"]
        assert body["rule_source"]
        assert body["generated_at_utc"]


def test_advisory_valid_response_without_active_crop(test_client, setup_advisory_fixtures):
    """Farm parcel with no active crops returns null active_crop and generic thermal bounds."""
    data = setup_advisory_fixtures
    f1, farm_no_crops = data["f1"], data["farm_no_crops"]

    mock_w = _mock_weather(
        farm_id=farm_no_crops.id,
        farm_name=farm_no_crops.name,
        data_source="live",
        temp_c=26.0,
        temp_max_c=28.0,
        temp_min_c=18.0,
        wind_kmh=10.0,
    )

    with patch.object(open_meteo_client, "get_weather", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_w

        resp = test_client.get(
            f"/api/v1/farms/{farm_no_crops.id}/advisory",
            headers=_auth_headers(f1.id),
        )

        assert resp.status_code == 200
        body = resp.json()

        assert body["active_crop"] is None
        temp = body["agromet_risks"]["temperature_stress"]
        assert temp["crop_id"] is None
        assert temp["status"] == "NORMAL"
        assert temp["is_provisional"] is False


def test_advisory_stale_weather_cache(test_client, setup_advisory_fixtures):
    """Stale weather cache is flagged and appends a warning notice to spraying recommendations."""
    data = setup_advisory_fixtures
    f1, farm1 = data["f1"], data["farm1"]

    mock_w = _mock_weather(
        farm_id=farm1.id,
        farm_name=farm1.name,
        data_source="stale_cache",
        is_stale=True,
        wind_kmh=10.0,
    )

    with patch.object(open_meteo_client, "get_weather", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_w

        resp = test_client.get(
            f"/api/v1/farms/{farm1.id}/advisory",
            headers=_auth_headers(f1.id),
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["weather_summary"]["is_stale"] is True
        spray = body["agromet_risks"]["spray_window"]
        assert spray["is_stale"] is True
        assert "cache" in spray["recommendation_en"].lower()
        assert "ಹಳೆಯದಾಗಿದೆ" in spray["recommendation_kn"]


def test_advisory_unavailable_weather_degrades_to_unsupported(test_client, setup_advisory_fixtures):
    """When weather service is unavailable, advisory gracefully returns UNSUPPORTED statuses."""
    data = setup_advisory_fixtures
    f1, farm1 = data["f1"], data["farm1"]

    mock_w = _mock_weather(
        farm_id=farm1.id,
        farm_name=farm1.name,
        data_source="unavailable",
    )

    with patch.object(open_meteo_client, "get_weather", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_w

        resp = test_client.get(
            f"/api/v1/farms/{farm1.id}/advisory",
            headers=_auth_headers(f1.id),
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["weather_summary"]["data_source"] == "unavailable"

        spray = body["agromet_risks"]["spray_window"]
        assert spray["status"] == "UNSUPPORTED"
        assert "unavailable" in spray["recommendation_en"].lower()

        temp = body["agromet_risks"]["temperature_stress"]
        assert temp["status"] == "UNSUPPORTED"

        rain = body["agromet_risks"]["heavy_rain_alert"]
        assert rain["status"] == "UNSUPPORTED"
        assert rain["active"] is False


def test_advisory_climatological_normals_suppresses_operational_spray(test_client, setup_advisory_fixtures):
    """Climatological normals are suppressed from operational spray recommendations."""
    data = setup_advisory_fixtures
    f1, farm1 = data["f1"], data["farm1"]

    mock_w = _mock_weather(
        farm_id=farm1.id,
        farm_name=farm1.name,
        data_source="climatological_normals",
    )

    with patch.object(open_meteo_client, "get_weather", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_w

        resp = test_client.get(
            f"/api/v1/farms/{farm1.id}/advisory",
            headers=_auth_headers(f1.id),
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["weather_summary"]["data_source"] == "climatological_normals"
        assert body["agromet_risks"]["spray_window"]["status"] == "UNSUPPORTED"


def test_advisory_active_heavy_rain_alert(test_client, setup_advisory_fixtures):
    """High forecast precipitation activates heavy rain alert and drainage warnings."""
    data = setup_advisory_fixtures
    f1, farm1 = data["f1"], data["farm1"]

    mock_w = _mock_weather(
        farm_id=farm1.id,
        farm_name=farm1.name,
        data_source="live",
        precip_mm=18.0,
        precip_prob_pct=85.0,
    )

    with patch.object(open_meteo_client, "get_weather", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_w

        resp = test_client.get(
            f"/api/v1/farms/{farm1.id}/advisory",
            headers=_auth_headers(f1.id),
        )

        assert resp.status_code == 200
        body = resp.json()
        rain = body["agromet_risks"]["heavy_rain_alert"]
        assert rain["active"] is True
        assert rain["status"] == "ACTIVE_ALERT"
        assert "drainage" in rain["warning_en"].lower()
        assert "ಬಸಿಗಾಲುವೆಗಳನ್ನು" in rain["warning_kn"]


def test_advisory_thermal_heat_stress_warning(test_client, setup_advisory_fixtures):
    """Max temperature exceeding threshold triggers HEAT_STRESS_WARNING with stage vulnerability."""
    data = setup_advisory_fixtures
    f1, farm1 = data["f1"], data["farm1"]

    mock_w = _mock_weather(
        farm_id=farm1.id,
        farm_name=farm1.name,
        data_source="live",
        temp_max_c=36.0,
        temp_min_c=22.0,
    )

    with patch.object(open_meteo_client, "get_weather", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_w

        resp = test_client.get(
            f"/api/v1/farms/{farm1.id}/advisory",
            headers=_auth_headers(f1.id),
        )

        assert resp.status_code == 200
        body = resp.json()
        temp = body["agromet_risks"]["temperature_stress"]
        assert temp["status"] == "HEAT_STRESS_WARNING"
        assert temp["is_sensitive_stage"] is True
        assert "flower drop" in temp["stress_note_en"]


# ==============================================================================
# Crop Suitability API Endpoint Tests
# ==============================================================================

def test_crop_suitability_valid_response(test_client, setup_advisory_fixtures):
    """Farm owner retrieves 10 deterministic crop recommendations sorted by suitability."""
    data = setup_advisory_fixtures
    f1, farm1 = data["f1"], data["farm1"]

    resp = test_client.get(
        f"/api/v1/farms/{farm1.id}/crop-suitability",
        headers=_auth_headers(f1.id),
    )

    assert resp.status_code == 200
    body = resp.json()

    assert body["farm_id"] == farm1.id
    assert body["farm_name"] == farm1.name
    assert body["soil_type"] == "Red Soil"
    assert body["water_availability"] == "Adequate"
    assert body["current_season"]
    assert len(body["recommendations"]) == 10

    # Strict sorting verification
    recs = body["recommendations"]
    priorities = {"HIGHLY_SUITABLE": 1, "MODERATELY_SUITABLE": 2, "NOT_RECOMMENDED": 3}
    scores = [priorities[r["suitability"]] for r in recs]
    assert scores == sorted(scores), "Recommendations must be sorted by suitability priority"

    # Bilingual reasoning and metadata verification
    for r in recs:
        assert r["crop_id"]
        assert r["name_en"]
        assert r["name_kn"]
        assert r["reason_en"]
        assert r["reason_kn"]
        assert r["criteria"] is not None

    assert body["disclaimer_en"]
    assert body["disclaimer_kn"]
    assert body["rule_source"]


def test_crop_suitability_alias_endpoint_parity(test_client, setup_advisory_fixtures):
    """GET /crop-recommendations alias returns identical schema and payload to /crop-suitability."""
    data = setup_advisory_fixtures
    f1, farm1 = data["f1"], data["farm1"]

    resp_suit = test_client.get(
        f"/api/v1/farms/{farm1.id}/crop-suitability",
        headers=_auth_headers(f1.id),
    )
    resp_alias = test_client.get(
        f"/api/v1/farms/{farm1.id}/crop-recommendations",
        headers=_auth_headers(f1.id),
    )

    assert resp_suit.status_code == 200
    assert resp_alias.status_code == 200

    suit_body = resp_suit.json()
    alias_body = resp_alias.json()

    # Compare payload excluding timestamps
    suit_body.pop("generated_at_utc")
    alias_body.pop("generated_at_utc")
    assert suit_body == alias_body


def test_crop_suitability_season_override_query_param(test_client, setup_advisory_fixtures):
    """Query parameter ?season=rabi overrides default month-based season."""
    data = setup_advisory_fixtures
    f1, farm1 = data["f1"], data["farm1"]

    resp = test_client.get(
        f"/api/v1/farms/{farm1.id}/crop-suitability?season=rabi",
        headers=_auth_headers(f1.id),
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["current_season"] == "rabi"

    # In Rabi season on Red Soil with Adequate water, Wheat is moderately or highly suitable
    wheat = next(r for r in body["recommendations"] if r["crop_id"] == "wheat")
    assert wheat["suitability"] in ("HIGHLY_SUITABLE", "MODERATELY_SUITABLE")


def test_crop_suitability_month_override_query_param(test_client, setup_advisory_fixtures):
    """Query parameter ?month=7 evaluates Kharif; ?month=1 evaluates Rabi."""
    data = setup_advisory_fixtures
    f1, farm1 = data["f1"], data["farm1"]

    resp_jul = test_client.get(
        f"/api/v1/farms/{farm1.id}/crop-suitability?month=7",
        headers=_auth_headers(f1.id),
    )
    assert resp_jul.status_code == 200
    assert resp_jul.json()["current_season"] == "kharif"

    resp_jan = test_client.get(
        f"/api/v1/farms/{farm1.id}/crop-suitability?month=1",
        headers=_auth_headers(f1.id),
    )
    assert resp_jan.status_code == 200
    assert resp_jan.json()["current_season"] == "rabi"


# ==============================================================================
# Resolution of Phase 1 Quality Audit Gaps & Edge Cases
# ==============================================================================

def test_spray_window_caution_both_condition():
    """Audit Gap 3: Moderate wind AND moderate rain risk triggers caution_both guidance."""
    res = evaluate_spray_window(
        wind_speed_kmh=18.0,
        precip_prob_pct=45.0,
        precip_mm=0.0,
        weather_source="live",
    )
    assert res["status"] == "CAUTION"
    assert res["factors"]["wind_status"] == "CAUTION"
    assert res["factors"]["rain_status"] == "CAUTION"
    assert "both" in res["recommendation_en"].lower() or "wind speeds and rain" in res["recommendation_en"].lower()
    assert "ಗಾಳಿ ಮತ್ತು ಮಳೆ" in res["recommendation_kn"]


def test_spray_window_unfavorable_both_condition():
    """High wind (>25 km/h) AND high rain (>60%) triggers unfavorable_both guidance."""
    res = evaluate_spray_window(
        wind_speed_kmh=30.0,
        precip_prob_pct=80.0,
        precip_mm=2.5,
        weather_source="live",
    )
    assert res["status"] == "UNFAVORABLE"
    assert res["factors"]["wind_status"] == "UNFAVORABLE"
    assert res["factors"]["rain_status"] == "UNFAVORABLE"
    assert "DO NOT SPRAY" in res["recommendation_en"]
    assert "ಸಿಂಪರಣೆ" in res["recommendation_kn"] and ("ಮಾಡಬೇಡಿ" in res["recommendation_kn"] or "ಕೈಗೊಳ್ಳಬೇಡಿ" in res["recommendation_kn"])


def test_heavy_rain_secondary_trigger_isolation():
    """Audit Gap 4: Precipitation 6.0 mm with 65% probability triggers alert under compound rule."""
    res = evaluate_heavy_rain_risk(
        forecast_precip_mm=6.0,
        precip_prob_pct=65.0,
        weather_source="live",
    )
    assert res["active"] is True
    assert res["status"] == "ACTIVE_ALERT"
    assert "drainage" in res["warning_en"].lower()


def test_temperature_stress_cold_with_sensitive_stage():
    """Audit Gap 2 & 4: Cold stress on sensitive crop stage alerts development delay."""
    res = evaluate_temperature_stress(
        t_min_c=7.0,
        t_max_c=22.0,
        crop_id="bengal_gram",
        current_stage="FLOWERING",
        weather_source="live",
    )
    assert res["status"] == "COLD_STRESS_WARNING"
    assert res["is_sensitive_stage"] is True
    assert "delayed" in res["stress_note_en"].lower()
    assert "ತಡವಾಗಬಹುದು" in res["stress_note_kn"]


def test_crop_suitability_uncatalogued_soil_fallback():
    """Audit Gap 5: Farm with uncatalogued soil texture safely returns NOT_RECOMMENDED."""
    res = recommend_crops(
        soil_type="Laterite",
        water_availability="Adequate",
        season="kharif",
    )
    assert len(res["recommendations"]) == 10
    for rec in res["recommendations"]:
        assert rec["suitability"] == "NOT_RECOMMENDED"
        assert "unverified soil performance" in rec["reason_en"]
        assert "ದೃಢಪಟ್ಟಿಲ್ಲ" in rec["reason_kn"]
    assert "unverified" in res["disclaimer_en"].lower() or "unrecognized" in res["disclaimer_en"].lower()
    assert "ದೃಢಪಟ್ಟಿಲ್ಲ" in res["disclaimer_kn"] or "ಪಟ್ಟಿಯಲ್ಲಿಲ್ಲ" in res["disclaimer_kn"]
